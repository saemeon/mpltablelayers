"""Layers: plain matplotlib artists placed on a selection of table cells.

Each layer puts one matplotlib artist on ``Selection.transform``, so it follows the
cells. Function forms (`shade`, `outline`, `rule`, `heat`, ...) configure the
five base layers.
"""

from __future__ import annotations

import math
import weakref
from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Any, Literal, cast

import numpy as np
import pandas as pd
from matplotlib import colormaps, rcParams
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Colormap, Normalize, to_rgba
from matplotlib.lines import Line2D
from matplotlib.patches import (
    ConnectionPatch,
    Ellipse,
    FancyBboxPatch,
    Patch,
    PathPatch,
    Rectangle,
)
from matplotlib.path import Path
from matplotlib.text import Text
from matplotlib.transforms import (
    Bbox,
    BboxBase,
    BboxTransformTo,
    IdentityTransform,
    ScaledTranslation,
    Transform,
    TransformedBbox,
)

from . import _backend
from ._backend import OUTLINE_ZORDER, TABLE_ZORDER

if TYPE_CHECKING:
    from matplotlib.artist import Artist
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

    from ._table import Table
    from .grid import Selection

__all__ = [
    "AxesLayer",
    "Layer",
    "LayerGroup",
    "LinkLayer",
    "PatchLayer",
    "PathLayer",
    "TextLayer",
    "add_note",
    "outline",
    "annotate",
    "heat",
    "map_cells",
    "rule",
    "selection_transform",
    "shade",
    "span",
]

Pad = float | tuple[float, float]


class _FittedBbox(BboxBase):
    """A live display bbox grown by a pad in points, optionally made square."""

    def __init__(self, bbox: BboxBase, pad: Pad, figure: Figure, square: bool):
        super().__init__()
        self._bbox = bbox
        self._pad = np.broadcast_to(np.asarray(pad, dtype=float), (2,))
        self._dpi = figure.dpi_scale_trans
        self._square = square
        # a change of the cells or of the dpi invalidates every transform built on it
        self.set_children(bbox, self._dpi)

    def get_points(self) -> np.ndarray:
        # clear the flag, or a later change of a child does not reach the parents
        if self._invalid:
            self._points = self._fit()
            self._invalid = 0
        return self._points

    def _fit(self) -> np.ndarray:
        (x0, y0), (x1, y1) = self._bbox.get_points()
        if self._square:
            side = max(x1 - x0, y1 - y0)
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            x0, x1, y0, y1 = cx - side / 2, cx + side / 2, cy - side / 2, cy + side / 2
        px, py = self._pad * self._dpi.get_matrix()[0, 0] / 72
        points = np.array([[x0 - px, y0 - py], [x1 + px, y1 + py]])
        return points


def selection_transform(
    selection: Selection, pad: Pad = 0, *, square: bool = False
) -> Transform:
    """Return the selection's transform, grown by a pad in points.

    Parameters
    ----------
    selection : Selection
        Cells to place on.
    pad : float or (float, float)
        Space added on each side of the cells, in points; a pair gives the
        horizontal and the vertical pad. Negative values shrink.
    square : bool
        If True, the box is the square around the cells (side: the longer side),
        so a unit circle on it is a circle on screen.

    Returns
    -------
    matplotlib.transforms.Transform
        Transform from selection coordinates ((0, 0) bottom left, (1, 1) top right
        of the padded box) to display coordinates.
    """
    if not square and np.all(np.asarray(pad) == 0):
        return selection.transform
    display = TransformedBbox(Bbox.unit(), selection.transform)
    fitted = _FittedBbox(display, pad, _figure(selection), square)
    return BboxTransformTo(fitted)


def _table(selection: Selection) -> Table:
    if selection.table is None:
        msg = "the selection is not bound to a drawn table; select from a Table"
        raise ValueError(msg)
    return selection.table


def _axes(selection: Selection) -> Axes:
    return _backend.get_axes(_table(selection).artist)


def _figure(selection: Selection) -> Figure:
    return _backend.get_figure(_axes(selection))


def _place(artist: Artist, ax: Axes, props: dict[str, Any]) -> Artist:
    # elements often sit outside the axes (notes, shapes around the table)
    props.setdefault("clip_on", False)
    artist.set(**props)
    ax.add_artist(artist)
    return artist


