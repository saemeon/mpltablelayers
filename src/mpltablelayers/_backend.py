"""Back ends: build a table artist from a spec and say where each drawn cell is.

A back end holds one table artist. Drawn positions are ``(row, col)``, row 0 at the
top, as in `TableSpec`.
"""

from __future__ import annotations

import functools
from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, Any, Protocol, cast

from matplotlib import colors as mcolors
from matplotlib.artist import Artist
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Patch
from matplotlib.path import Path
from matplotlib.table import Cell
from matplotlib.table import Table as _MplTableBase
from matplotlib.transforms import Bbox, Transform

from . import _hooks
from ._spec import TableSpec

__all__ = [
    "FILL_ZORDER",
    "TABLE_ZORDER",
    "VPAD_EM",
    "Backend",
    "BlumeBackend",
    "MatplotlibBackend",
    "PlottableBackend",
]

# A patch (zorder 1) or line (2) placed on a selection without a zorder sits
# between the cell fills and the cell texts; a text (3) sits above both.
FILL_ZORDER = 0.5
TABLE_ZORDER = 2.5
#: Space between a top- or bottom-aligned text and the cell edge, in em.
VPAD_EM = 0.25


def get_axes(artist: Artist) -> Axes:
    """Return the axes of an artist; raise if it is in none."""
    ax = artist.axes
    if not isinstance(ax, Axes):
        msg = f"{type(artist).__name__} is not in an axes"
        raise ValueError(msg)
    return ax


def get_figure(artist: Artist) -> Figure:
    """Return the root figure of an artist; raise if it is in none."""
    fig = artist.get_figure(root=True)
    if fig is None:
        msg = f"{type(artist).__name__} is not in a figure"
        raise ValueError(msg)
    return fig


def _align_vertically(cell: Any, renderer) -> None:
    """Move a cell's text to the top or the bottom of the cell, by its ``va``.

    matplotlib's cell centres its text at each draw, whatever its ``va``; a top
    or bottom text keeps `VPAD_EM` of its font size from the edge.
    """
    text = cell.get_text()
    va = text.get_verticalalignment()
    if va not in ("top", "bottom"):
        return
    bbox = cell.get_window_extent(renderer)
    pad = renderer.points_to_pixels(VPAD_EM * text.get_fontsize())
    x, _ = text.get_position()
    y = bbox.y1 - pad if va == "top" else bbox.y0 + pad
    text.set_position((x, y))


class Backend(Protocol):
    """What the layout core needs from a table artist."""

    @property
    def artist(self) -> Artist:
        """The table artist."""

    def build(
        self, spec: TableSpec, texts: Sequence[Sequence[str]], ax: Axes, **kwargs
    ) -> Artist:
        """Draw a table of ``spec.shape`` with one text per drawn cell."""

    def cell(self, row: int, col: int) -> Cell:
        """Return the artist of a drawn cell."""

    def bounds(self, row: int, col: int) -> Bbox:
        """Return the bounds of a drawn cell, in the coordinates of `transform`."""

    def get_transform(self) -> Transform:
        """Return the transform from cell coordinates to display coordinates."""

    def layout(self, renderer) -> None:
        """Place the cells now and run the layout callbacks."""

    def on_layout(self, func: Callable[[], None]) -> None:
        """Run `func` each time the cells are placed."""


# the mixin is placed before a Patch subclass, so super().draw is Patch.draw
_PatchBase = Patch if TYPE_CHECKING else object


class _BackFill(_PatchBase):
    """Mixin for a cell that leaves its fill to the back end."""

    def draw(self, renderer) -> None:
        # Patch.draw reads the private _facecolor; the public colour stays as set
        face = self._facecolor
        self._facecolor = (0.0, 0.0, 0.0, 0.0)
        try:
            super().draw(renderer)
        finally:
            self._facecolor = face

    def _set_text_position(self, renderer) -> None:
        # private in matplotlib, so its stub leaves it out
        super()._set_text_position(renderer)  # ty: ignore[unresolved-attribute]
        _align_vertically(self, renderer)

    def _mtl_required_width(self, renderer) -> float:
        """Return the cell width its text needs, in display units; 0 if no text."""
        # a mixin of Cell, whose members the Patch base of type checking lacks
        cell = cast(Cell, self)
        text = cell.get_text()
        if not text.get_text():
            return 0.0
        # an indent is a translation in the text's transform (identity otherwise)
        indent = abs(text.get_transform().transform((0, 0))[0])
        needed = text.get_window_extent(renderer).width + indent
        return needed / max(1 - 2 * cell.PAD, 0.1)


