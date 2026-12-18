"""The table spec: what is drawn where, in plain Python.

A `TableSpec` maps every data position to its drawn cell, and every drawn cell to
its region and data position. It uses pandas and the standard library only.
"""

from __future__ import annotations

import enum
import numbers
from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import cached_property
from typing import Any, Protocol

import pandas as pd

__all__ = ["Region", "TableSpec", "Track"]


class Region(str, enum.Enum):
    """Named part of the drawn grid.

    Rows are `HEADER`, `TITLE`, `EMPTY` or `BODY`; columns are `LABEL`, `EMPTY` or
    `BODY`.
    """

    HEADER = "header"
    TITLE = "title"
    EMPTY = "empty"
    BODY = "body"
    LABEL = "label"


@dataclass(frozen=True)
class Track:
    """One drawn row or column.

    Attributes
    ----------
    region : Region
        Region the row or column belongs to.
    pos : int
        For `BODY`, the data position. For `HEADER` and `LABEL`, the level (0 is the
        topmost header row or the leftmost label column). For `TITLE` and `EMPTY`,
        the data position the row or column stands before; the number of data rows
        or columns means after the last one.
    """

    region: Region
    pos: int


# read-only members, so a layout's list attributes match
class _HeaderLike(Protocol):
    @property
    def texts(self) -> Sequence[Sequence[str]]: ...


class _RowsLike(Protocol):
    @property
    def title_rows(self) -> Sequence[tuple[int, str]]: ...

    @property
    def empty_rows(self) -> Sequence[int]: ...