class Layer:
    """Artists placed on a selection of table cells.

    Attributes
    ----------
    selection : Selection
        Cells the layer is placed on.
    artists : list of matplotlib.artist.Artist
        Artists of the layer, already added to the figure.
    """

    def __init__(self, selection: Selection, artists: Sequence[Artist]) -> None:
        self.selection = selection
        self.artists = list(artists)
        if selection.table is not None:
            selection.table._add_artists(self.artists)

    @property
    def artist(self) -> Artist:
        """The first artist of the layer."""
        return self.artists[0]

    def set(self, **props: Any) -> None:
        """Set properties on every artist of the layer, as ``Artist.set``."""
        for artist in self.artists:
            artist.set(**props)

    def remove(self) -> None:
        """Remove the artists of the layer from the figure."""
        for artist in self.artists:
            artist.remove()
        if self.selection.table is not None:
            self.selection.table._remove_artists(self.artists)
        self.artists = []


class PatchLayer(Layer):
    """A patch fitted to the box of a selection.

    Parameters
    ----------
    selection : Selection
        Cells to place on.
    patch : matplotlib.patches.Patch or None
        Patch in selection coordinates ((0, 0) bottom left, (1, 1) top right). If
        None, a rectangle over the whole box.
    pad : float or (float, float)
        Space added on each side of the cells, in points.
    square : bool
        If True, the box is the square around the cells.
    **props
        Patch properties, as ``Patch.set``. Without a ``zorder`` a filled patch
        sits above the cell fills and below the cell edges and texts; a patch
        without fill (``fill=False`` or a transparent ``facecolor``) sits above
        the cell edges, so its edge shows over a cell border.
    """

    def __init__(
        self,
        selection: Selection,
        patch: Patch | None = None,
        *,
        pad: Pad = 0,
        square: bool = False,
        **props: Any,
    ) -> None:
        if patch is None:
            patch = Rectangle((0, 0), 1, 1)
        props["transform"] = selection_transform(selection, pad, square=square)
        _place(patch, _axes(selection), props)
        # a patch without fill has a transparent face colour
        if "zorder" not in props and to_rgba(patch.get_facecolor())[3] == 0:
            patch.set_zorder(OUTLINE_ZORDER)
        super().__init__(selection, [patch])


class PathLayer(Layer):
    """A line through points of the box of a selection.

    Parameters
    ----------
    selection : Selection
        Cells to place on.
    xy : sequence of (float, float)
        Points of the line in selection coordinates.
    pad : float or (float, float)
        Space added on each side of the cells, in points; negative values trim.
    **props
        Line properties, as ``Line2D.set``. Without a ``zorder`` the line sits
        above the cell fills and below the cell texts.
    """

    def __init__(
        self,
        selection: Selection,
        xy: Sequence[tuple[float, float]],
        *,
        pad: Pad = 0,
        **props: Any,
    ) -> None:
        xs, ys = np.asarray(xy, dtype=float).T
        line = Line2D(xs, ys)
        props["transform"] = selection_transform(selection, pad)
        _place(line, _axes(selection), props)
        super().__init__(selection, [line])


class TextLayer(Layer):
    """A text at a point of the box of a selection.

    Parameters
    ----------
    selection : Selection
        Cells to place on.
    text : str
        Text to draw.
    xy : (float, float)
        Anchor point in selection coordinates.
    offset : (float, float)
        Shift from the anchor point, in points.
    **props
        Text properties, as ``Text.set``. Alignment is centred unless given.
    """

    def __init__(
        self,
        selection: Selection,
        text: str,
        xy: tuple[float, float] = (0.5, 0.5),
        *,
        offset: tuple[float, float] = (0, 0),
        **props: Any,
    ) -> None:
        dx, dy = offset
        shift = ScaledTranslation(dx / 72, dy / 72, _figure(selection).dpi_scale_trans)
        props.setdefault("ha", "center")
        props.setdefault("va", "center")
        props["transform"] = selection.transform + shift
        artist = Text(xy[0], xy[1], text)
        _place(artist, _axes(selection), props)
        super().__init__(selection, [artist])


class AxesLayer(Layer):
    """An axes over the box of a selection.

    The axes is an inset axes of the table's axes, placed with the selection's
    transform, so it follows the cells. It is a plain matplotlib axes; draw into
    ``layer.ax``.

    Parameters
    ----------
    selection : Selection
        Cells to cover.
    pad : float or (float, float)
        Space added on each side of the cells, in points; negative values shrink.
    **kwargs
        Forwarded to ``Axes.inset_axes``. The face is transparent unless a
        ``facecolor`` is given.
    """

    def __init__(self, selection: Selection, *, pad: Pad = 0, **kwargs: Any) -> None:
        transform = selection_transform(selection, pad)
        kwargs.setdefault("facecolor", "none")
        ax = _axes(selection).inset_axes((0, 0, 1, 1), transform=transform, **kwargs)
        super().__init__(selection, [ax])

    @property
    def ax(self) -> Axes:
        """The axes of the layer."""
        # __init__ gives one artist: the inset axes
        return cast("Axes", self.artists[0])


