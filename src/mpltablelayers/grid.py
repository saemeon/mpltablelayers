"""Select drawn cells by data labels, data positions or drawn positions.

`loc` follows pandas' ``DataFrame.loc``, `iloc` follows ``DataFrame.iloc``, and
`cells` takes drawn positions, header and inserted rows and columns included.
"""

from __future__ import annotations

import contextlib
import warnings
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from functools import cached_property
from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd

from ._spec import Region, TableSpec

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
        artist placed with it rides on the cells.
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


def loc(spec: TableSpec, key: Any) -> Selection:
    """Select body cells by data labels, as ``DataFrame.loc``.

    Parameters
    ----------
    spec : TableSpec
        Spec to select from.
    key : object
        Any key ``DataFrame.loc`` takes: a label, a tuple of a MultiIndex, a slice,
        a list or a boolean mask, for the rows or as ``(rows, columns)``. An int is
        a label, as in pandas. A key that is in the index more than once selects
        all its rows.
    """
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
    row_key, col_key = _split_key(key, spec.index)
    selection = _body_selection(spec, found, row_key, col_key)
    return selection


def iloc(spec: TableSpec, key: Any) -> Selection:
    """Select body cells by data positions, as ``DataFrame.iloc``.

    Parameters
    ----------
    spec : TableSpec
        Spec to select from.
    key : object
        Any key ``DataFrame.iloc`` takes: ints, slices, lists or boolean masks, for
        the rows or as ``(rows, columns)``. Positions count data rows and columns
        only; inserted rows and columns do not shift them.
    """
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


def header(spec: TableSpec, key: Any) -> Selection:
    """Select header cells by level and data column labels.

    Parameters
    ----------
    spec : TableSpec
        Spec to select from.
    key : object
        A level key, or ``(levels, columns)``. Levels are ints, slices or lists of
        ints (0 is the top level). Columns are any key ``Series.loc`` takes on the
        data columns; a partial key of a MultiIndex selects all its columns. The
        cells above label and empty columns are not selected; use `cells`.
    """
    level_key, col_key = key if isinstance(key, tuple) else (key, slice(None))
    levels = _values(pd.Series(np.arange(spec.n_header)).iloc[level_key])
    col_pos = _label_positions(spec.columns, col_key, "column")
    positions = [
        (spec.header_row(level), spec.drawn_col(c)) for level in levels for c in col_pos
    ]
    return Selection(spec, _unique(positions), level_key, col_key)


def labels(spec: TableSpec, key: Any) -> Selection:
    """Select the row-label cells of rows given by data labels.

    Parameters
    ----------
    spec : TableSpec
        Spec to select from.
    key : object
        Any key ``Series.loc`` takes on the row index. Each row gives all its label
        columns.

    Raises
    ------
    ValueError
        If the table has no label column.
    """
    if spec.n_label_cols == 0:
        raise ValueError("the table has no label column")
    row_pos = _label_positions(spec.index, key, "row")
    positions = [
        (spec.drawn_row(r), spec.label_col(k))
        for r in row_pos
        for k in range(spec.n_label_cols)
    ]
    return Selection(spec, _unique(positions), key, None)


def rows(spec: TableSpec, key: Any) -> Selection:
    """Select whole drawn rows by data labels: label, data and empty columns.

    Parameters
    ----------
    spec : TableSpec
        Spec to select from.
    key : object
        Any key ``Series.loc`` takes on the row index: a label, a tuple or a
        partial key of a MultiIndex, a slice, a list or a boolean mask with one
        value per data row. A key that is in the index more than once selects all
        its rows. Title and empty rows are not data rows; select them with `cells`.
    """
    series = pd.Series(np.arange(len(spec.index)), index=spec.index)
    try:
        with _quiet_lexsort():
            found = series.loc[key]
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
        if not _has_mask(key):
            raise
        msg = _MASK.format(n_rows=len(spec.index), n_cols=len(spec.columns))
        raise IndexError(msg) from err
    n_cols = spec.shape[1]
    positions = [
        (spec.drawn_row(r), col) for r in _values(found) for col in range(n_cols)
    ]
    return Selection(spec, _unique(positions), key, None)


def titles(spec: TableSpec) -> Selection:
    """Select every cell of the title rows."""
    n_cols = spec.shape[1]
    positions = [(row, col) for row in spec.title_rows() for col in range(n_cols)]
    return Selection(spec, tuple(positions))


def body(spec: TableSpec) -> Selection:
    """Select every body cell."""
    return iloc(spec, (slice(None), slice(None)))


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