@dataclass(frozen=True, eq=False)
class TableSpec:
    """Structure of a drawn table.

    Drawn rows, from the top: one header row per header level, then for each data
    row its empty rows, its title rows and the data row itself, then the empty rows
    after the last data row. Drawn columns, from the left: the label columns, then
    for each data column its empty columns and the data column itself, then the
    empty columns after the last data column.

    Parameters
    ----------
    index : pandas.Index
        Row keys of the data, in drawn order. Keys may repeat.
    columns : pandas.Index
        Column keys of the data, in drawn order.
    header : HeaderLayout, optional
        Header block. One header row per entry of ``header.texts``, each with one
        text per data column. If None, no header row is drawn.
    rows : RowLayout, optional
        Row-label block. Its ``title_rows`` and ``empty_rows`` give the inserted
        rows, in data row positions. If it has an ``empty_index``, those keys
        belong to the last entries of ``empty_rows``, in order: rows inserted
        before them, e.g. space below the header, have no key. If None, no rows
        are inserted.
    empty_cols : sequence of int
        Data column positions with an empty column to their left; ``len(columns)``
        adds one after the last column. A position given twice adds two columns.
    label_cols : int, optional
        Number of row-label columns. If None, one if `rows` is given, else none.
    """

    index: pd.Index
    columns: pd.Index
    header: _HeaderLike | None = None
    rows: _RowsLike | None = None
    empty_cols: tuple[int, ...] = ()
    label_cols: int | None = None
    _n_label_cols: int = field(init=False, repr=False)

    def __post_init__(self) -> None:
        # pd.Index() would turn a MultiIndex into an Index of tuples
        if not isinstance(self.index, pd.Index):
            object.__setattr__(self, "index", pd.Index(self.index))
        if not isinstance(self.columns, pd.Index):
            object.__setattr__(self, "columns", pd.Index(self.columns))
        object.__setattr__(self, "empty_cols", tuple(self.empty_cols))
        n_rows, n_cols = len(self.index), len(self.columns)
        label_cols = self.label_cols
        if label_cols is None:
            label_cols = 0 if self.rows is None else 1
        if label_cols < 0:
            raise ValueError(f"label_cols: a whole number from 0, got {label_cols}")
        object.__setattr__(self, "_n_label_cols", label_cols)
        if self.header is not None:
            for level, texts in enumerate(self.header.texts):
                if len(texts) != n_cols:
                    msg = (
                        f"header level {level}: {len(texts)} texts for {n_cols} "
                        "data columns"
                    )
                    raise ValueError(msg)
        if self.rows is not None:
            for pos, _text in self.rows.title_rows:
                _check_pos("title row", pos, n_rows - 1)
            for pos in self.rows.empty_rows:
                _check_pos("empty row", pos, n_rows)
        for pos in self.empty_cols:
            _check_pos("empty column", pos, n_cols)

    @classmethod
    def from_frame(
        cls,
        data: pd.DataFrame,
        *,
        header: _HeaderLike | None = None,
        rows: _RowsLike | None = None,
        empty_cols: Sequence[int] = (),
        label_cols: int | None = None,
    ) -> TableSpec:
        """Make a spec with the row and column keys of a DataFrame.

        Parameters
        ----------
        data : pandas.DataFrame
            Data drawn in the body.
        header, rows, empty_cols, label_cols
            As for `TableSpec`.
        """
        spec = cls(
            index=data.index,
            columns=data.columns,
            header=header,
            rows=rows,
            empty_cols=tuple(empty_cols),
            label_cols=label_cols,
        )
        return spec

    @property
    def n_header(self) -> int:
        """Number of header rows."""
        return 0 if self.header is None else len(self.header.texts)

    @property
    def n_label_cols(self) -> int:
        """Number of row-label columns."""
        return self._n_label_cols

    @cached_property
    def drawn_rows(self) -> tuple[Track, ...]:
        """Drawn rows, from the top."""
        n_rows = len(self.index)
        empty = [] if self.rows is None else list(self.rows.empty_rows)
        # sorted() is stable, so titles above the same row keep their order
        titles = [] if self.rows is None else sorted(p for p, _ in self.rows.title_rows)
        tracks = [Track(Region.HEADER, level) for level in range(self.n_header)]
        for pos in range(n_rows + 1):
            tracks += [Track(Region.EMPTY, pos)] * empty.count(pos)
            tracks += [Track(Region.TITLE, pos)] * titles.count(pos)
            if pos < n_rows:
                tracks.append(Track(Region.BODY, pos))
        return tuple(tracks)

    @cached_property
    def drawn_cols(self) -> tuple[Track, ...]:
        """Drawn columns, from the left."""
        n_cols = len(self.columns)
        tracks = [Track(Region.LABEL, level) for level in range(self.n_label_cols)]
        for pos in range(n_cols + 1):
            tracks += [Track(Region.EMPTY, pos)] * self.empty_cols.count(pos)
            if pos < n_cols:
                tracks.append(Track(Region.BODY, pos))
        return tuple(tracks)

    @property
    def shape(self) -> tuple[int, int]:
        """Number of drawn rows and columns."""
        return len(self.drawn_rows), len(self.drawn_cols)

    @cached_property
    def _body_rows(self) -> tuple[int, ...]:
        return _positions(self.drawn_rows, Region.BODY)

    @cached_property
    def _body_cols(self) -> tuple[int, ...]:
        return _positions(self.drawn_cols, Region.BODY)

    def drawn_row(self, pos: int) -> int:
        """Return the drawn row of a data row position."""
        return self._body_rows[_data_pos(pos, len(self.index), "data row")]

    def drawn_col(self, pos: int) -> int:
        """Return the drawn column of a data column position."""
        return self._body_cols[_data_pos(pos, len(self.columns), "data column")]

    def header_row(self, level: int) -> int:
        """Return the drawn row of a header level."""
        return _data_pos(level, self.n_header, "header level")

    def label_col(self, level: int) -> int:
        """Return the drawn column of a label column."""
        return _data_pos(level, self.n_label_cols, "label column")

    def title_rows(self) -> list[int]:
        """Return the drawn rows of the title rows, from the top."""
        return [i for i, t in enumerate(self.drawn_rows) if t.region is Region.TITLE]

    def empty_rows(self) -> list[int]:
        """Return the drawn rows of the empty rows, from the top."""
        return [i for i, t in enumerate(self.drawn_rows) if t.region is Region.EMPTY]

    @cached_property
    def _empty_keys(self) -> pd.Series:
        """The drawn rows of the empty rows with a key, indexed by their keys."""
        index = getattr(self.rows, "empty_index", None)
        if self.rows is None or index is None or len(index) == 0:
            return pd.Series([], dtype=int)
        given = list(self.rows.empty_rows)
        # sorted() is stable, as in drawn_rows: the k-th given row in drawn order
        # is the k-th drawn empty row
        order = sorted(range(len(given)), key=lambda i: given[i])
        drawn = dict(zip(order, self.empty_rows(), strict=True))
        first = len(given) - len(index)
        rows = [drawn[first + k] for k in range(len(index))]
        return pd.Series(rows, index=index, dtype=int)

    def region(self, row: int, col: int) -> tuple[Track, Track]:
        """Return the row and column track of a drawn cell.

        Parameters
        ----------
        row, col : int
            Drawn position. Negative values count from the end.
        """
        return self.drawn_rows[row], self.drawn_cols[col]

    def data_key(self, row: int, col: int) -> tuple[Any, Any] | None:
        """Return the row and column key of a drawn body cell.

        Parameters
        ----------
        row, col : int
            Drawn position. Negative values count from the end.

        Returns
        -------
        tuple or None
            The data keys, or None if the cell is not in the body.
        """
        row_track, col_track = self.region(row, col)
        if row_track.region is not Region.BODY or col_track.region is not Region.BODY:
            return None
        return self.index[row_track.pos], self.columns[col_track.pos]


def _positions(tracks: Sequence[Track], region: Region) -> tuple[int, ...]:
    return tuple(i for i, t in enumerate(tracks) if t.region is region)


def _check_pos(what: str, pos: Any, largest: int) -> None:
    if isinstance(pos, bool) or not isinstance(pos, numbers.Integral):
        raise TypeError(f"{what} {pos!r}: a data position (int)")
    if not 0 <= pos <= largest:
        msg = f"{what} {pos!r}: a data position from 0 to {largest}"
        raise ValueError(msg)


def _data_pos(pos: int, n: int, what: str) -> int:
    if not -n <= pos < n:
        raise IndexError(f"{what} {pos}: out of range for {n}")
    return pos % n
