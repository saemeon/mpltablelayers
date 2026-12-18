"""Links between a table and a chart: axes on cell centres, colour keys, connectors.

`add_row_axes` and `add_column_axes` map data coordinates to the cells, so a line
or bars line up with them; `add_color_key` draws swatches in a chart's colours;
`add_connection` draws a line from a cell to a point in another axes or to
the cells of another table.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.collections import Collection
from matplotlib.colors import is_color_like
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
from matplotlib.ticker import FixedLocator
from matplotlib.transforms import Affine2D, ScaledTranslation

from .layers import (
    AxesLayer,
    Layer,
    LayerGroup,
    LinkLayer,
    _axes,
    _figure,
    _place,
    _table,
    selection_transform,
)

if TYPE_CHECKING:
    from matplotlib.artist import Artist
    from matplotlib.axes import Axes
    from matplotlib.transforms import Affine2DBase

    from .grid import Selection
    from .layers import Pad

__all__ = [
    "add_color_key",
    "add_column_axes",
    "add_connection",
    "add_row_axes",
]


class _CellScale:
    """Piecewise-linear map from track positions to fractions of a box.

    Position ``i`` is the centre of the i-th selected column (row), ``i - 0.5``
    and ``i + 0.5`` its edges; beyond the outer edges the map goes on linearly.
    The knots are read from the live cell boxes at each call, so the map follows
    the cells.
    """

    def __init__(self, selection: Selection, pad: Pad, axis: int) -> None:
        self._axis = axis
        self._box = selection_transform(selection, pad)
        # one sub-selection per drawn column (axis 0) or row (axis 1)
        tracks = selection.cols if axis == 0 else selection.rows
        self._tracks = [
            replace(
                selection,
                positions=tuple(p for p in selection.positions if p[1 - axis] == k),
            )
            for k in tracks
        ]
        self.n = len(tracks)
        self._last: np.ndarray | None = None

    def knots(self) -> tuple[np.ndarray, np.ndarray]:
        to_box = self._box.inverted()
        spans = []
        for track in self._tracks:
            corners = to_box.transform(track.transform.transform([[0, 0], [1, 1]]))
            low, high = corners[:, self._axis]
            # rows count from the top: the map runs on the depth below the top edge
            spans.append((low, high) if self._axis == 0 else (1 - high, 1 - low))
        positions, fractions = [-0.5], [spans[0][0]]
        for i, (start, end) in enumerate(spans):
            positions.append(i)
            fractions.append((start + end) / 2)
            if i + 1 < len(spans):
                # between two tracks: their shared edge, or the middle of the gap
                positions.append(i + 0.5)
                fractions.append((end + spans[i + 1][0]) / 2)
        positions.append(len(spans) - 0.5)
        fractions.append(spans[-1][1])
        return np.array(positions), np.array(fractions)

    def forward(self, values: Any) -> np.ndarray:
        positions, fractions = self.knots()
        return _interp(values, positions, fractions)

    def inverse(self, values: Any) -> np.ndarray:
        positions, fractions = self.knots()
        return _interp(values, fractions, positions)

    def changed(self) -> bool:
        """Return True if the knots moved since the last call."""
        fractions = self.knots()[1]
        moved = self._last is None or not np.array_equal(fractions, self._last)
        self._last = fractions
        return moved


def _interp(values: Any, xp: np.ndarray, fp: np.ndarray) -> np.ndarray:
    # np.interp clamps at the ends; extend the outer segments instead
    x = np.asarray(values, dtype=float)
    y = np.interp(x, xp, fp)
    for end, inner in ((0, 1), (-1, -2)):
        dx = xp[end] - xp[inner]
        slope = (fp[end] - fp[inner]) / dx if dx else 0.0
        outside = x < xp[0] if end == 0 else x > xp[-1]
        y = np.where(outside, fp[end] + (x - xp[end]) * slope, y)
    return y


def _track_axes(
    selection: Selection, pad: Pad, axis: int, axis_off: bool, kwargs: dict
) -> Axes:
    layer = AxesLayer(selection, pad=pad, **kwargs)
    ax = layer.ax
    if axis_off:
        ax.set_axis_off()
    scale = _CellScale(selection, pad, axis)
    functions = (scale.forward, scale.inverse)
    if axis == 0:
        ax.set_xscale("function", functions=functions)
        ax.xaxis.set_major_locator(FixedLocator(range(scale.n)))
        scale_transform = ax.xaxis.get_transform()
    else:
        ax.set_yscale("function", functions=functions)
        ax.yaxis.set_major_locator(FixedLocator(range(scale.n)))
        scale_transform = ax.yaxis.get_transform()

    def set_limits() -> None:
        # the limits are the edges of the (padded) box: -0.5 and n - 0.5 without pad
        low, high = scale.inverse([0.0, 1.0])
        if axis == 0:
            ax.set_xlim(low, high)
        else:
            ax.set_ylim(high, low)

    # a non-affine transform never clears its invalid flag, so without
    # pass_through its invalidate() stops at itself and the paths that lines
    # cache keep the old cell positions
    scale_transform.pass_through = True
    set_limits()
    scale.changed()

    def refit() -> None:
        # columns of other widths, or a pad on a resized box, change the map
        if scale.changed():
            scale_transform.invalidate()
            set_limits()

    _table(selection).backend.on_layout(refit)
    return ax


def add_row_axes(
    selection: Selection, pad: Pad = 0, *, axis_off: bool = True, **kwargs: Any
) -> Axes:
    """Add an axes over a selection whose x positions are the cell centres.

    Natural mode: per group; one axes over the box of the whole selection, no ``per=``.

    ``x = i`` is the centre of the i-th selected column from the left, and
    ``x = i - 0.5`` and ``x = i + 0.5`` are its edges, also for columns of other
    widths. So ``ax.plot(range(n), values)`` draws a line through the cells of a
    row, and ``ax.bar(range(n), values)`` a bar in each cell. The x limits are
    the edges of the axes: -0.5 and n - 0.5 without `pad`. The y axis is free.
    The axes follows the cells; do not change its x scale or x limits.

    Parameters
    ----------
    selection : Selection
        Cells to cover, e.g. one row or a block of rows.
    pad : float or (float, float)
        Space added on each side of the cells, in points; a pair gives the
        horizontal and the vertical pad. Negative values shrink.
    axis_off : bool
        If True, the axes has no axis lines, ticks, tick labels or grid, as
        ``Axes.set_axis_off``. If False, a normal axes, styled by rcParams.
    **kwargs
        Forwarded to ``Axes.inset_axes``. The face is transparent unless a
        ``facecolor`` is given.

    Returns
    -------
    matplotlib.axes.Axes
        The new axes, with a function scale on x.
    """
    ax = _track_axes(selection, pad, 0, axis_off, kwargs)
    return ax


def add_column_axes(
    selection: Selection, pad: Pad = 0, *, axis_off: bool = True, **kwargs: Any
) -> Axes:
    """Add an axes over a selection whose y positions are the cell centres.

    Natural mode: per group; one axes over the box of the whole selection, no ``per=``.

    ``y = i`` is the centre of the i-th selected row from the top, and
    ``y = i - 0.5`` and ``y = i + 0.5`` are its edges, also for rows of other
    heights. So ``ax.barh(range(n), values)`` draws a bar in each cell of a
    column, as ``ax.barh`` on categories. The y limits are the edges of the axes:
    n - 0.5 and -0.5 without `pad` (the axis is inverted). The x axis is free.
    The axes follows the cells; do not change its y scale or y limits.

    Parameters
    ----------
    selection : Selection
        Cells to cover, e.g. one column or a block of columns.
    pad : float or (float, float)
        Space added on each side of the cells, in points; a pair gives the
        horizontal and the vertical pad. Negative values shrink.
    axis_off : bool
        If True, the axes has no axis lines, ticks, tick labels or grid, as
        ``Axes.set_axis_off``. If False, a normal axes, styled by rcParams.
    **kwargs
        Forwarded to ``Axes.inset_axes``. The face is transparent unless a
        ``facecolor`` is given.

    Returns
    -------
    matplotlib.axes.Axes
        The new axes, with a function scale on y.
    """
    ax = _track_axes(selection, pad, 1, axis_off, kwargs)
    return ax


_KINDS = ("patch", "line", "marker")


def add_color_key(
    selection: Selection,
    colors: Sequence[Any],
    *,
    kind: str | None = None,
    side: str = "left",
    size: float = 8,
    pad: float = 3,
    **props: Any,
) -> LayerGroup:
    """Draw a swatch beside each cell of a selection, in the colours of a chart.

    Natural mode: per cell; one swatch beside each cell, no ``per=``.

    Parameters
    ----------
    selection : Selection
        Cells to key, e.g. ``t.labels[:]``. One swatch per cell, in the order of
        ``selection.positions``.
    colors : sequence of color or Artist
        One colour per cell, or one artist per cell whose colour the swatch
        takes: a ``Line2D`` (e.g. from ``ax.plot``), a ``Patch`` (e.g. the bars of
        ``ax.bar``) or a ``Collection`` (e.g. from ``ax.scatter``).
    kind : {"patch", "line", "marker"} or None
        Shape of the swatch: a square, a short line or a marker. If None, a line
        for a ``Line2D`` with a line, a marker for a ``Line2D`` with only
        markers, and a square otherwise. A line or a marker copies the style of
        its ``Line2D``.
    side : {"left", "right"}
        Edge of each cell the swatch sits at.
    size : float
        Side of the square, length of the line or size of the marker, in points.
    pad : float
        Space between the cell edge and the swatch, in points. Positive values
        put the swatch outside the cell, negative values inside.
    **props
        Properties of each swatch, as ``Patch.set`` or ``Line2D.set``.

    Returns
    -------
    LayerGroup
        One `Layer` per cell; each holds the swatch artist.
    """
    if isinstance(colors, str):
        raise TypeError("colors: give one colour or artist per cell, not one string")
    items = list(colors)
    if len(items) != len(selection.positions):
        msg = (
            f"colors holds {len(items)} items; the selection holds "
            f"{len(selection.positions)} cells"
        )
        raise ValueError(msg)
    if kind is not None and kind not in _KINDS:
        raise ValueError(f"kind {kind!r}: use one of {', '.join(map(repr, _KINDS))}")
    if side not in ("left", "right"):
        raise ValueError(f"side {side!r}: use 'left' or 'right'")
    x, sign = (0.0, -1) if side == "left" else (1.0, 1)
    dx = sign * (pad + size / 2)
    layers = []
    for position, item in zip(selection.positions, items, strict=True):
        cell = replace(selection, positions=(position,))
        artist = _swatch(cell, item, kind, x, dx, size, dict(props))
        layers.append(Layer(cell, [artist]))
    group = LayerGroup(selection, layers)
    return group


def _swatch(
    cell: Selection,
    item: Any,
    kind: str | None,
    x: float,
    dx: float,
    size: float,
    props: dict[str, Any],
) -> Artist:
    color = _color_of(item)
    if kind is None:
        kind = _kind_of(item)
    # swatch coordinates in points around its centre, which rides on the cell;
    # the cell's transform is a BboxTransformTo, an affine transform
    anchor = cast("Affine2DBase", cell.transform)
    to_display = (
        Affine2D().translate(dx, 0).scale(1 / 72)
        + _figure(cell).dpi_scale_trans
        + ScaledTranslation(x, 0.5, anchor)
    )
    artist: Artist
    if kind == "patch":
        props.setdefault("facecolor", color)
        props.setdefault("edgecolor", "none")
        artist = Rectangle((-size / 2, -size / 2), size, size)
    else:
        style = item if isinstance(item, Line2D) else None
        if kind == "line":
            artist = Line2D([-size / 2, size / 2], [0, 0])
            if style is not None:
                props.setdefault("linestyle", style.get_linestyle())
                props.setdefault("linewidth", style.get_linewidth())
            props.setdefault("solid_capstyle", "butt")
        else:
            artist = Line2D([0], [0], linestyle="none")
            marker = style.get_marker() if style is not None else "None"
            props.setdefault("marker", "o" if marker in ("None", "", None) else marker)
            props.setdefault("markersize", size)
        props.setdefault("color", color)
    props["transform"] = to_display
    _place(artist, _axes(cell), props)
    return artist


def _color_of(item: Any) -> Any:
    if isinstance(item, Line2D):
        return item.get_color()
    if isinstance(item, Patch):
        return item.get_facecolor()
    if isinstance(item, Collection):
        faces = item.get_facecolor()
        return faces[0] if len(faces) else item.get_edgecolor()[0]
    if is_color_like(item):
        return item
    msg = f"{item!r} is no colour, Line2D, Patch or Collection"
    raise TypeError(msg)


def _kind_of(item: Any) -> str:
    if isinstance(item, Line2D):
        if item.get_linestyle() in ("None", "none", "", " "):
            return "marker"
        return "line"
    return "patch"


def add_connection(
    selection: Selection,
    to: tuple[float, float] | Selection,
    axes: Axes | None = None,
    xy: tuple[float, float] = (1, 0.5),
    *,
    to_xy: tuple[float, float] = (0, 0.5),
    **kwargs: Any,
) -> LinkLayer:
    """Draw a line from a point of a selection to a data point or another selection.

    Natural mode: per group; one line from a point of the whole selection, no ``per=``.

    The line is a ``ConnectionPatch`` on the figure; it follows the cells, the
    axes and the cells of the other selection when the figure is resized or the
    axis limits change. In ``ConnectionPatch`` terms, `xy` is ``xyA`` in the
    coordinates of `selection`, and the end point is ``xyB``: `to` in the data
    coordinates of `axes`, or `to_xy` in the coordinates of the selection `to`.

    Parameters
    ----------
    selection : Selection
        Cells the line starts from; with gaps, their box covers the gaps too.
    to : (float, float) or Selection
        End point, in data coordinates of `axes`; or cells the line ends at, of
        any table in the same figure, e.g. a row of a second table.
    axes : matplotlib.axes.Axes or None
        Axes of the end point, e.g. a chart beside the table. Needed if `to` is a
        point; not allowed if `to` is a selection.
    xy : (float, float)
        Start point, in selection coordinates ((0, 0) bottom left, (1, 1) top
        right of the cells).
    to_xy : (float, float)
        End point, in coordinates of the selection `to`, as `xy`; (0, 0.5) is
        the left middle. Ignored if `to` is a point.
    **kwargs
        Forwarded to ``ConnectionPatch``: ``arrowstyle``, ``connectionstyle``,
        ``shrinkA``, ``shrinkB`` and line properties. The line is grey and thin
        unless a ``color`` or ``linewidth`` is given.

    Returns
    -------
    LinkLayer
        The layer; its ``artist`` is the ``ConnectionPatch``.
    """
    from .grid import Selection

    if isinstance(to, Selection):
        if axes is not None:
            raise TypeError("axes: give no axes when to is a selection")
        end, coords = to_xy, to.transform
    else:
        if axes is None:
            raise TypeError("axes: give the axes of the data point to")
        end, coords = to, axes.transData
    kwargs.setdefault("color", "0.4")
    kwargs.setdefault("linewidth", 0.8)
    layer = LinkLayer(selection, xy, to=end, to_coords=coords, **kwargs)
    return layer