class LinkLayer(Layer):
    """A link from a point of a selection: an annotation or a connector.

    With ``text``, an ``Annotation`` whose arrow points at `xy` (matplotlib's
    ``annotate``). With ``to``, a ``ConnectionPatch`` from `xy` to the point `to`
    in ``to_coords``, which may be another axes or another selection.

    Parameters
    ----------
    selection : Selection
        Cells the link starts from (or points at).
    xy : (float, float)
        Point on the selection, in selection coordinates.
    text : str or None
        Text of an annotation.
    to : (float, float) or None
        End point of a connector.
    to_coords : str, Transform or Artist
        Coordinates of `to`, as ``ConnectionPatch``'s ``coordsB``: e.g.
        ``chart.transData`` or ``other_selection.transform``.
    **kwargs
        Forwarded to ``Annotation`` (``xytext``, ``textcoords``, ``arrowprops``,
        text properties) or to ``ConnectionPatch`` (``arrowstyle``, line
        properties).
    """

    def __init__(
        self,
        selection: Selection,
        xy: tuple[float, float] = (0.5, 0.5),
        *,
        text: str | None = None,
        to: tuple[float, float] | None = None,
        to_coords: Any = "data",
        **kwargs: Any,
    ) -> None:
        if (text is None) == (to is None):
            raise ValueError("give exactly one of text and to")
        ax = _axes(selection)
        if text is not None:
            kwargs.setdefault("annotation_clip", False)
            artist = ax.annotate(text, xy, xycoords=selection.transform, **kwargs)
        else:
            assert to is not None  # checked above: exactly one of text and to
            artist = ConnectionPatch(
                xyA=xy, coordsA=selection.transform, xyB=to, coordsB=to_coords, **kwargs
            )
            artist.set_clip_on(False)
            _figure(selection).add_artist(artist)
        super().__init__(selection, [artist])


class LayerGroup(Layer):
    """Several layers made together, as by `map_cells`.

    Attributes
    ----------
    layers : list of Layer
        Layers of the group, one per cell.
    mappable : matplotlib.cm.ScalarMappable or None
        Colour scale of the group, for ``Figure.colorbar``; set by `heat`.
    """

    def __init__(self, selection: Selection, layers: Sequence[Layer]) -> None:
        self.layers = list(layers)
        self.mappable: ScalarMappable | None = None
        artists = [artist for layer in self.layers for artist in layer.artists]
        super().__init__(selection, artists)

    def remove(self) -> None:
        """Remove the artists of every layer from the figure."""
        for layer in self.layers:
            layer.remove()
        if self.selection.table is not None:
            self.selection.table._remove_artists(self.artists)
        self.layers, self.artists = [], []


def map_cells(
    layer: Callable[..., Layer],
    selection: Selection,
    *args: Any,
    na_action: Literal["ignore"] | None = "ignore",
    **params: Any,
) -> LayerGroup:
    """Make one layer per cell, with parameters from the cell's value.

    Natural mode: per cell; one layer on each cell, no ``per=``.

    Parameters
    ----------
    layer : callable
        Base layer class or any callable ``layer(cell_selection, *args, **params)``.
    selection : Selection
        Cells to map over.
    *args
        Positional arguments of `layer`; a callable is called with the value.
    na_action : {None, "ignore"}
        If "ignore", skip the cells without a data value (missing, or outside the
        body), as ``DataFrame.map``. If None, make a layer on them too; a callable
        parameter then gets the missing value (None or NaN).
    **params
        Keyword arguments of `layer`; a callable is called with the value, e.g.
        ``facecolor=lambda v: "red" if v < 0 else "none"``.

    Returns
    -------
    LayerGroup
        One layer per mapped cell.
    """
    if na_action not in ("ignore", None):
        raise ValueError(f"na_action {na_action!r}: use 'ignore' or None")
    layers = []
    for position, value in zip(selection.positions, selection.values, strict=True):
        if na_action == "ignore" and _is_missing(value):
            continue
        cell = replace(selection, positions=(position,))
        cell_args = [_resolve(a, value) for a in args]
        cell_params = {k: _resolve(v, value) for k, v in params.items()}
        layers.append(layer(cell, *cell_args, **cell_params))
    group = LayerGroup(selection, layers)
    return group


