"""A set of drawn cells of a table spec, without any drawing."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, replace
from typing import Any

import numpy as np
import pandas as pd

from .pdcol import _EXPR_FRAME, _eval_on, _is_expression, _Names
from .spec import Region, TableSpec

__all__ = ["Cell", "Cells"]

Cell = tuple[int, int]
_NOT_BOOLEAN = "a condition is boolean, not of dtype {dtype}"


@dataclass(frozen=True, eq=False)
class Cells:
    """Drawn cells of a table spec, with the data keys behind them.

    A plain, frozen set of positions: it holds no data and draws nothing.

    Attributes
    ----------
    spec : TableSpec
        Spec the positions refer to.
    positions : tuple of (int, int)
        Drawn row and column of each selected cell, in selection order, each once.
    row_key, col_key : object
        Keys the selection was made with, for error messages.
    """

    spec: TableSpec
    positions: tuple[Cell, ...]
    row_key: Any = None
    col_key: Any = None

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

    def blocks(self) -> list[tuple[Cell, ...]]:
        """Split the selection into rectangular blocks of adjacent cells.

        Blocks are found in reading order: each starts at the first selected cell
        not yet in a block (from the top, then from the left), grows to the right
        while the row goes on, then down while each next row covers the same
        columns. A rectangular selection is one block. Each block keeps the
        selection order. Title and empty rows and columns without a selected cell
        do not split a block.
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

    def iter_cells(self) -> Iterator[Any]:
        """Iterate over the selected cells, each as a selection of one cell.

        The cells come in reading order: row by row from the top, each row from
        the left, whatever the selection order. Each is of the type of the
        selection, so every verb works on it, as the parts that pandas' ``items``
        and ``iterrows`` yield are frames and series.

        Yields
        ------
        Cells
            One selected cell, without the keys it was selected with.

        Examples
        --------
        >>> for cell in t.loc[:, "Q4"].iter_cells():
        ...     cell.set(color="C3" if cell.values[0] < 0 else "black")
        """
        for position in sorted(self.positions):
            yield self._with((position,))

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

    def where(self, cond: Any, data: pd.DataFrame) -> Cells:
        """Return the selected cells that meet a condition, as ``DataFrame.where``.

        As `mpltablelayers.Selection.where`, with the data drawn in the body
        given.

        Parameters
        ----------
        cond : pandas.Series, pandas.DataFrame, array, callable or pd.col expression
            Condition, as for `mpltablelayers.Selection.where`.
        data : pandas.DataFrame
            Data drawn in the body.
        """
        found = _where(self, data, cond)
        cells = replace(self, positions=found)
        return cells

    def _with(self, positions: tuple[Cell, ...]) -> Any:
        """Return cells of the same kind and spec, without the keys."""
        cells = replace(self, positions=positions, row_key=None, col_key=None)
        return cells

    # Set operations, as on pandas.Index; the result may have gaps.

    def __or__(self, other: Any) -> Any:
        """Return the cells of either selection: self's first, then other's."""
        if not isinstance(other, Cells):
            return NotImplemented
        found = _unique([*self.positions, *self._same(other).positions])
        return self._with(found)

    def __and__(self, other: Any) -> Any:
        """Return the cells of both selections, in the order of self."""
        if not isinstance(other, Cells):
            return NotImplemented
        theirs = set(self._same(other).positions)
        found = tuple(p for p in self.positions if p in theirs)
        return self._with(found)

    def __sub__(self, other: Any) -> Any:
        """Return the cells of self that are not in other, in the order of self."""
        if not isinstance(other, Cells):
            return NotImplemented
        theirs = set(self._same(other).positions)
        found = tuple(p for p in self.positions if p not in theirs)
        return self._with(found)

    def _same(self, other: Cells) -> Cells:
        if other.spec is not self.spec:
            raise ValueError("a set operation needs two selections of the same table")
        return other


def _where(selection: Cells, data: pd.DataFrame, cond: Any) -> tuple[Cell, ...]:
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


def _unique(positions: list[Cell]) -> tuple[Cell, ...]:
    return tuple(dict.fromkeys(positions))
