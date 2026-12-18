"""Resolve pandas keys to drawn cells: the selectors and their indexer."""

from __future__ import annotations

import contextlib
import warnings
from collections.abc import Callable, Iterator
from typing import Any

import numpy as np
import pandas as pd

from .cells import Cell, Cells, _unique
from .pdcol import _NO_DATA, _evaluate, _is_expression
from .spec import TableSpec, _data_pos

__all__ = [
    "Indexer",
    "body",
    "cells",
    "header",
    "iloc",
    "labels",
    "loc",
    "rows",
    "titles",
]

_NO_KEY = "no key of the DataFrame; give a full key, e.g. a tuple of a MultiIndex"
_MASK = (
    "a boolean mask has one value per data row ({n_rows}) or data column "
    "({n_cols}); inserted rows and columns (empty rows from the data included) "
    "are not data rows"
)


class Indexer:
    """Make a selector usable with square brackets, as ``spec_loc[key]``.

    Gives any host object the ``x.loc[...]`` syntax of pandas.

    Parameters
    ----------
    spec : TableSpec
        Spec to select from.
    select : callable
        One of `loc`, `iloc`, `cells`, `rows`, `header`, `labels` or `titles`.
    data : pandas.DataFrame, optional
        Data drawn in the body, for a function or ``pd.col`` key.
    wrap : callable, optional
        Function that turns the selected `Cells` into the host's type, e.g. a
        selection bound to a drawn table. If None, the `Cells` are returned.
    """

    def __init__(
        self,
        spec: TableSpec,
        select: Callable[..., Cells],
        data: pd.DataFrame | None = None,
        wrap: Callable[[Cells], Any] | None = None,
    ) -> None:
        self.spec = spec
        self.select = select
        self.data = data
        self.wrap = wrap

    def __getitem__(self, key: Any) -> Any:
        cells = self.select(self.spec, key, data=self.data)
        if self.wrap is None:
            return cells
        return self.wrap(cells)


def loc(spec: TableSpec, key: Any, data: pd.DataFrame | None = None) -> Cells:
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
        in the index more than once selects all its rows. A row label, or a list
        of them, also reaches the empty rows with that key in the index, e.g.
        ``"_chart"``: their cells in the data columns.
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
    with_empty = _loc_with_empty_rows(spec, key, data)
    if with_empty is not None:
        return with_empty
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


def iloc(spec: TableSpec, key: Any, data: pd.DataFrame | None = None) -> Cells:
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


def cells(spec: TableSpec, key: Any, data: pd.DataFrame | None = None) -> Cells:
    """Select cells by drawn positions.

    Parameters
    ----------
    spec : TableSpec
        Spec to select from.
    key : object
        Any key ``DataFrame.iloc`` takes, for the drawn rows or as ``(rows,
        columns)``. Positions count every drawn row and column: header rows, label
        columns and inserted rows and columns included.
    data : pandas.DataFrame, optional
        Not used; for the signature that `Indexer` calls.
    """
    n_rows, n_cols = spec.shape
    frame = _position_frame(n_rows, n_cols)
    row_key, col_key = _split_key(key, None)
    positions = [divmod(v, n_cols) for v in _values(frame.iloc[key])]
    return Cells(spec, _unique(positions), row_key, col_key)


def header(spec: TableSpec, key: Any, data: pd.DataFrame | None = None) -> Cells:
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
    return Cells(spec, _unique(positions), level_key, col_key)


def labels(spec: TableSpec, key: Any, data: pd.DataFrame | None = None) -> Cells:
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
        is a row key of the index is a row key. A row label, or a list of them,
        also reaches the empty rows with that key in the index; with a level, an
        empty row gives a cell only if the table has one label column per level.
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
    row_key, level = _split_level(key, spec.index, spec._empty_keys.index)
    with_empty = _with_empty_rows(spec, row_key)
    if with_empty is not None:
        positions = _empty_label_cells(spec, with_empty, level)
        return Cells(spec, _unique(positions), row_key, level)
    row_pos = _label_positions(spec.index, _evaluate(row_key, data, axis=0), "row")
    if level is None:
        cells = [(r, k) for r in row_pos for k in range(spec.n_label_cols)]
    else:
        cells = _level_cells(spec, row_pos, level)
    positions = [(spec.drawn_row(r), spec.label_col(k)) for r, k in cells]
    return Cells(spec, _unique(positions), row_key, level)


def rows(spec: TableSpec, key: Any, data: pd.DataFrame | None = None) -> Cells:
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
        rows. A label, or a list of them, also reaches the empty rows with that
        key in the index, e.g. ``"_chart"`` or ``("_", None)``, in drawn order
        with the data rows of that key. Title rows are not data rows; select them
        with `titles`.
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
    n_cols = spec.shape[1]
    with_empty = _with_empty_rows(spec, key)
    if with_empty is not None:
        positions = [(row, col) for row, _ in with_empty for col in range(n_cols)]
        return Cells(spec, _unique(positions), key, None)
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
    positions = [
        (spec.drawn_row(r), col) for r in _values(found) for col in range(n_cols)
    ]
    return Cells(spec, _unique(positions), key, None)


