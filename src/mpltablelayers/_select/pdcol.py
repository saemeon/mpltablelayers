"""Evaluate pandas 3 ``pd.col`` expressions and functions on a table's keys."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

_EXPRESSION: type | None
try:
    from pandas.api import typing as _pandas_typing

    _EXPRESSION = _pandas_typing.Expression
except AttributeError:  # pandas < 3 has no pd.col
    _EXPRESSION = None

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
_EXPR_FRAME = (
    "{key!r} gives a DataFrame, not one value per row: pd.col of a top level of "
    "MultiIndex columns; give a full key, e.g. pd.col(('2025', 'H1')), or reduce "
    "it, e.g. pd.col('2025').max(axis=1)"
)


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
