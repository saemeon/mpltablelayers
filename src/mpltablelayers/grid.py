"""Select drawn cells by data labels, data positions or drawn positions.

`loc` follows pandas' ``DataFrame.loc``, `iloc` follows ``DataFrame.iloc``, and
`cells` takes drawn positions, header and inserted rows and columns included.
"""

from __future__ import annotations

import contextlib
import warnings
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field, replace
from functools import cached_property
from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd

from ._spec import Region, TableSpec, _data_pos

_EXPRESSION: type | None
try:
    from pandas.api import typing as _pandas_typing

    _EXPRESSION = _pandas_typing.Expression
except AttributeError:  # pandas < 3 has no pd.col
    _EXPRESSION = None

if TYPE_CHECKING:
    from matplotlib.transforms import Bbox, Transform

    from ._table import Table

__all__ = [
    "Indexer",
    "Selection",
    "body",
    "cells",
    "header",
    "iloc",
    "labels",
    "loc",
    "rows",
    "titles",
]

Cell = tuple[int, int]
_NO_KEY = "no key of the DataFrame; give a full key, e.g. a tuple of a MultiIndex"
_MASK = (
    "a boolean mask has one value per data row ({n_rows}) or data column "
    "({n_cols}); inserted rows and columns (empty rows from the data included) "
    "are not data rows"
)
_NO_DATA = (
    "a function or pd.col key needs the data; select from a Table (t.loc), "
    "not from a TableSpec"
)
_NOT_A_LEVEL = (
    "{name!r} is no column level; in the column position, pd.col names a column "
    "level: {levels}"
)
_NOT_FOUND = (
    "Column {name!r} not found in the data columns or the row-index levels {levels}"
)
_BOTH = (
    "{name!r} is both a data column and a row-index level; rename one, e.g. with "
    "rename_axis"
)
_NOT_BOOLEAN = "a condition is boolean, not of dtype {dtype}"
_EXPR_FRAME = (
    "{key!r} gives a DataFrame, not one value per row: pd.col of a top level of "
    "MultiIndex columns; give a full key, e.g. pd.col(('2025', 'H1')), or reduce "
    "it, e.g. pd.col('2025').max(axis=1)"
)