def _resolve(param: Any, value: Any) -> Any:
    return param(value) if callable(param) else param


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


# Configurations of the base layers


_PER = ("block", "cell", "box")


def _split(
    selection: Selection, per: str, allowed: Sequence[str] = _PER
) -> list[Selection] | None:
    """Return the parts that get one shape each, or None for one shape."""
    if per not in allowed:
        msg = f"per {per!r}: use one of {', '.join(map(repr, allowed))}"
        raise ValueError(msg)
    if per in ("box", "region") or not selection.positions:
        return None
    if per == "cell":
        groups = [(p,) for p in selection.positions]
    else:
        groups = selection.blocks()
    if len(groups) == 1:
        return None
    parts = [replace(selection, positions=g) for g in groups]
    return parts


def _refuse_per(verb: str, props: dict[str, Any]) -> None:
    """Raise if a group-only verb gets ``per=``, which its ``**props`` would take."""
    if "per" in props:
        msg = (
            f"{verb} draws one shape over the whole selection and takes no per=; "
            f"for one {verb} per cell or block, call it on each part, "
            "e.g. with map_cells"
        )
        raise TypeError(msg)


def shade(
    selection: Selection,
    facecolor: Any = "0.9",
    *,
    per: str = "block",
    pad: Pad = 0,
    **props: Any,
) -> PatchLayer | LayerGroup:
    """Fill the box of a selection, above the cell fills and below the texts.

    Natural mode: switchable with ``per=``; one patch per block by default.

    Parameters
    ----------
    selection : Selection
        Cells to shade.
    facecolor : color
        Fill colour.
    per : {"block", "cell", "box"}
        Shapes to draw: one per rectangular block of adjacent selected cells, one
        per cell, or one over the box of the selection, gaps included. Title and
        empty rows and columns do not separate blocks. Blocks are taken in
        reading order: each starts at the first selected cell left over (from the
        top, then from the left), grows to the right along its row, then down
        while each next row covers the same columns. A rectangular selection is
        one block.
    pad : float or (float, float)
        Space added on each side of the cells, in points.
    **props
        Patch properties, as ``Patch.set``.

    Returns
    -------
    PatchLayer or LayerGroup
        The layer of the one shape, or a `LayerGroup` of one `PatchLayer` per
        shape.
    """
    parts = _split(selection, per)
    if parts is not None:
        layers = [shade(p, facecolor, per="box", pad=pad, **props) for p in parts]
        return LayerGroup(selection, layers)
    props.setdefault("edgecolor", "none")
    props.setdefault("linewidth", 0)
    layer = PatchLayer(selection, pad=pad, facecolor=facecolor, **props)
    return layer


_EDGE_NAMES = {"closed": "BRTL", "open": "", "horizontal": "BT", "vertical": "RL"}


def span(selection: Selection, text: str | None = None, **props: Any) -> LayerGroup:
    """Draw one cell over the box of a selection, above the table.

    Natural mode: per group; one span over the whole selection, no ``per=``.

    The span covers the texts and inner edges of the cells below it. Its fill
    and font come from the top-left cell of the box unless given; it has an edge
    only if that cell shows all four edges.

    Parameters
    ----------
    selection : Selection
        Cells to span, without gaps.
    text : str or None
        Text of the span. If None, the text of the top-left cell.
    **props
        ``facecolor``, ``edgecolor``, ``linewidth`` and ``zorder`` go to the
        rectangle; the rest are text properties, as ``Text.set`` (``ha`` sets the
        position too: left, center or right).

    Returns
    -------
    LayerGroup
        The rectangle layer and the text layer.

    Raises
    ------
    ValueError
        If the selection has gaps.
    TypeError
        On a plottable table, or if ``per`` is given.

    Notes
    -----
    A span covers the cell texts, it does not remove them. In vector output
    (PDF, SVG) the covered texts stay in the file and can be selected and
    copied. To withhold a value, leave it out of the data, e.g. with
    ``formats={col: lambda v: ""}`` in `table`.
    """
    _refuse_per("span", props)
    if len(selection.blocks()) > 1:
        msg = "span needs a box of cells without gaps; select the cells to join"
        raise ValueError(msg)
    table = _table(selection)
    corner = table.backend.cell(min(selection.rows), min(selection.cols))
    if not hasattr(corner, "visible_edges"):
        # plottable's cells are no artists: no edges, fill or text to copy
        msg = "span needs a table drawn by mtl.table; on plottable, use shade"
        raise TypeError(msg)
    edges = _EDGE_NAMES.get(corner.visible_edges, corner.visible_edges)
    edgecolor = corner.get_edgecolor() if set(edges) >= set("BRTL") else "none"
    rect_props = {
        "facecolor": props.pop("facecolor", corner.get_facecolor()),
        "edgecolor": props.pop("edgecolor", edgecolor),
        "linewidth": props.pop("linewidth", corner.get_linewidth()),
        # below the rules of a header style (TABLE_ZORDER + 0.1), which stay visible
        "zorder": props.pop("zorder", TABLE_ZORDER + 0.05),
    }
    cell_text = corner.get_text()
    if text is None:
        text = cell_text.get_text()
    props.setdefault("fontsize", cell_text.get_fontsize())
    props.setdefault("color", cell_text.get_color())
    props.setdefault("zorder", rect_props["zorder"] + 0.01)
    ha = props.setdefault("ha", "center")
    # matplotlib's cell pads its text by a fraction of the cell width; points here
    x, dx = {"left": (0, 2), "center": (0.5, 0), "right": (1, -2)}[ha]
    rect = PatchLayer(selection, **rect_props)
    label = TextLayer(selection, text, (x, 0.5), offset=(dx, 0), **props)
    group = LayerGroup(selection, [rect, label])
    return group


