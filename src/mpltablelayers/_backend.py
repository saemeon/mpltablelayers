"""Back ends: build a table artist from a spec and say where each drawn cell is.

A back end holds one table artist. Drawn positions are ``(row, col)``, row 0 at the
top, as in `TableSpec`.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Protocol

from matplotlib.artist import Artist
from matplotlib.axes import Axes
from matplotlib.path import Path
from matplotlib.table import Cell
from matplotlib.table import Table as _MplTableBase
from matplotlib.transforms import Bbox, Transform

from . import _hooks
from ._spec import TableSpec

__all__ = ["FILL_ZORDER", "TABLE_ZORDER", "Backend", "MatplotlibBackend"]

# A patch (zorder 1) or line (2) placed on a selection without a zorder sits
# between the cell fills and the cell texts; a text (3) sits above both.
FILL_ZORDER = 0.5
TABLE_ZORDER = 2.5


class Backend(Protocol):
    """What the layout core needs from a table artist."""

    artist: Artist

    def build(
        self, spec: TableSpec, texts: Sequence[Sequence[str]], ax: Axes, **kwargs
    ) -> Artist:
        """Draw a table of ``spec.shape`` with one text per drawn cell."""

    def cell(self, row: int, col: int) -> Artist:
        """Return the artist of a drawn cell."""

    def bounds(self, row: int, col: int) -> Bbox:
        """Return the bounds of a drawn cell, in the coordinates of `transform`."""

    def get_transform(self) -> Transform:
        """Return the transform from cell coordinates to display coordinates."""

    def layout(self, renderer) -> None:
        """Place the cells now and run the layout callbacks."""

    def on_layout(self, func: Callable[[], None]) -> None:
        """Run `func` each time the cells are placed."""


class _BackFillCell(Cell):
    """A cell that leaves its fill to the back end."""

    def draw(self, renderer) -> None:
        # Patch.draw reads the private _facecolor; the public colour stays as set
        face = self._facecolor
        self._facecolor = (0.0, 0.0, 0.0, 0.0)
        try:
            super().draw(renderer)
        finally:
            self._facecolor = face


class _HookedTable(_MplTableBase):
    """A matplotlib table that runs its layout callbacks and leaves fills out."""

    _mtl_runs_hooks = True

    def add_cell(self, row: int, col: int, *args, **kwargs) -> Cell:
        cell = _BackFillCell((0, 0), *args, visible_edges=self.edges, **kwargs)
        self[row, col] = cell
        return cell

    def _update_positions(self, renderer) -> None:
        super()._update_positions(renderer)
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
            if not cell.get_visible() or not cell.get_fill() or face[3] == 0:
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
        self.artist: _HookedTable | None = None
        self.fills: _CellFills | None = None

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
        table = _HookedTable(ax, loc, bbox, **kwargs)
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
        if fontsize is not None:
            table.set_fontsize(fontsize)
        ax.add_table(table)
        self.artist = table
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
            renderer = self.artist.get_figure(root=True)._get_renderer()
        self.artist._update_positions(renderer)

    def on_layout(self, func: Callable[[], None]) -> None:
        """Run `func` each time the table has placed its cells."""
        _hooks.on_layout(self.artist, func)