@dataclass(frozen=True, eq=False)
class Selection:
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

    spec: TableSpec
    positions: tuple[Cell, ...]
    row_key: Any = None
    col_key: Any = None
    table: Table | None = field(default=None, repr=False)

    def __len__(self) -> int:
        return len(self.positions)

    def __iter__(self) -> Iterator[Cell]:
        return iter(self.positions)

    @property
    def rows(self) -> list[int]:
        """Drawn rows of the selection, from the top, each once."""
        return sorted({row for row, _ in self.positions})

    @property
    def cols(self) -> list[int]:
        """Drawn columns of the selection, from the left, each once."""
        return sorted({col for _, col in self.positions})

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

    def _grid(self) -> tuple[list[int], list[int]]:
        """Return the drawn rows and columns that count for adjacency.

        Every row and column from the first to the last selected one, except
        inserted ones (title and empty) without a selected cell: a column
        selected across a title row stays one block.
        """
        rows, cols = self.rows, self.cols
        if not rows:
            return [], []
        inserted = (Region.TITLE, Region.EMPTY)
        drawn_rows, drawn_cols = self.spec.drawn_rows, self.spec.drawn_cols
        grid_rows = [
            r
            for r in range(rows[0], rows[-1] + 1)
            if r in rows or drawn_rows[r].region not in inserted
        ]
        grid_cols = [
            c
            for c in range(cols[0], cols[-1] + 1)
            if c in cols or drawn_cols[c].region not in inserted
        ]
        return grid_rows, grid_cols

    def _blocks(self) -> list[tuple[Cell, ...]]:
        """Split the selection into rectangular blocks of adjacent cells.

        Blocks are found in reading order: each starts at the first selected cell
        not yet in a block (from the top, then from the left), grows to the right
        while the row goes on, then down while each next row covers the same
        columns. A rectangular selection is one block. Each block keeps the
        selection order.
        """
        rows, cols = self._grid()
        free = set(self.positions)
        blocks = []
        for i, row in enumerate(rows):
            for j, col in enumerate(cols):
                if (row, col) not in free:
                    continue
                j1 = j
                while j1 + 1 < len(cols) and (row, cols[j1 + 1]) in free:
                    j1 += 1
                i1 = i
                while i1 + 1 < len(rows) and all(
                    (rows[i1 + 1], cols[k]) in free for k in range(j, j1 + 1)
                ):
                    i1 += 1
                cells = {
                    (rows[a], cols[b])
                    for a in range(i, i1 + 1)
                    for b in range(j, j1 + 1)
                }
                free -= cells
                blocks.append(tuple(p for p in self.positions if p in cells))
        return blocks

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
        for position in sorted(self.positions):
            yield Selection(self.spec, (position,), table=self.table)

    def keys(self) -> list[tuple[Any, Any] | None]:
        """Return the data keys of each cell; None for a cell outside the body."""
        keys = [self.spec.data_key(row, col) for row, col in self.positions]
        return keys

    def one(self) -> Cell:
        """Return the drawn position of the only selected cell.

        Raises
        ------
        ValueError
            If the selection does not hold exactly one cell.
        """
        if len(self.positions) == 1:
            return self.positions[0]
        n_rows, n_cols = len(self.rows), len(self.cols)
        if n_rows != 1 or n_cols == 1:
            what, key, n = "row", self.row_key, n_rows
        else:
            what, key, n = "column", self.col_key, n_cols
        msg = (
            f"{what} {key!r} is drawn {n} times; "
            "give the cell by its position (.iloc or .cells)"
        )
        raise ValueError(msg)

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

    def where(self, cond: Any) -> Selection:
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
        found = _where(self, data, cond)
        selection = Selection(self.spec, found, self.row_key, self.col_key, self.table)
        return selection

    # Set operations, as on pandas.Index; the result may have gaps.

    def __or__(self, other: Any) -> Selection:
        """Return the cells of either selection: self's first, then other's."""
        if not isinstance(other, Selection):
            return NotImplemented
        found = _unique([*self.positions, *self._same(other).positions])
        return Selection(self.spec, found, table=self.table)

    def __and__(self, other: Any) -> Selection:
        """Return the cells of both selections, in the order of self."""
        if not isinstance(other, Selection):
            return NotImplemented
        theirs = set(self._same(other).positions)
        found = tuple(p for p in self.positions if p in theirs)
        return Selection(self.spec, found, table=self.table)

    def __sub__(self, other: Any) -> Selection:
        """Return the cells of self that are not in other, in the order of self."""
        if not isinstance(other, Selection):
            return NotImplemented
        theirs = set(self._same(other).positions)
        found = tuple(p for p in self.positions if p not in theirs)
        return Selection(self.spec, found, table=self.table)

    def _same(self, other: Selection) -> Selection:
        if other.table is not self.table or other.spec is not self.spec:
            raise ValueError("a set operation needs two selections of the same table")
        return other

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
        """Draw a line to another axes; see `mpltablelayers.add_connection`."""
        from . import links

        return links.add_connection(self, *args, **kwargs)


class Indexer:
    """Make a selector usable with square brackets, as ``spec_loc[key]``.

    Parameters
    ----------
    spec : TableSpec
        Spec to select from.
    select : callable
        One of `loc`, `iloc`, `cells`, `header` or `labels`.
    """

    def __init__(self, spec: TableSpec, select: Callable[[TableSpec, Any], Selection]):
        self.spec = spec
        self.select = select

    def __getitem__(self, key: Any) -> Selection:
        return self.select(self.spec, key)