_SHAPES = ("box", "round", "ellipse", "circle")


def outline(
    selection: Selection,
    kind: str = "box",
    *,
    per: str = "block",
    pad: Pad = 0,
    rounding: float = 4,
    **props: Any,
) -> PatchLayer | LayerGroup:
    """Draw an outline around the box of a selection.

    Natural mode: switchable with ``per=``; one outline per block by default.

    Parameters
    ----------
    selection : Selection
        Cells to outline.
    kind : {"box", "round", "ellipse", "circle"}
        Shape: a rectangle, a rectangle with rounded corners, the ellipse in the
        box, or the circle around the box (diameter: its longer side).
    per : {"block", "cell", "box", "region"}
        Shapes to draw: one per rectangular block of adjacent selected cells, one
        per cell, or one over the box of the selection, gaps included, as in
        `shade`. ``"region"`` draws one outline along the outer border of the
        selected cells, with steps where the border steps, and one around each
        hole; only with ``kind="box"``.
    pad : float or (float, float)
        Space added on each side of the cells, in points.
    rounding : float
        Corner radius of ``"round"``, in points.
    **props
        Patch properties, as ``Patch.set``. Not filled unless ``fill=True`` or a
        ``facecolor`` is given.

    Returns
    -------
    PatchLayer or LayerGroup
        The layer of the one shape, or a `LayerGroup` of one `PatchLayer` per
        shape.
    """
    if kind not in _SHAPES:
        msg = f"kind {kind!r}: use one of {', '.join(map(repr, _SHAPES))}"
        raise ValueError(msg)
    if per == "region" and kind != "box":
        raise ValueError(f'per="region" draws a box outline, not kind {kind!r}')
    parts = _split(selection, per, (*_PER, "region"))
    if parts is not None:
        layers = [
            outline(p, kind, per="box", pad=pad, rounding=rounding, **props)
            for p in parts
        ]
        return LayerGroup(selection, layers)
    if "facecolor" not in props and "color" not in props:
        props.setdefault("fill", False)
    if per == "region" and len(selection.blocks()) > 1:
        return _region_outline(selection, pad, props)
    if kind == "round":
        return _round_box(selection, pad, rounding, props)
    patch = Rectangle((0, 0), 1, 1) if kind == "box" else Ellipse((0.5, 0.5), 1, 1)
    layer = PatchLayer(selection, patch, pad=pad, square=kind == "circle", **props)
    return layer


def _round_box(
    selection: Selection, pad: Pad, rounding: float, props: dict
) -> PatchLayer:
    # Rounded corners must stay round on screen, so the patch lives in display
    # coordinates and the layout hook refits it each time the table is placed.
    figure = _figure(selection)
    box = TransformedBbox(Bbox.unit(), selection_transform(selection, pad))
    patch = FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0")

    def refit() -> None:
        (x0, y0), (x1, y1) = box.get_points()
        radius = rounding * figure.dpi / 72
        patch.set_bounds(x0, y0, x1 - x0, y1 - y0)
        patch.set_boxstyle("round", pad=0, rounding_size=radius)

    refit()
    _table(selection).backend.on_layout(refit)
    layer = PatchLayer(selection, patch, **props)
    patch.set_transform(IdentityTransform())
    return layer