def titles(
    spec: TableSpec, key: Any = slice(None), data: pd.DataFrame | None = None
) -> Cells:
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
    data : pandas.DataFrame, optional
        Not used; for the signature that `Indexer` calls.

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
    return Cells(spec, _unique(positions), key)


def body(spec: TableSpec) -> Cells:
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


def _split_level(
    key: Any, index: pd.Index, empty_index: pd.Index | None = None
) -> tuple[Any, Any]:
    """Split a key of `labels` into rows and a level, or None for all levels."""
    if not isinstance(key, tuple) or len(key) != 2:
        return key, None
    rows_key, level = key
    if isinstance(level, bool) or not isinstance(level, int | np.integer | str):
        return key, None
    plain = not any(_is_expression(part) or callable(part) for part in key)
    if plain and isinstance(index, pd.MultiIndex) and _is_full_key(key, index):
        return key, None
    if plain and _is_full_key(key, empty_index):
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


def _with_empty_rows(spec: TableSpec, key: Any) -> list[tuple[int, int | None]] | None:
    """Return the rows of a label key that reaches an empty row, else None.

    Each row is (drawn row, data position), with None as the data position of an
    empty row. A label, or each label of a list, selects its data rows and its
    empty rows in drawn order, as pandas selects a repeated key. None if the key
    is no label or list of labels, a label is in neither index, or no label
    reaches an empty row: the data-row lookup then decides, with its errors.
    """
    empty = spec._empty_keys
    if empty.empty or not _is_label_key(key):
        return None
    data_rows = pd.Series(np.arange(len(spec.index)), index=spec.index)
    found: list[tuple[int, int | None]] = []
    reaches_empty = False
    for label in key if isinstance(key, list) else [key]:
        in_data = [(spec.drawn_row(r), r) for r in _lookup(data_rows, label)]
        in_empty = [(row, None) for row in _lookup(empty, label)]
        if not in_data and not in_empty:
            return None
        reaches_empty = reaches_empty or bool(in_empty)
        found += sorted(in_data + in_empty, key=lambda rp: rp[0])
    if not reaches_empty:
        return None
    return list(dict.fromkeys(found))


def _is_label_key(key: Any) -> bool:
    """Return whether a key is a label (scalar or tuple) or a list of labels."""
    if isinstance(key, list):
        return bool(key) and all(_is_label(part) for part in key)
    return _is_label(key)


def _is_label(key: Any) -> bool:
    # bools are masks; slices, lists, functions and pd.col are no labels
    if isinstance(key, tuple):
        return all(_is_label(part) for part in key)
    if isinstance(key, bool | np.bool_ | slice) or _is_expression(key):
        return False
    return not callable(key) and pd.api.types.is_hashable(key)


def _lookup(series: pd.Series, label: Any) -> list[int]:
    """Return the values of `series` at a label, or none if pandas finds none."""
    try:
        with _quiet_lexsort():
            found = series.loc[label]
    except (KeyError, TypeError, pd.errors.IndexingError):
        return []
    return _values(found)


def _loc_with_empty_rows(
    spec: TableSpec, key: Any, data: pd.DataFrame | None
) -> Cells | None:
    """Select the data-column cells of a ``loc`` key whose rows reach an empty row."""
    if isinstance(key, tuple) and len(key) == 2 and not _is_row_key(key, spec):
        row_key, col_key = key
    else:
        row_key, col_key = key, slice(None)
    found = _with_empty_rows(spec, row_key)
    if found is None:
        return None
    resolved = _evaluate(col_key, data, axis=1, columns=spec.columns)
    col_pos = _label_positions(spec.columns, resolved, "column")
    positions = [(row, spec.drawn_col(c)) for row, _ in found for c in col_pos]
    return Cells(spec, _unique(positions), row_key, col_key)


def _is_row_key(key: tuple, spec: TableSpec) -> bool:
    """Return whether a 2-tuple is a full row key of the data or the empty rows."""
    if any(_is_expression(part) or callable(part) for part in key):
        return False
    in_data = isinstance(spec.index, pd.MultiIndex) and _is_full_key(key, spec.index)
    return in_data or _is_full_key(key, spec._empty_keys.index)


def _empty_label_cells(
    spec: TableSpec, found: list[tuple[int, int | None]], level: Any
) -> list[Cell]:
    """Return the drawn label cells of data and empty rows, of all or one level."""
    if level is None:
        return [(row, k) for row, _ in found for k in range(spec.n_label_cols)]
    positions: list[Cell] = []
    for row, pos in found:
        if pos is not None:
            cells = _level_cells(spec, [pos], level)
            positions += [(row, spec.label_col(k)) for _, k in cells]
        elif spec.n_label_cols == spec.index.nlevels:
            number = level
            if isinstance(level, str):
                number = _level_number(list(spec.index.names), level, "row-index")
            positions.append((row, spec.label_col(int(number))))
    return positions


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


def _body_selection(spec: TableSpec, found: Any, row_key: Any, col_key: Any) -> Cells:
    n_cols = len(spec.columns)
    positions = [
        (spec.drawn_row(r), spec.drawn_col(c))
        for r, c in (divmod(v, n_cols) for v in _values(found))
    ]
    return Cells(spec, _unique(positions), row_key, col_key)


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


def _is_full_key(key: tuple, index: pd.Index | None) -> bool:
    if index is None or len(index) == 0:
        return False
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