def loc(spec: TableSpec, key: Any, data: pd.DataFrame | None = None) -> Selection:
    """Select body cells by data labels, as ``DataFrame.loc``.

    Parameters
    ----------
    spec : TableSpec
        Spec to select from.
    key : object
        Any key ``DataFrame.loc`` takes: a label, a tuple of a MultiIndex, a slice,
        a list, a boolean mask or a function of the data, for the rows or as
        ``(rows, columns)``; also a ``pd.col`` expression (pandas 3), which in the
        row position names a data column or a row-index level and in the column
        position a column level. An int is a label, as in pandas. A key that is
        in the index more than once selects all its rows.
    data : pandas.DataFrame, optional
        Data drawn in the body, for a function or ``pd.col`` key.

    Raises
    ------
    TypeError
        If a key is a function or a row ``pd.col`` expression and `data` is None.
    ValueError
        If a ``pd.col`` expression gives a DataFrame (a top level of MultiIndex
        columns), names a data column and a row-index level at once, names no
        column level in the column position, or if pandas cannot evaluate it.
    """
    given = key
    key = _resolve_loc(key, data, spec.columns)
    frame = _position_frame(
        len(spec.index), len(spec.columns), spec.index, spec.columns
    )
    try:
        with _quiet_lexsort():
            found = frame.loc[key]
    except pd.errors.UnsortedIndexError as err:
        msg = (
            f"{key!r}: pandas slices a MultiIndex by labels only if it is sorted, "
            "and the rows keep their drawn order; give a list of keys, a mask or "
            f"positions (.iloc) ({err})"
        )
        raise KeyError(msg) from err
    except KeyError as err:
        msg = f"{key!r}: {_NO_KEY}"
        raise KeyError(msg) from err
    except IndexError as err:
        if not _has_mask(key):
            raise
        msg = _MASK.format(n_rows=len(spec.index), n_cols=len(spec.columns))
        raise IndexError(msg) from err
    row_key, col_key = _split_key(given, spec.index)
    selection = _body_selection(spec, found, row_key, col_key)
    return selection


def iloc(spec: TableSpec, key: Any, data: pd.DataFrame | None = None) -> Selection:
    """Select body cells by data positions, as ``DataFrame.iloc``.

    Parameters
    ----------
    spec : TableSpec
        Spec to select from.
    key : object
        Any key ``DataFrame.iloc`` takes: ints, slices, lists, boolean masks or a
        function of the data that returns one, for the rows or as ``(rows,
        columns)``. Positions count data rows and columns only; inserted rows and
        columns do not shift them.
    data : pandas.DataFrame, optional
        Data drawn in the body, for a function key.

    Raises
    ------
    TypeError
        If a key is a function and `data` is None, or a ``pd.col`` expression,
        which ``.iloc`` does not take, as in pandas.
    """
    key = _resolve_iloc(key, data)
    frame = _position_frame(len(spec.index), len(spec.columns))
    row_key, col_key = _split_key(key, None)
    try:
        found = frame.iloc[key]
    except IndexError as err:
        if not _has_mask(key):
            raise
        msg = _MASK.format(n_rows=len(spec.index), n_cols=len(spec.columns))
        raise IndexError(msg) from err
    selection = _body_selection(spec, found, row_key, col_key)
    return selection


def cells(spec: TableSpec, key: Any) -> Selection:
    """Select cells by drawn positions.

    Parameters
    ----------
    spec : TableSpec
        Spec to select from.
    key : object
        Any key ``DataFrame.iloc`` takes, for the drawn rows or as ``(rows,
        columns)``. Positions count every drawn row and column: header rows, label
        columns and inserted rows and columns included.
    """
    n_rows, n_cols = spec.shape
    frame = _position_frame(n_rows, n_cols)
    row_key, col_key = _split_key(key, None)
    positions = [divmod(v, n_cols) for v in _values(frame.iloc[key])]
    return Selection(spec, _unique(positions), row_key, col_key)