# an edge of the region border: start and end on the grid of cells (x right,
# y up), "x" or "y" for a vertical or horizontal edge, and the cell and its side
# that give the edge's place on screen
_Edge = tuple[tuple[int, int], tuple[int, int], str, tuple[int, int], str]


def _region_loops(selection: Selection) -> list[list[tuple[_Edge, _Edge]]]:
    """Return the border of the selected cells as loops of corners.

    Each loop runs counter-clockwise with the cells on its left; a hole runs the
    other way. A corner is the pair of edges that meet there: the vertical edge
    gives its x, the horizontal edge its y. Where two cells touch only at a
    corner, the border turns to stay with the same cell, so they get two loops.
    """
    rows, cols = selection._grid()
    chosen = set(selection.positions)

    def inside(i: int, j: int) -> bool:
        return (
            0 <= i < len(rows) and 0 <= j < len(cols) and (rows[i], cols[j]) in chosen
        )

    edges: list[_Edge] = []
    for i in range(len(rows)):
        for j in range(len(cols)):
            if not inside(i, j):
                continue
            cell = (rows[i], cols[j])
            if not inside(i + 1, j):
                edges.append(((j, -i - 1), (j + 1, -i - 1), "y", cell, "bottom"))
            if not inside(i, j + 1):
                edges.append(((j + 1, -i - 1), (j + 1, -i), "x", cell, "right"))
            if not inside(i - 1, j):
                edges.append(((j + 1, -i), (j, -i), "y", cell, "top"))
            if not inside(i, j - 1):
                edges.append(((j, -i), (j, -i - 1), "x", cell, "left"))
    starting: dict[tuple[int, int], list[_Edge]] = {}
    for edge in edges:
        starting.setdefault(edge[0], []).append(edge)

    def turn(edge: _Edge, nxt: _Edge) -> int:
        # 0 left, 1 straight on, 2 right: keep the cells on the left
        (ax, ay), (bx, by) = edge[0], edge[1]
        (cx, cy), (dx, dy) = nxt[0], nxt[1]
        cross = (bx - ax) * (dy - cy) - (by - ay) * (dx - cx)
        return 0 if cross > 0 else 1 if cross == 0 else 2

    used: set[_Edge] = set()
    loops = []
    for first in edges:
        if first in used:
            continue
        loop = [first]
        used.add(first)
        while True:
            edge = loop[-1]
            nxt = min(starting[edge[1]], key=lambda e: turn(edge, e))
            if nxt is first:
                break
            loop.append(nxt)
            used.add(nxt)
        n = len(loop)
        corners = [
            (loop[k], loop[(k + 1) % n])
            for k in range(n)
            if loop[k][2] != loop[(k + 1) % n][2]
        ]
        loops.append(corners)
    return loops


def _region_outline(selection: Selection, pad: Pad, props: dict) -> PatchLayer:
    # The border has steps, so the patch lives in display coordinates and the
    # layout hook refits it each time the table is placed.
    table = _table(selection)
    figure = _figure(selection)
    loops = _region_loops(selection)
    pad_x, pad_y = np.broadcast_to(np.asarray(pad, dtype=float), (2,))
    patch = PathPatch(Path(np.zeros((1, 2))))

    def refit() -> None:
        to_display = table.backend.get_transform()
        boxes: dict[tuple[int, int], Bbox] = {}

        def box(cell: tuple[int, int]) -> Bbox:
            if cell not in boxes:
                boxes[cell] = to_display.transform_bbox(table.backend.bounds(*cell))
            return boxes[cell]

        scale = figure.dpi / 72
        vertices: list[tuple[float, float]] = []
        codes: list[Any] = []
        for corners in loops:
            for k, pair in enumerate(corners):
                vertical, horizontal = pair if pair[0][2] == "x" else pair[::-1]
                bx, by = box(vertical[3]), box(horizontal[3])
                x = (
                    bx.x0 - pad_x * scale
                    if vertical[4] == "left"
                    else bx.x1 + pad_x * scale
                )
                y = (
                    by.y0 - pad_y * scale
                    if horizontal[4] == "bottom"
                    else by.y1 + pad_y * scale
                )
                vertices.append((x, y))
                codes.append(Path.MOVETO if k == 0 else Path.LINETO)
            vertices.append(vertices[-len(corners)])
            codes.append(Path.CLOSEPOLY)
        patch.set_path(Path(vertices, codes))

    refit()
    table.backend.on_layout(refit)
    layer = PatchLayer(selection, patch, **props)
    patch.set_transform(IdentityTransform())
    return layer


