"""Selections: drawn cells of a table, with a transform and the verbs.

The cells come from the selection engine (`mpltablelayers._select`), which
resolves pandas keys to positions; a `Selection` binds them to a drawn table.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field, fields
from functools import cached_property
from typing import TYPE_CHECKING, Any

from ._select import keys
from ._select.cells import Cell, Cells
from ._select.spec import Region

if TYPE_CHECKING:
    from matplotlib.transforms import Bbox, Transform

    from ._table import Table

__all__ = ["Selection"]


@dataclass(frozen=True, eq=False)
class Selection(Cells):
    """Drawn cells of a table, with the data keys behind them.

    Attributes
    ----------
    spec : TableSpec
        Spec the positions refer to.
    positions : tuple of (int, int)
        Drawn row and column of each selected cell, in selection order, each once.
    row_key, col_key : object
        Keys the selection was made with, for error messages.
    table : Table or None
        Drawn table the selection is bound to; None for a selection on a spec only.
    """

    table: Table | None = field(default=None, repr=False)

    @classmethod
    def _of(cls, cells: Cells, table: Table | None) -> Selection:
        """Bind cells of the engine to a drawn table."""
        values = {f.name: getattr(cells, f.name) for f in fields(Cells)}
        selection = cls(**values, table=table)
        return selection

    @cached_property
    def transform(self) -> Transform:
        """Transform from selection coordinates to display coordinates.

        (0, 0) is the bottom left and (1, 1) the top right of the bounding box of
        the selected cells, as ``ax.transAxes`` is for an axes. It follows the
        cells when the table is laid out again or the figure is resized, so any
        artist placed with it rides on the cells. For a selection with gaps (e.g.
        from `where`), the box covers the gaps too; `shade`, `outline` and `rule`
        draw one shape per block of adjacent cells instead (``per="block"``).
        """
        return self._bound()._transform(self._nonempty())

    def get_window_extent(self, renderer: Any = None) -> Bbox:
        """Return the bounding box of the selected cells, in display coordinates.

        Lays the table out first, with `renderer` if given.
        """
        from matplotlib.transforms import Bbox

        self._bound()._layout(renderer)
        extent = Bbox(self.transform.transform([[0.0, 0.0], [1.0, 1.0]]))
        return extent

    def __call__(self, renderer: Any = None) -> Bbox:
        """Return `get_window_extent`, so a selection is a valid ``xycoords``."""
        return self.get_window_extent(renderer)

    @property
    def values(self) -> list[Any]:
        """Data value of each selected cell, in the order of `positions`.

        None for a cell outside the body (header, label, title or empty cell).
        """
        data = self._bound().data
        values = []
        for row, col in self.positions:
            row_track, col_track = self.spec.region(row, col)
            if row_track.region is Region.BODY and col_track.region is Region.BODY:
                values.append(data.iat[row_track.pos, col_track.pos])
            else:
                values.append(None)
        return values

    def _bound(self) -> Table:
        if self.table is None:
            msg = "the selection is not bound to a drawn table; select from a Table"
            raise ValueError(msg)
        return self.table

    def _nonempty(self) -> tuple[Cell, ...]:
        if not self.positions:
            raise ValueError("the selection holds no cell")
        return self.positions

    def iter_cells(self) -> Iterator[Selection]:
        """Iterate over the selected cells, each as a selection of one cell.

        The cells come in reading order: row by row from the top, each row from
        the left, whatever the selection order. Each is a `Selection` of the same
        table, so every verb works on it, as the parts that pandas' ``items``
        and ``iterrows`` yield are frames and series.

        Yields
        ------
        Selection
            One selected cell.

        Examples
        --------
        >>> for cell in t.loc[:, "Q4"].iter_cells():
        ...     cell.set(color="C3" if cell.values[0] < 0 else "black")
        """
        yield from super().iter_cells()

    def set(self, **props: Any) -> Selection:
        """Set properties of the selected cells, their texts, rows and columns.

        A key goes to one place. Cell keys: ``facecolor``, ``edgecolor``,
        ``linewidth`` (the edge width), ``linestyle``, ``fill``, ``hatch``,
        ``antialiased``, ``visible_edges`` ("closed", "open", "horizontal",
        "vertical" or a substring of "BRTL") and ``pad`` (horizontal text padding,
        in em of the cell's font size). Text keys: any property of
        `matplotlib.text.Text`, e.g. ``color``, ``fontweight``, ``fontsize``,
        ``ha``, ``va``, ``visible`` or ``text``. A key that a cell and a text both
        have (``color``, ``alpha``, ``visible``, ``zorder``) goes to the text.
        Row and column keys: ``height`` and ``width``. matplotlib's aliases work
        (``fc``, ``lw``, ``ha``, ``va``, ...).
        Natural mode: per cell; each selected cell gets the properties, so there
        is no ``per=``.

        A text over several cells (a spanning header label, a title text) is the
        text of each cell it covers: a text key set on any of them sets it.

        Parameters
        ----------
        **props
            Properties to set. ``height`` is a multiple of the table's base row
            height (1.2 em) and sets every selected row as a whole; a row with a
            text of several lines is at least as high as that text needs.
            ``width`` is in em of the table's font size and sets every selected
            column as a whole, also a label column; it stays when the figure
            changes size. ``va="top"`` or
            ``"bottom"`` places the text a quarter of its font size from the edge.

        Returns
        -------
        Selection
            The selection itself, so calls chain.

        Raises
        ------
        AttributeError
            If a key is neither a cell nor a text property; nothing is set.
        NotImplementedError
            On a plottable table, for ``height``, ``width``, ``va``, ``pad`` and
            ``visible_edges``.

        Warns
        -----
        UserWarning
            Once per table, for ``fontsize`` while the table sizes its font
            automatically, which overwrites the size at each draw.

        Examples
        --------
        >>> t.header[0, :].set(fontweight="bold", height=1.4, va="bottom")
        >>> t.loc["Total", :].set(facecolor="0.9", linewidth=1.5, visible_edges="T")
        >>> t.labels[:].set(visible=False)
        """
        from . import _cellprops

        _cellprops.apply(self, props)
        return self

    # a bound selection takes its data from the table; the public signature stays
    def where(self, cond: Any) -> Selection:  # ty: ignore[invalid-method-override]
        """Return the selected cells that meet a condition, as ``DataFrame.where``.

        The condition sees the data of the selected body cells: the rows and
        columns of `data` they cover, with the cells outside the selection set
        to NaN, as after an earlier ``where``. The result keeps the selection
        order and may have gaps; `shade`, `outline` and `rule` then draw one shape per
        block of adjacent cells.

        Parameters
        ----------
        cond : pandas.Series, pandas.DataFrame, array, callable or pd.col expression
            Condition. A ``pd.col`` expression (pandas 3) or a boolean Series is a
            row condition: it keeps every selected cell of a data row where it is
            True, row-label and empty columns included. A ``pd.col`` name is a
            column of the data seen or a row-index level, as for `loc`. A boolean
            DataFrame, or a boolean array of the shape of the data seen, is a cell
            mask: it keeps the selected body cells where it is True. A callable is
            called with the data seen and returns either. A Series or DataFrame is
            aligned by labels; a label it lacks counts as False.

        Returns
        -------
        Selection
            The cells that meet the condition, on the same table.

        Raises
        ------
        ValueError
            If the selection holds no body cell; if the condition is not boolean,
            has the wrong shape or shares no label with the data seen; or if a
            ``pd.col`` expression gives a DataFrame (a top level of MultiIndex
            columns), where pandas' ``where`` would select nothing, silently.

        Examples
        --------
        >>> t.loc[:, ["Q3", "Q4"]].where(pd.col("Q4") > 10).shade()
        >>> t.loc[:, :].where(lambda d: d == d.max()).outline()
        """
        data = self._bound().data
        found = Cells.where(self, cond, data).positions
        selection = Selection(self.spec, found, self.row_key, self.col_key, self.table)
        return selection

    def _with(self, positions: tuple[Cell, ...]) -> Selection:
        # a plain Selection, also from a subclass such as _Titles
        return Selection(self.spec, positions, table=self.table)

    def _same(self, other: Cells) -> Cells:
        if not isinstance(other, Selection) or other.table is not self.table:
            raise ValueError("a set operation needs two selections of the same table")
        return super()._same(other)

    # Layers: one-line delegates to `layers`, imported late (matplotlib).

    def shade(self, *args: Any, **kwargs: Any) -> Any:
        """Fill the box of the selection; see `mpltablelayers.shade`."""
        from . import layers

        return layers.shade(self, *args, **kwargs)

    def span(self, *args: Any, **kwargs: Any) -> Any:
        """Draw one cell over the selection; see `mpltablelayers.span`."""
        from . import layers

        return layers.span(self, *args, **kwargs)

    def outline(self, *args: Any, **kwargs: Any) -> Any:
        """Outline the selection; see `mpltablelayers.outline`."""
        from . import layers

        return layers.outline(self, *args, **kwargs)

    def annotate(self, *args: Any, **kwargs: Any) -> Any:
        """Annotate a point of the selection; see `mpltablelayers.annotate`."""
        from . import layers

        return layers.annotate(self, *args, **kwargs)

    def rule(self, *args: Any, **kwargs: Any) -> Any:
        """Draw a line along one edge; see `mpltablelayers.rule`."""
        from . import layers

        return layers.rule(self, *args, **kwargs)

    def heat(self, *args: Any, **kwargs: Any) -> Any:
        """Fill each cell by its value; see `mpltablelayers.heat`."""
        from . import layers

        return layers.heat(self, *args, **kwargs)

    def data_bars(self, *args: Any, **kwargs: Any) -> Any:
        """Draw a bar in each cell by its value; see `mpltablelayers.data_bars`."""
        from . import cellmarks

        return cellmarks.data_bars(self, *args, **kwargs)

    def icons(self, *args: Any, **kwargs: Any) -> Any:
        """Draw an icon in each cell by its value; see `mpltablelayers.icons`."""
        from . import cellmarks

        return cellmarks.icons(self, *args, **kwargs)

    def delta_arrows(self, *args: Any, **kwargs: Any) -> Any:
        """Draw an arrow in each cell by its sign; see `mpltablelayers.delta_arrows`."""
        from . import cellmarks

        return cellmarks.delta_arrows(self, *args, **kwargs)

    def highlight_max(self, *args: Any, **kwargs: Any) -> Any:
        """Shade the largest values; see `mpltablelayers.highlight_max`."""
        from . import highlight

        return highlight.highlight_max(self, *args, **kwargs)

    def highlight_min(self, *args: Any, **kwargs: Any) -> Any:
        """Shade the smallest values; see `mpltablelayers.highlight_min`."""
        from . import highlight

        return highlight.highlight_min(self, *args, **kwargs)

    def highlight_between(self, *args: Any, **kwargs: Any) -> Any:
        """Shade values in a range; see `mpltablelayers.highlight_between`."""
        from . import highlight

        return highlight.highlight_between(self, *args, **kwargs)

    def highlight_null(self, *args: Any, **kwargs: Any) -> Any:
        """Shade missing values; see `mpltablelayers.highlight_null`."""
        from . import highlight

        return highlight.highlight_null(self, *args, **kwargs)

    def add_bracket(self, *args: Any, **kwargs: Any) -> Any:
        """Bracket one side of the selection; see `mpltablelayers.add_bracket`."""
        from . import brackets

        return brackets.add_bracket(self, *args, **kwargs)

    def add_badge(self, *args: Any, **kwargs: Any) -> Any:
        """Write a badge next to the selection; see `mpltablelayers.add_badge`."""
        from . import brackets

        return brackets.add_badge(self, *args, **kwargs)

    def add_footnote(self, *args: Any, **kwargs: Any) -> Any:
        """Mark each cell and list the note; see `mpltablelayers.add_footnote`."""
        from . import footnotes

        return footnotes.add_footnote(self, *args, **kwargs)

    def add_axes(self, *args: Any, **kwargs: Any) -> Any:
        """Add an axes over the selection; see `mpltablelayers.add_axes`."""
        from . import cellaxes

        return cellaxes.add_axes(self, *args, **kwargs)

    def add_row_axes(self, *args: Any, **kwargs: Any) -> Any:
        """Add an axes on the column centres; see `mpltablelayers.add_row_axes`."""
        from . import links

        return links.add_row_axes(self, *args, **kwargs)

    def add_column_axes(self, *args: Any, **kwargs: Any) -> Any:
        """Add an axes on the row centres; see `mpltablelayers.add_column_axes`."""
        from . import links

        return links.add_column_axes(self, *args, **kwargs)

    def add_color_key(self, *args: Any, **kwargs: Any) -> Any:
        """Draw a swatch beside each cell; see `mpltablelayers.add_color_key`."""
        from . import links

        return links.add_color_key(self, *args, **kwargs)

    def add_connection(self, *args: Any, **kwargs: Any) -> Any:
        """Draw a line to another axes or table; see `mpltablelayers.add_connection`."""
        from . import links

        return links.add_connection(self, *args, **kwargs)


@dataclass(frozen=True, eq=False)
class _Titles(Selection):
    """All title rows, which also select title rows by label: ``t.titles["A"]``."""

    def __getitem__(self, key: Any) -> Selection:
        selection = Selection._of(keys.titles(self.spec, key), self.table)
        return selection