def header(spec: TableSpec, key: Any, data: pd.DataFrame | None = None) -> Selection:
    """Select header cells by level and data column labels.

    Parameters
    ----------
    spec : TableSpec
        Spec to select from.
    key : object
        A level key, or ``(levels, columns)``. Levels are ints, slices or lists of
        ints (0 is the top level), or names of the column levels, if the header
        has one row per column level. Columns are any key ``Series.loc`` takes on
        the data columns, a function of the data that returns one, as in the
        column position of ``DataFrame.loc``, or a ``pd.col`` expression (pandas
        3) on the column level names; a partial key of a MultiIndex selects all
        its columns. The cells above label and empty columns are not selected;
        use `cells`.
    data : pandas.DataFrame, optional
        Data drawn in the body, for a function key.

    Raises
    ------
    TypeError
        If the column key is a function and `data` is None.
    KeyError
        If a level name is not a name of the column levels.
    ValueError
        If a level is given by name and the header does not have one row per
        column level, or if a ``pd.col`` expression names no column level.
    """
    level_key, col_key = key if isinstance(key, tuple) else (key, slice(None))
    level_key = _header_levels(spec, level_key)
    levels = _values(pd.Series(np.arange(spec.n_header)).iloc[level_key])
    resolved = _evaluate(col_key, data, axis=1, columns=spec.columns)
    col_pos = _label_positions(spec.columns, resolved, "column")
    positions = [
        (spec.header_row(level), spec.drawn_col(c)) for level in levels for c in col_pos
    ]
    return Selection(spec, _unique(positions), level_key, col_key)


def labels(spec: TableSpec, key: Any, data: pd.DataFrame | None = None) -> Selection:
    """Select the row-label cells of rows given by data labels.

    Parameters
    ----------
    spec : TableSpec
        Spec to select from.
    key : object
        Rows, or ``(rows, level)``. Rows are any key ``Series.loc`` takes on the
        row index, a function of the data that returns one, or a ``pd.col``
        expression (pandas 3), as in the row position of ``DataFrame.loc``; each
        row gives all its label columns. A level is an int or the name of a
        row-index level: with one label column per level, the label column of
        that level; with one label column, the label cells of the rows whose own
        label is of that level (the last level that is not empty). A 2-tuple that
        is a row key of the index is a row key.
    data : pandas.DataFrame, optional
        Data drawn in the body, for a function or ``pd.col`` key.

    Raises
    ------
    ValueError
        If the table has no label column.
    TypeError
        If the key is a function or ``pd.col`` expression and `data` is None.
    KeyError
        If a level name is not a name of the row-index levels.
    IndexError
        If a level is out of range.
    """
    if spec.n_label_cols == 0:
        raise ValueError("the table has no label column")
    row_key, level = _split_level(key, spec.index)
    row_pos = _label_positions(spec.index, _evaluate(row_key, data, axis=0), "row")
    if level is None:
        cells = [(r, k) for r in row_pos for k in range(spec.n_label_cols)]
    else:
        cells = _level_cells(spec, row_pos, level)
    positions = [(spec.drawn_row(r), spec.label_col(k)) for r, k in cells]
    return Selection(spec, _unique(positions), row_key, level)


def rows(spec: TableSpec, key: Any, data: pd.DataFrame | None = None) -> Selection:
    """Select whole drawn rows by data labels: label, data and empty columns.

    Parameters
    ----------
    spec : TableSpec
        Spec to select from.
    key : object
        Any key the row position of ``DataFrame.loc`` takes: a label, a tuple or a
        partial key of a MultiIndex, a slice, a list, a boolean mask with one
        value per data row, a function of the data or a ``pd.col`` expression
        (pandas 3). A key that is in the index more than once selects all its
        rows. Title and empty rows are not data rows; select them with `cells`.
    data : pandas.DataFrame, optional
        Data drawn in the body, for a function or ``pd.col`` key.

    Raises
    ------
    TypeError
        If the key is a function or ``pd.col`` expression and `data` is None.
    ValueError
        If a ``pd.col`` expression gives a DataFrame (a top level of MultiIndex
        columns), or if pandas cannot evaluate it.
    """
    series = pd.Series(np.arange(len(spec.index)), index=spec.index)
    resolved = _evaluate(key, data, axis=0)
    try:
        with _quiet_lexsort():
            found = series.loc[resolved]
    except pd.errors.UnsortedIndexError as err:
        msg = (
            f"{key!r}: pandas slices a MultiIndex by labels only if it is sorted, "
            "and the rows keep their drawn order; give a list of keys or a mask "
            f"({err})"
        )
        raise KeyError(msg) from err
    except KeyError as err:
        msg = f"row {key!r}: {_NO_KEY}"
        raise KeyError(msg) from err
    except IndexError as err:
        if not _has_mask(resolved):
            raise
        msg = _MASK.format(n_rows=len(spec.index), n_cols=len(spec.columns))
        raise IndexError(msg) from err
    n_cols = spec.shape[1]
    positions = [
        (spec.drawn_row(r), col) for r in _values(found) for col in range(n_cols)
    ]
    return Selection(spec, _unique(positions), key, None)