_EDGES = {
    "below": ([(0, 0), (1, 0)], 0),
    "above": ([(0, 1), (1, 1)], 0),
    "left": ([(0, 0), (0, 1)], 1),
    "right": ([(1, 0), (1, 1)], 1),
}


def rule(
    selection: Selection,
    where: str = "below",
    *,
    per: str = "block",
    trim: float = 0,
    **props: Any,
) -> PathLayer | LayerGroup:
    """Draw a line along one edge of the box of a selection.

    Natural mode: switchable with ``per=``; one line per block by default.

    Parameters
    ----------
    selection : Selection
        Cells to rule.
    where : {"below", "above", "left", "right"}
        Edge of the box.
    per : {"block", "cell", "box"}
        Lines to draw: one per rectangular block of adjacent selected cells, one
        per cell, or one along the box of the selection, gaps included, as in
        `shade`.
    trim : float
        Length cut from each end of the line, in points (booktabs' ``cmidrule``).
    **props
        Line properties, as ``Line2D.set``. Without a ``zorder`` the line sits
        above the cell edges, so it shows over a cell border.

    Returns
    -------
    PathLayer or LayerGroup
        The layer of the one line, or a `LayerGroup` of one `PathLayer` per line.
    """
    if where not in _EDGES:
        msg = f"where {where!r}: use one of {', '.join(map(repr, _EDGES))}"
        raise ValueError(msg)
    parts = _split(selection, per)
    if parts is not None:
        layers = [rule(p, where, per="box", trim=trim, **props) for p in parts]
        return LayerGroup(selection, layers)
    xy, axis = _EDGES[where]
    pad = (-trim, 0) if axis == 0 else (0, -trim)
    props.setdefault("color", "black")
    props.setdefault("linewidth", 0.8)
    props.setdefault("zorder", OUTLINE_ZORDER)
    layer = PathLayer(selection, xy, pad=pad, **props)
    return layer


def heat(
    selection: Selection,
    cmap: str | Colormap | None = None,
    norm: Normalize | None = None,
    *,
    by: str = "all",
    **props: Any,
) -> LayerGroup:
    """Fill each cell by its value through a colormap.

    Natural mode: per cell; one patch on each cell, no ``per=``.

    Parameters
    ----------
    selection : Selection
        Cells to colour. Cells without a numeric value are left as they are.
    cmap : str or matplotlib.colors.Colormap or None
        Colormap. If None, ``rcParams["image.cmap"]``.
    norm : matplotlib.colors.Normalize or None
        Value scale. If None, from the smallest to the largest value of each group.
    by : {"all", "row", "column"}
        Groups that get their own scale; only with ``norm=None``.
    **props
        Patch properties of each cell's fill, as ``Patch.set``.

    Returns
    -------
    LayerGroup
        One `PatchLayer` per coloured cell. ``mappable`` holds the scale for
        ``Figure.colorbar`` when ``by="all"``.
    """
    if by not in ("all", "row", "column"):
        raise ValueError(f"by {by!r}: use 'all', 'row' or 'column'")
    # None is the default colormap, as get_cmap(None) gives it; the stub refuses None
    cmap = colormaps.get_cmap(rcParams["image.cmap"] if cmap is None else cmap)
    values = pd.to_numeric(pd.Series(selection.values, dtype=object), errors="coerce")
    keys = {
        "all": [0] * len(values),
        "row": [row for row, _ in selection.positions],
        "column": [col for _, col in selection.positions],
    }[by]
    norms: dict[Any, Normalize] = {}
    for key in dict.fromkeys(keys):
        if norm is not None:
            norms[key] = norm
        else:
            group = values[[k == key for k in keys]].dropna()
            norms[key] = Normalize(group.min(), group.max())
    props.setdefault("edgecolor", "none")
    props.setdefault("linewidth", 0)
    layers = []
    for position, value, key in zip(selection.positions, values, keys, strict=True):
        if math.isnan(value):
            continue
        cell = replace(selection, positions=(position,))
        color = cmap(norms[key](value))
        layers.append(PatchLayer(cell, facecolor=color, **props))
    group = LayerGroup(selection, layers)
    if by == "all":
        group.mappable = ScalarMappable(norm=norms.get(0, norm), cmap=cmap)
    return group