def _fit_label_columns(table: Any, renderer) -> None:
    """Widen the label columns of a table so that their texts fit.

    Only for a fixed font size: the auto font size shrinks the texts to fit instead.
    A column only grows. With a ``bbox``, the table scales all columns to fit it, so
    a label column is set to the width that is wide enough after that scaling.
    """
    fit_cols = getattr(table, "_mtl_fit_cols", ())
    ax = table.axes
    if not fit_cols or table._autoFontsize or ax is None or not ax.bbox.width:
        return
    cells = table.get_celld()
    rows = sorted({row for row, _ in cells})
    cols = sorted({col for _, col in cells})
    width = {col: cells[rows[0], col].get_width() for col in cols}
    need = {}
    for col in fit_cols:
        texts = [cells[row, col]._mtl_required_width(renderer) for row in rows]
        need[col] = max(texts, default=0.0) / ax.bbox.width
    target = dict(need)
    bbox = table._bbox
    if bbox is not None:
        total = bbox.width if isinstance(bbox, Bbox) else bbox[2]
        grow = {col for col in fit_cols if need[col] > 0}
        # a column already wide enough scales as the others do; drop it and repeat
        for _ in range(len(fit_cols) + 1):
            needed = sum(need[col] for col in grow)
            if not grow or needed >= total:
                return
            rest = sum(width[col] for col in cols if col not in grow)
            target = {col: need[col] * rest / (total - needed) for col in grow}
            wide = {col for col in grow if width[col] >= target[col]}
            if not wide:
                break
            grow -= wide
    for col, w in target.items():
        if w > width[col]:
            for row in rows:
                cells[row, col].set_width(w)


class _BackFillCell(_BackFill, Cell):
    """A matplotlib cell that leaves its fill to the back end."""


class _HookedTable(_MplTableBase):
    """A matplotlib table that runs its layout callbacks and leaves fills out."""

    _mtl_runs_hooks = True

    def add_cell(self, row: int, col: int, *args, **kwargs) -> Cell:
        cell = _BackFillCell((0, 0), *args, visible_edges=self.edges, **kwargs)
        self[row, col] = cell
        return cell

    def _update_positions(self, renderer) -> None:
        _fit_label_columns(self, renderer)
        # private in matplotlib, so its stub leaves it out
        super()._update_positions(renderer)  # ty: ignore[unresolved-attribute]
        _hooks.run_hooks(self)


class _CellFills(Artist):
    """Draw the fills of a table's cells, as a layer behind the table."""

    def __init__(self, table: _MplTableBase) -> None:
        super().__init__()
        self._table = table
        self.set_zorder(FILL_ZORDER)
        self.set_in_layout(False)

    def draw(self, renderer) -> None:
        if not (self.get_visible() and self._table.get_visible()):
            return
        cells = self._table.get_celld()
        renderer.open_group("table_fills", gid=self.get_gid())
        for key in sorted(cells):
            cell = cells[key]
            face = cell.get_facecolor()
            alpha = mcolors.to_rgba(face)[3]
            if not cell.get_visible() or not cell.get_fill() or alpha == 0:
                continue
            gc = renderer.new_gc()
            gc.set_linewidth(0)
            gc.set_antialiased(cell.get_antialiased())
            gc.set_snap(cell.get_snap())
            # a patch's transform maps its unit rectangle to display coordinates
            renderer.draw_path(gc, Path.unit_rectangle(), cell.get_transform(), face)
            gc.restore()
        renderer.close_group("table_fills")
        self.stale = False