def titles(spec: TableSpec, key: Any = slice(None)) -> Selection:
    """Select every cell of title rows, given by their labels.

    Parameters
    ----------
    spec : TableSpec
        Spec to select from.
    key : object
        Any key ``Series.loc`` takes on the title labels (the texts of the title
        rows, from the top): a label, a list, a boolean mask with one value per
        title row, or a function of the labels (a pandas.Index) that returns one.
        A label that titles several rows selects all of them.

    Raises
    ------
    KeyError
        If a label is not a title of the table.
    TypeError
        If the key is a ``pd.col`` expression.
    """
    drawn = spec.title_rows()
    given = [] if spec.rows is None else list(spec.rows.title_rows)
    # sorted() is stable, as in TableSpec.drawn_rows
    labels = pd.Index([t for _, t in sorted(given, key=lambda pt: pt[0])], dtype=object)
    if _is_expression(key):
        raise TypeError(f"{key!r}: title rows take no pd.col expression")
    if callable(key):
        key = key(labels)
    series = pd.Series(drawn, index=labels, dtype=int)
    try:
        found = series.loc[key]
    except KeyError as err:
        msg = f"title {key!r}: no title row of the table; titles are {list(labels)}"
        raise KeyError(msg) from err
    n_cols = spec.shape[1]
    positions = [(row, col) for row in _values(found) for col in range(n_cols)]
    return Selection(spec, _unique(positions), key)


@dataclass(frozen=True, eq=False)
class _Titles(Selection):
    """All title rows, which also select title rows by label: ``t.titles["A"]``."""

    def __getitem__(self, key: Any) -> Selection:
        selection = replace(titles(self.spec, key), table=self.table)
        return selection


def body(spec: TableSpec) -> Selection:
    """Select every body cell."""
    return iloc(spec, (slice(None), slice(None)))


def _header_levels(spec: TableSpec, key: Any) -> Any:
    """Turn level names of a header key into header rows."""
    parts = key if isinstance(key, list) else [key]
    if not any(_is_name(part) for part in parts):
        return key
    names = list(spec.columns.names)
    if spec.n_header != len(names):
        msg = (
            f"header level {key!r}: the header has {spec.n_header} rows for "
            f"{len(names)} column levels; give the header rows as ints"
        )
        raise ValueError(msg)
    rows = [
        _level_number(names, part, "column") if _is_name(part) else part
        for part in parts
    ]
    return rows if isinstance(key, list) else rows[0]


def _is_name(key: Any) -> bool:
    # ints, slices and masks keep their meaning as positions
    return isinstance(key, str)


def _level_number(names: list[Any], name: Any, what: str) -> int:
    if name not in names:
        msg = f"{what} level {name!r}: no level of that name; the levels are {names}"
        raise KeyError(msg)
    return names.index(name)


def _split_level(key: Any, index: pd.Index) -> tuple[Any, Any]:
    """Split a key of `labels` into rows and a level, or None for all levels."""
    if not isinstance(key, tuple) or len(key) != 2:
        return key, None
    rows_key, level = key
    if isinstance(level, bool) or not isinstance(level, int | np.integer | str):
        return key, None
    plain = not any(_is_expression(part) or callable(part) for part in key)
    if plain and isinstance(index, pd.MultiIndex) and _is_full_key(key, index):
        return key, None
    return rows_key, level


def _level_cells(spec: TableSpec, row_pos: list[int], level: Any) -> list[Cell]:
    """Return (data row, label column) of the label cells of one level."""
    index = spec.index
    names = list(index.names)
    if isinstance(level, str):
        level = _level_number(names, level, "row-index")
    number = _data_pos(int(level), index.nlevels, "row-index level")
    if spec.n_label_cols == index.nlevels:
        return [(r, number) for r in row_pos]
    if spec.n_label_cols != 1:
        msg = (
            f"level {level!r}: the table has {spec.n_label_cols} label columns for "
            f"{index.nlevels} row-index levels"
        )
        raise ValueError(msg)
    from .rows import _own_level

    found = [(r, 0) for r in row_pos if _own_level(index[r]) == number]
    return found