def add_note(
    table: Table,
    text: str,
    *,
    side: str = "below",
    loc: str = "left",
    pad: float = 4,
    **props: Any,
) -> TextLayer:
    """Write a note below or above the table, as a source line.

    Parameters
    ----------
    table : Table
        Table to note.
    text : str
        Text of the note.
    side : {"below", "above"}
        Side of the table.
    loc : {"left", "center", "right"}
        Alignment with the table's edges.
    pad : float
        Space between the table and the note, in points. Notes below the table
        stack in the order they were added (footnote lists of `add_footnote`
        included): the pad is then the space to the note before.
    **props
        Text properties, as ``Text.set``.

    Returns
    -------
    TextLayer
    """
    if side not in ("below", "above"):
        raise ValueError(f"side {side!r}: use 'below' or 'above'")
    if loc not in ("left", "center", "right"):
        raise ValueError(f"loc {loc!r}: use 'left', 'center' or 'right'")
    x = {"left": 0.0, "center": 0.5, "right": 1.0}[loc]
    y, dy, va = (0.0, -pad, "top") if side == "below" else (1.0, pad, "bottom")
    props.setdefault("ha", loc)
    props.setdefault("va", va)
    props.setdefault("fontsize", "small")
    layer = TextLayer(table.cells[:, :], text, (x, y), offset=(0, dy), **props)
    if side == "below":
        _stack_below(table, layer.artist, pad)
    return layer


# texts below each table, in the order added, with the pad above each
_BELOW: weakref.WeakKeyDictionary[Table, list[tuple[Artist, float]]] = (
    weakref.WeakKeyDictionary()
)


def _stack_below(table: Table, text: Artist, pad: float) -> None:
    """Keep `text` `pad` points below the text added below `table` before it."""
    if table not in _BELOW:
        _BELOW[table] = []
        table.backend.on_layout(lambda: _restack(table))
    _BELOW[table].append((text, pad))


def _restack(table: Table) -> None:
    # each text sits on the table's transform, shifted down by the drawn height
    # of the texts above it, so it follows the table and the texts' sizes
    whole = table.cells[:, :].transform
    dpi = _figure(table.cells[:, :]).dpi_scale_trans
    bottom = top = whole.transform((0, 0))[1]
    stack = [(t, pad) for t, pad in _BELOW[table] if t.get_figure(root=False)]
    _BELOW[table] = stack
    for text, pad in stack:
        shift = (bottom - top) / dpi.get_matrix()[0, 0] - pad / 72
        text.set_transform(whole + ScaledTranslation(0, shift, dpi))
        bottom = text.get_window_extent().y0


def annotate(
    selection: Selection,
    text: str,
    xy: tuple[float, float] = (0.5, 0.5),
    xytext: tuple[float, float] | None = None,
    textcoords: Any = None,
    arrowprops: dict | None = None,
    *,
    per: str = "block",
    **kwargs: Any,
) -> LinkLayer | LayerGroup:
    """Annotate a point of a selection with a text, as ``Axes.annotate``.

    Natural mode: switchable with ``per=``; one annotation per block by default.

    Parameters
    ----------
    selection : Selection
        Cells to point at.
    text : str
        Text of the annotation.
    xy : (float, float)
        Point to annotate, in selection coordinates.
    xytext : (float, float) or None
        Position of the text, in `textcoords`. If None, at `xy`.
    textcoords : str, Transform or None
        Coordinates of `xytext`, as in ``Axes.annotate`` (e.g. ``"offset
        points"``). If None, selection coordinates.
    arrowprops : dict or None
        Arrow from the text to `xy`, as in ``Axes.annotate``.
    per : {"block", "cell", "box"}
        Annotations to draw: one per rectangular block of adjacent selected
        cells, one per cell, or one on the box of the selection, gaps included,
        as in `shade`. `xy` is in the coordinates of each part.
    **kwargs
        Text properties and other keywords of ``Axes.annotate``.

    Returns
    -------
    LinkLayer or LayerGroup
        The layer of the one annotation (its ``artist`` is the ``Annotation``),
        or a `LayerGroup` of one `LinkLayer` per annotation.
    """
    parts = _split(selection, per)
    if parts is not None:
        layers = [
            annotate(
                part,
                text,
                xy,
                xytext,
                textcoords,
                # each Annotation keeps its own arrow properties
                None if arrowprops is None else dict(arrowprops),
                per="box",
                **kwargs,
            )
            for part in parts
        ]
        return LayerGroup(selection, layers)
    layer = LinkLayer(
        selection,
        xy,
        text=text,
        xytext=xytext,
        textcoords=textcoords,
        arrowprops=arrowprops,
        **kwargs,
    )
    return layer
