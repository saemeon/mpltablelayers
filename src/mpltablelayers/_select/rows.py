"""Row labels of a table: the layout from a row index, and the styles that draw it.

The layout is pure (pandas and stdlib only); the drawing reads a `RowStyle`.
"""

from __future__ import annotations

import dataclasses
import math
from typing import Any, Literal

import numpy as np
import pandas as pd

__all__ = ["RowLayout", "RowStyle", "columns", "indent", "titles"]


def _is_filler(value: Any) -> bool:
    """Return whether a level of a key is empty: None, NaN, pd.NA or ""."""
    return (
        value is None
        or value is pd.NA
        or (isinstance(value, float) and math.isnan(value))
        or (isinstance(value, str) and value == "")
    )


def _own_level(key: Any) -> int:
    """Return the level of a key with its own label: the last that is no filler."""
    return max(
        (level for level, value in enumerate(key) if not _is_filler(value)), default=0
    )


def _is_marker(value: Any) -> bool:
    """Return whether a label only makes a key unique: a text that starts with "_"."""
    return isinstance(value, str) and value.startswith("_")


def _is_empty_row(key: Any, values: pd.Series) -> bool:
    """Return whether a row has no label that is drawn and no values."""
    parts = key if isinstance(key, tuple) else (key,)
    no_label = all(_is_filler(v) or _is_marker(v) for v in parts)
    no_values = all(_is_filler(v) for v in values)
    return no_label and no_values


def _drop_empty_rows(
    data: pd.DataFrame,
) -> tuple[pd.DataFrame, list[int], pd.Index]:
    """Return the data without its empty rows, the rows with an empty row above,
    and the keys of the empty rows.

    An empty row after the last row has the position ``len(kept)``.
    """
    empty = [
        _is_empty_row(key, row)
        for key, (_, row) in zip(data.index, data.iterrows(), strict=True)
    ]
    kept = [r for r, is_empty in enumerate(empty) if not is_empty]
    if empty and not kept:
        msg = (
            'every row is an empty row (no drawn label, e.g. "" or "_", and no '
            "values), so no row is left to draw; give the rows labels, e.g. "
            "index=range(n)"
        )
        raise ValueError(msg)
    empty_rows = [
        sum(not e for e in empty[:r]) for r, is_empty in enumerate(empty) if is_empty
    ]
    kept_data = data.iloc[kept]
    if len(kept) < len(data):
        kept_data = _whole_to_int(kept_data, data)
    empty_index = data.index[[r for r, is_empty in enumerate(empty) if is_empty]]
    return kept_data, empty_rows, empty_index


def _whole_to_int(kept: pd.DataFrame, data: pd.DataFrame) -> pd.DataFrame:
    """Return `kept` with whole-number float columns as int64.

    A column is converted only if its missing values were all in the empty rows:
    pandas turns a column of whole numbers into floats for the missing values of an
    empty row, e.g. ``[412, None, 31]``.
    """
    converted = {}
    for c in range(kept.shape[1]):
        col = kept.iloc[:, c]
        if (
            not pd.api.types.is_float_dtype(col.dtype)
            or not data.iloc[:, c].isna().any()
        ):
            continue
        if col.notna().all() and np.isfinite(col).all() and (col % 1 == 0).all():
            converted[c] = col.astype("int64")
    if not converted:
        return kept
    result = kept.copy()
    for c, col in converted.items():
        result.isetitem(c, col)
    return result


def _paths(index: pd.MultiIndex) -> list[tuple[Any, ...]]:
    """Return each key without its markers and fillers: the labels down to its own."""
    paths: list[tuple[Any, ...]] = []
    for key in index:
        shown = list(key)
        while shown and _is_marker(shown[0]):
            shown.pop(0)  # a marker only makes the key unique
        if any(_is_marker(v) for v in shown):
            msg = (
                f'row {key!r}: a label starting with "_" comes only before the labels; '
                "it is not drawn and makes repeated keys unique"
            )
            raise ValueError(msg)
        level = _own_level(shown)
        if (
            not shown
            or _is_filler(shown[0])
            or any(_is_filler(v) for v in shown[:level])
        ):
            msg = (
                f'row {key!r}: no label, or a filler (None, NaN or "") before a label; '
                "fillers come only after the labels"
            )
            labels = [v for v in shown if not _is_filler(v)]
            if shown and _is_filler(shown[0]) and labels:
                # e.g. ("", "Row 1") for a plain row above the first title
                fixed = tuple(labels) + (None,) * (len(shown) - len(labels))
                msg += f"; for a plain row above the first title, write {fixed!r}"
            raise ValueError(msg)
        paths.append(tuple(shown[: level + 1]))
    return paths