class MatplotlibBackend:
    """Back end for matplotlib's `Table`.

    The cell fills are drawn by a separate artist at `FILL_ZORDER`, the cell edges
    and texts by the table at `TABLE_ZORDER`, so a layer can sit between a cell's
    fill and its text.
    """

    def __init__(self) -> None:
        self._artist: _HookedTable | None = None
        self.fills: _CellFills | None = None

    @property
    def artist(self) -> _HookedTable:
        """The table artist; `build` makes it."""
        if self._artist is None:
            raise ValueError("the table is not built yet: call build first")
        return self._artist

    def _table_class(self) -> type:
        return _HookedTable

    def _add_table(self, ax: Axes, table: _MplTableBase) -> None:
        ax.add_table(table)

    def build(
        self,
        spec: TableSpec,
        texts: Sequence[Sequence[str]],
        ax: Axes,
        *,
        loc: str = "center",
        bbox: Bbox | Sequence[float] | None = None,
        edges: str = "closed",
        cellLoc: str = "right",  # noqa: N803 (matplotlib's name)
        fontsize: float | None = None,
        **kwargs,
    ) -> _HookedTable:
        """Draw the table in `ax`; other keyword arguments go to `Table`."""
        n_rows, n_cols = spec.shape
        table = self._table_class()(ax, loc, bbox, **kwargs)
        table.edges = edges
        table.set_zorder(TABLE_ZORDER)
        height = table._approx_text_height()
        for row in range(n_rows):
            for col in range(n_cols):
                table.add_cell(
                    row,
                    col,
                    width=1.0 / n_cols,
                    height=height,
                    text=texts[row][col],
                    facecolor="w",
                    loc=cellLoc,
                )
        # the label columns grow to fit their texts, at each layout
        table._mtl_fit_cols = tuple(range(spec.n_label_cols))
        if fontsize is not None:
            # as with ax.table, a given font size is kept, not shrunk to fit
            table.auto_set_font_size(False)
            table.set_fontsize(fontsize)
        self._add_table(ax, table)
        self._artist = table
        self.fills = _CellFills(table)
        ax.add_artist(self.fills)
        # the layout trigger runs the layout before any layer in the axes draws
        _hooks.on_layout(table, lambda: None)
        return table

    def cell(self, row: int, col: int) -> Cell:
        """Return the cell at a drawn position."""
        return self.artist[row, col]

    def bounds(self, row: int, col: int) -> Bbox:
        """Return the bounds of a drawn cell, in axes coordinates."""
        cell = self.artist[row, col]
        x, y, w, h = cell.get_x(), cell.get_y(), cell.get_width(), cell.get_height()
        return Bbox.from_bounds(x, y, w, h)

    def get_transform(self) -> Transform:
        """Return the table's transform (the axes coordinates)."""
        return self.artist.get_transform()

    def layout(self, renderer) -> None:
        """Place the cells now and run the layout callbacks."""
        if renderer is None:
            # private in matplotlib, so its stub leaves it out
            renderer = get_figure(self.artist)._get_renderer()  # ty: ignore[unresolved-attribute]
        self.artist._update_positions(renderer)

    def on_layout(self, func: Callable[[], None]) -> None:
        """Run `func` each time the table has placed its cells."""
        _hooks.on_layout(self.artist, func)