def _is_expression(key: Any) -> bool:
    # before any callable or attribute test: an Expression is callable and has
    # every attribute (devdocs/memory.md, "pd.col")
    return _EXPRESSION is not None and isinstance(key, _EXPRESSION)


def _evaluate(
    key: Any,
    data: pd.DataFrame | None,
    axis: int | None,
    columns: pd.Index | None = None,
) -> Any:
    """Evaluate a function or ``pd.col`` key on the data, as pandas' ``.loc``.

    `axis` is 0 for the row position, 1 for the column position and None for a
    whole key. A ``pd.col`` expression in the row position names a data column
    or a row-index level; in the column position it names a level of `columns`.
    Any other key is returned as it is.
    """
    expression = _is_expression(key)
    if not expression and not callable(key):
        return key
    if expression and axis == 1:
        if columns is None:
            raise TypeError(_NO_DATA)
        levels = columns.to_frame(index=False)
        value = _eval_on(key, _Names(None, levels, column_side=True))
        return np.asarray(value)
    if data is None:
        raise TypeError(_NO_DATA)
    if not expression:
        return key(data)
    value = _eval_on(key, _Names.of_rows(data))
    if isinstance(value, pd.DataFrame):
        raise ValueError(_EXPR_FRAME.format(key=key))
    return value


def _eval_on(expression: Any, names: _Names) -> Any:
    # private pandas API, as pandas' own .loc uses it; tests/test_pandas_col.py
    value = expression._eval_expression(names)
    return value


class _Names:
    """Stand-in for the frame a ``pd.col`` expression is evaluated on.

    pandas' ``col(name)`` reads only ``df.columns`` (for ``in``) and ``df[name]``.
    Here a name is a data column or a level, as ``DataFrame.query`` resolves
    names; a name that is both raises.

    Parameters
    ----------
    data : pandas.DataFrame or None
        Data columns.
    levels : pandas.DataFrame
        One column per level, named by the level name (unnamed levels are 0, 1,
        ...), with the index of `data`.
    column_side : bool
        If True, the names are column levels, for the error message.
    """

    def __init__(
        self, data: pd.DataFrame | None, levels: pd.DataFrame, *, column_side: bool
    ) -> None:
        self._data = data
        self._levels = levels
        self._column_side = column_side

    @classmethod
    def of_rows(cls, data: pd.DataFrame) -> _Names:
        levels = data.index.to_frame(index=False)
        levels.index = data.index
        names = cls(data, levels, column_side=False)
        return names

    @property
    def columns(self) -> _Names:
        # pandas tests `name in df.columns`; __getitem__ raises our own message
        return self

    def __contains__(self, name: Any) -> bool:
        return True

    def __getitem__(self, name: Any) -> Any:
        level_names = list(self._levels.columns)
        in_levels = _holds(self._levels.columns, name)
        if self._column_side:
            if not in_levels:
                raise ValueError(_NOT_A_LEVEL.format(name=name, levels=level_names))
            return self._levels[name]
        assert self._data is not None  # set on the row side
        in_data = _holds(self._data.columns, name)
        if in_data and in_levels:
            raise ValueError(_BOTH.format(name=name))
        if in_levels:
            return self._levels[name]
        if not in_data:
            raise ValueError(_NOT_FOUND.format(name=name, levels=level_names))
        return self._data[name]


def _holds(index: pd.Index, name: Any) -> bool:
    try:
        return name in index
    except (TypeError, pd.errors.InvalidIndexError):
        return False


def _resolve_loc(key: Any, data: pd.DataFrame | None, columns: pd.Index) -> Any:
    """Evaluate the functions and ``pd.col`` expressions of a ``.loc`` key."""
    key = _evaluate(key, data, axis=None)
    if not isinstance(key, tuple) or len(key) != 2:
        return key
    if not any(_is_expression(part) or callable(part) for part in key):
        return key
    resolved = (
        _evaluate(key[0], data, axis=0),
        _evaluate(key[1], data, axis=1, columns=columns),
    )
    return resolved