@dataclasses.dataclass(frozen=True)
class RowLayout:
    """The rows of a table as drawn: labels, indent steps, parent and title rows.

    Row positions count the rows of `data` from 0: the inserted title and empty rows
    do not shift them.

    Parameters
    ----------
    data : pandas.DataFrame
        The data without its empty rows.
    labels : list of str
        The drawn label of each row, without its indent.
    levels : list of int
        The indent steps of each row.
    parents : list of bool
        Whether each row is a parent: the nearest row with the labels of rows
        below it.
    title_rows : list of tuple of (int, str)
        The title rows: the row each title stands above, and its text.
    empty_rows : list of int
        The rows with an empty row above; ``len(data)`` for an empty row below the
        last row.
    empty_index : pandas.Index, optional
        The keys the empty rows had in the index, one per entry of `empty_rows`
        and in its order. If None, the empty rows have no keys.
    """

    # a DataFrame has no truth value, so layouts compare without it
    data: pd.DataFrame = dataclasses.field(compare=False)
    labels: list[str]
    levels: list[int]
    parents: list[bool]
    title_rows: list[tuple[int, str]]
    empty_rows: list[int]
    empty_index: pd.Index | None = dataclasses.field(default=None, compare=False)

    @classmethod
    def from_frame(cls, data: pd.DataFrame) -> RowLayout:
        """Return the layout of the rows of a frame, from its row index and values.

        Without a MultiIndex, each label is drawn as given. In a MultiIndex, the
        levels nest as the levels of the header do: each level is one indent step. A
        row's label is its last level that is no filler (None, NaN or ""); fillers
        come only after the labels. An outer label with a row of its own, e.g.
        ``("Services", None)``, is a parent: the rows below it are indented one step.
        An outer label of the first level without a row of its own, e.g. ``"Core
        inflation"`` in ``("Core inflation", "Trimmed mean")``, is a title: drawn once
        above its rows, which are not indented.

        Keys may repeat, as pandas allows: a row's parent is the nearest row above it
        with the parent's labels. A label that starts with "_" before the other
        labels, e.g. ``"_m/m"`` in ``("_m/m", "Services", None)``, is not drawn: it
        only makes a key unique, which pandas' Styler needs for its cell styles.

        A row without a drawn label and without values (None, NaN, pd.NA or ""),
        e.g. ``("_", None)`` or ``""`` in a flat index, is an empty row: it is left
        out of `data` and drawn as an empty row above the next row. An empty row at
        the end is drawn below the last row, e.g. to hold a chart (`add_row_axes`).
        Its key stays in `empty_index`, so a selection can reach it by key.
        Its missing values do not make whole numbers float: a float column whose
        missing values were all in empty rows and whose other values are whole
        numbers is int64 in `data`.

        Parameters
        ----------
        data : pandas.DataFrame
            The data of the table, rows in the order drawn.

        Returns
        -------
        RowLayout
            The layout of the rows.

        Raises
        ------
        ValueError
            If every row is an empty row, a key has no label, has a filler before a
            label or a label starting with "_" after a label, a parent's row stands
            only below its rows, or a level after the first has a title (an outer
            label without a row of its own).
        """
        data, empty_rows, empty_index = _drop_empty_rows(data)
        index = data.index
        if not isinstance(index, pd.MultiIndex):
            n = len(index)
            layout = cls(
                data=data,
                labels=[str(label) for label in index],
                levels=[0] * n,
                parents=[False] * n,
                title_rows=[],
                empty_rows=empty_rows,
                empty_index=empty_index,
            )
            return layout
        paths = _paths(index)
        present = set(paths)
        # the rows drawn so far, each at its latest position: a parent is the nearest
        latest: dict[tuple[Any, ...], int] = {}
        labels: list[str] = []
        levels: list[int] = []
        parents = [False] * len(paths)
        title_rows: list[tuple[int, str]] = []
        title: Any = None
        for i, path in enumerate(paths):
            depth = 0
            for k in range(1, len(path)):
                parent = path[:k]
                if parent in latest:
                    depth += 1
                    parents[latest[parent]] = True
                elif parent in present:
                    msg = (
                        f"the row of {parent!r} must stand above its row {index[i]!r}; "
                        "keep the rows in the order drawn (no sort_index)"
                    )
                    raise ValueError(msg)
                elif k > 1:
                    msg = (
                        f"row {index[i]!r}: {parent[-1]!r} has no row of its own; "
                        "only the first level can be a title"
                    )
                    raise ValueError(msg)
            row_title = path[0] if len(path) > 1 and path[:1] not in present else None
            if row_title is not None and (
                row_title != title or i == 0 or paths[i - 1][0] != row_title
            ):
                title_rows.append((i, str(row_title)))
            title = row_title
            latest[path] = i
            labels.append(str(path[-1]))
            levels.append(depth)
        layout = cls(
            data=data,
            labels=labels,
            levels=levels,
            parents=parents,
            title_rows=title_rows,
            empty_rows=empty_rows,
            empty_index=empty_index,
        )
        return layout


@dataclasses.dataclass(frozen=True)
class RowStyle:
    """How the row labels of a `RowLayout` are drawn.

    Lengths are in em, a multiple of the font size of the label.

    Parameters
    ----------
    mode : {"indent", "titles", "columns"}
        How the levels are drawn. "indent": one label column, each level one indent
        step, titles as the layout gives them. "titles": as "indent", and each label
        of the first level is drawn as a title row. "columns": one label column per
        level, outer labels as vertical spans, as in a pivot table. "titles" differs
        from "indent" only for a first-level label with a row of its own, e.g.
        ``("A", None)``: its label gets the text properties of `title_props`, and
        the rows below it are one indent step less. An index without such rows
        draws the same in both modes.
    indent : float
        Indent per level, in em.
    parent_bold : bool
        If True, parent rows are drawn in bold.
    title_props : dict
        Properties of the title rows, as `Selection.set` takes them: text keys
        (``fontweight``, ``ha``, ``va``, ...) reach the title text, which spans
        the full width; cell keys (``facecolor``, ``pad``, ...) and ``height``
        reach the title rows. Titles are flush left by default.
    empty_row_height : float
        Height of an empty row, as a multiple of the height of a body row.
    label_space : float
        Extra width of the last label column, in em, added to the width its texts
        need at each draw. Not added to a label column of a set width.
    """

    mode: Literal["indent", "titles", "columns"] = "indent"
    indent: float = 1.0
    parent_bold: bool = False
    title_props: dict[str, Any] = dataclasses.field(default_factory=dict)
    empty_row_height: float = 1.0
    label_space: float = 0.0


indent = RowStyle()
titles = RowStyle(mode="titles", title_props={"fontweight": "bold"})
columns = RowStyle(mode="columns", indent=0.0)