@functools.cache
def _blume_classes() -> tuple[type, type]:
    """Return the cell and table classes of the blume back end."""
    try:
        from blume import table as blume_table
    except ImportError as err:
        msg = "backend='blume' needs the blume package: pip install blume"
        raise ImportError(msg) from err

    class _BlumeCell(_BackFill, blume_table.Cell):
        """A blume cell with matplotlib's cell interface, which the styles use.

        blume pads a text by a multiple of the font size and aligns it by ``loc``
        at each draw; here the text's own alignment counts, as in matplotlib, and
        ``PAD`` (a fraction of the cell width) replaces blume's pad once set.
        """

        def __init__(self, *args: Any, loc: str | None = None, **kwargs: Any):
            super().__init__(*args, loc=loc, **kwargs)
            self._text.set_horizontalalignment(self._loc)
            self._text.set_verticalalignment("center_baseline")
            self._mtl_pad: float | None = None

        def get_text(self) -> Any:
            """Return the cell's text artist."""
            return self._text

        @property
        def PAD(self) -> float:  # noqa: N802 (matplotlib's name)
            """Space between the text and the edge, as a fraction of the width."""
            if self._mtl_pad is not None:
                return self._mtl_pad
            width = self.get_window_extent().width
            return self._get_horizontal_pad() / width if width else 0.0

        @PAD.setter
        def PAD(self, value: float) -> None:  # noqa: N802
            self._mtl_pad = value
            self.stale = True

        def _get_horizontal_pad(self) -> float:
            if self._mtl_pad is None:
                return super()._get_horizontal_pad()
            return self._mtl_pad * self.get_window_extent().width

        def _mtl_required_width(self, renderer) -> float:
            text = self._text
            if not text.get_text():
                return 0.0
            indent = abs(text.get_transform().transform((0, 0))[0])
            width = text.get_window_extent(renderer).width + indent
            if self._mtl_pad is not None:
                return width / max(1 - 2 * self._mtl_pad, 0.1)
            return width + 2 * super()._get_horizontal_pad()

        def _set_text_position(self, renderer) -> None:
            x0, y0, width, height = self.get_window_extent(renderer).bounds
            ha = self._text.get_horizontalalignment()
            pad = self._get_horizontal_pad()
            x = {"left": x0 + pad, "center": x0 + width / 2}.get(ha, x0 + width - pad)
            self._text.set_position((x, y0 + height / 2))
            _align_vertically(self, renderer)

    class _BlumeTable(blume_table.Table):
        """A blume table that runs its layout callbacks and leaves fills out."""

        _mtl_runs_hooks = True

        def add_cell(self, row: int, col: int, *args, **kwargs) -> _BlumeCell:
            cell = _BlumeCell((0, 0), *args, visible_edges=self.edges, **kwargs)
            self[row, col] = cell
            return cell

        def _update_positions(self, renderer) -> None:
            _fit_label_columns(self, renderer)
            super()._update_positions(renderer)
            _hooks.run_hooks(self)

    return _BlumeCell, _BlumeTable


class BlumeBackend(MatplotlibBackend):
    """Back end for blume's `Table`, a fork of matplotlib's.

    It draws as `MatplotlibBackend` does; blume keeps its own auto font size and
    text padding.
    """

    def _table_class(self) -> type:
        return _blume_classes()[1]

    def _add_table(self, ax: Axes, table: Artist) -> None:
        # Axes.add_table accepts only matplotlib's Table
        ax.add_artist(table)


class _PlottableLayout(Artist):
    """Run the layout callbacks of a plottable table when its axes draws.

    plottable places its cells once, in data coordinates. Callbacks that fit an
    element in display coordinates (a round box) still need each draw.
    """

    zorder = float("-inf")

    def __init__(self, table: Any) -> None:
        super().__init__()
        self.table = table
        self.callbacks: list[Callable[[], None]] = []
        self.set_in_layout(False)

    def draw(self, renderer) -> None:
        for func in self.callbacks:
            func()
        self.stale = False


class PlottableBackend:
    """Back end that wraps a table plottable drew.

    Drawn row 0 is plottable's column-label row, drawn row ``r + 1`` its data row
    ``r``; drawn column 0 is its index column. Column groups are not part of the
    grid.

    Attributes
    ----------
    table : plottable.Table
        The wrapped table.
    artist : matplotlib.artist.Artist
        An empty artist in the table's axes that runs the layout callbacks.
    """

    def __init__(self, table: Any) -> None:
        self.table = table
        # plottable inverts the y axis; TransformedBbox keeps (0, 0) of a
        # selection at its bottom left on screen all the same
        self.artist = _PlottableLayout(table)
        table.ax.add_artist(self.artist)

    def build(self, *args: Any, **kwargs: Any) -> Artist:
        """Fail: a plottable table is wrapped, not built."""
        msg = "plottable tables are wrapped, not built: use Table.wrap"
        raise NotImplementedError(msg)

    def cell(self, row: int, col: int) -> Any:
        """Return plottable's cell at a drawn position."""
        if row == 0:
            return self.table.col_label_row.cells[col]
        return self.table.cells[row - 1, col]

    def bounds(self, row: int, col: int) -> Bbox:
        """Return the bounds of a drawn cell, in data coordinates."""
        cell = self.cell(row, col)
        return Bbox.from_bounds(cell.x, cell.y, cell.width, cell.height)

    def get_transform(self) -> Transform:
        """Return the table's transform (the data coordinates of its axes)."""
        return self.table.ax.transData

    def layout(self, renderer) -> None:
        """Run the layout callbacks; plottable's cells do not move."""
        self.artist.draw(renderer)

    def on_layout(self, func: Callable[[], None]) -> None:
        """Run `func` each time the table's axes draws."""
        self.artist.callbacks.append(func)