def _where(selection: Selection, data: pd.DataFrame, cond: Any) -> tuple[Cell, ...]:
    """Return the positions of `Selection.where`."""
    spec = selection.spec
    row_of: dict[Cell, int] = {}
    body: dict[Cell, tuple[int, int]] = {}
    for position in selection.positions:
        row_track, col_track = spec.region(*position)
        if row_track.region is Region.BODY:
            row_of[position] = row_track.pos
            if col_track.region is Region.BODY:
                body[position] = (row_track.pos, col_track.pos)
    if not body:
        raise ValueError("where needs data: the selection holds no body cell")
    data_rows = sorted({r for r, _ in body.values()})
    data_cols = sorted({c for _, c in body.values()})
    row_at = {r: i for i, r in enumerate(data_rows)}
    col_at = {c: j for j, c in enumerate(data_cols)}
    selected = np.zeros((len(data_rows), len(data_cols)), dtype=bool)
    for r, c in body.values():
        selected[row_at[r], col_at[c]] = True
    frame = data.iloc[data_rows, data_cols]
    if not selected.all():
        frame = frame.where(selected)
    rows_mask, cells_mask = _condition(cond, frame, data, data_rows, data_cols)
    if rows_mask is not None:
        found = tuple(
            p
            for p in selection.positions
            if row_of.get(p) in row_at and rows_mask[row_at[row_of[p]]]
        )
        return found
    assert cells_mask is not None  # _condition gives one of the two
    found = tuple(p for p, (r, c) in body.items() if cells_mask[row_at[r], col_at[c]])
    return found


def _condition(
    cond: Any,
    frame: pd.DataFrame,
    data: pd.DataFrame,
    data_rows: list[int],
    data_cols: list[int],
) -> tuple[np.ndarray | None, np.ndarray | None]:
    """Evaluate a condition of `Selection.where`: a row mask or a cell mask."""
    if _is_expression(cond):
        value = _eval_on(cond, _Names.of_rows(frame))
        if isinstance(value, pd.DataFrame):
            raise ValueError(_EXPR_FRAME.format(key=cond))
    elif callable(cond):
        value = cond(frame)
    else:
        value = cond
    if isinstance(value, pd.Series):
        rows = _aligned(value, frame.index, data.index, data_rows, "index")
        return _boolean(rows), None
    if isinstance(value, pd.DataFrame):
        value = _aligned_frame(value, frame, data, data_rows, data_cols)
        return None, _boolean(value)
    array = np.asarray(value)
    if array.shape != frame.shape:
        msg = (
            f"an array condition has the shape of the data seen, {frame.shape}, "
            f"not {array.shape}; for a row condition give a Series or pd.col"
        )
        raise ValueError(msg)
    return None, _boolean(array)


def _aligned(
    cond: pd.Series | pd.DataFrame,
    seen: pd.Index,
    full: pd.Index,
    positions: list[int],
    what: str,
) -> Any:
    """Align `cond` along one axis to the labels `seen`, as pandas' ``where``."""
    axis = 0 if what == "index" else 1
    labels = cond.index if axis == 0 else cond.columns
    if labels.equals(seen):
        return cond
    if labels.equals(full):
        # built on t.data: take the rows or columns by position, duplicates too
        return cond.iloc[positions] if axis == 0 else cond.iloc[:, positions]
    if not seen.isin(labels).any():
        msg = f"the condition shares no label with the {what} of the data seen"
        raise ValueError(msg)
    if not (labels.is_unique and seen.is_unique):
        msg = (
            f"the condition's {what} and the data's have repeated labels and "
            "differ; build the condition on t.data or give a function"
        )
        raise ValueError(msg)
    aligned = cond.reindex(seen, axis=axis, fill_value=False)
    return aligned


def _aligned_frame(
    cond: pd.DataFrame,
    frame: pd.DataFrame,
    data: pd.DataFrame,
    data_rows: list[int],
    data_cols: list[int],
) -> pd.DataFrame:
    rows = _aligned(cond, frame.index, data.index, data_rows, "index")
    both = _aligned(rows, frame.columns, data.columns, data_cols, "columns")
    return both


def _boolean(cond: Any) -> np.ndarray:
    """Return a boolean array; NA of a nullable boolean dtype is False."""
    if isinstance(cond, pd.Series):
        dtypes = [cond.dtype]
    elif isinstance(cond, pd.DataFrame):
        dtypes = list(cond.dtypes)
    else:
        dtypes = [np.asarray(cond).dtype]
    if not all(pd.api.types.is_bool_dtype(d) for d in dtypes):
        raise ValueError(_NOT_BOOLEAN.format(dtype=", ".join(f"{d}" for d in dtypes)))
    if isinstance(cond, pd.Series | pd.DataFrame):
        cond = cond.fillna(False)
    return np.asarray(cond, dtype=bool)


def _resolve_iloc(key: Any, data: pd.DataFrame | None) -> Any:
    """Call the functions of an ``.iloc`` key with the data, as pandas."""
    parts = key if isinstance(key, tuple) else (key,)
    if any(_is_expression(part) for part in (key, *parts)):
        msg = f"{key!r}: .iloc takes no pd.col expression, as in pandas; use .loc"
        raise TypeError(msg)
    if callable(key):
        if data is None:
            raise TypeError(_NO_DATA)
        key = key(data)
    if isinstance(key, tuple) and any(callable(part) for part in key):
        if data is None:
            raise TypeError(_NO_DATA)
        key = tuple(part(data) if callable(part) else part for part in key)
    return key


def _position_frame(
    n_rows: int, n_cols: int, index: Any = None, columns: Any = None
) -> pd.DataFrame:
    # each value is its own flat position, so pandas' result tells which cells it took
    values = np.arange(n_rows * n_cols).reshape(n_rows, n_cols)
    return pd.DataFrame(values, index=index, columns=columns)


def _values(found: Any) -> list[int]:
    if isinstance(found, pd.Series | pd.DataFrame):
        return [int(v) for v in np.asarray(found).ravel()]
    return [int(found)]


def _body_selection(
    spec: TableSpec, found: Any, row_key: Any, col_key: Any
) -> Selection:
    n_cols = len(spec.columns)
    positions = [
        (spec.drawn_row(r), spec.drawn_col(c))
        for r, c in (divmod(v, n_cols) for v in _values(found))
    ]
    return Selection(spec, _unique(positions), row_key, col_key)


def _label_positions(index: pd.Index, key: Any, what: str) -> list[int]:
    series = pd.Series(np.arange(len(index)), index=index)
    try:
        with _quiet_lexsort():
            found = series.loc[key]
    except KeyError as err:
        msg = f"{what} {key!r}: {_NO_KEY}"
        raise KeyError(msg) from err
    return _values(found)


def _split_key(key: Any, index: pd.Index | None) -> tuple[Any, Any]:
    # a 2-tuple is (rows, columns), unless it is a full row key of a MultiIndex
    if isinstance(key, tuple) and len(key) == 2:
        if isinstance(index, pd.MultiIndex) and _is_full_key(key, index):
            return key, slice(None)
        return key
    return key, slice(None)


def _is_full_key(key: tuple, index: pd.MultiIndex) -> bool:
    try:
        with _quiet_lexsort():
            return key in index
    except (TypeError, pd.errors.InvalidIndexError):
        # a key with a slice or list is no row key; pandas 3 raises on `in`
        return False


@contextlib.contextmanager
def _quiet_lexsort() -> Iterator[None]:
    # rows stay in drawn order, so a MultiIndex is often not sorted; pandas then
    # warns on every lookup, which says nothing about the selection
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", pd.errors.PerformanceWarning)
        yield


def _has_mask(key: Any) -> bool:
    parts = key if isinstance(key, tuple) else (key,)
    return any(
        not isinstance(part, str | slice)
        and np.ndim(part) == 1
        and pd.api.types.is_bool_dtype(np.asarray(part))
        for part in parts
    )


def _unique(positions: list[Cell]) -> tuple[Cell, ...]:
    return tuple(dict.fromkeys(positions))
