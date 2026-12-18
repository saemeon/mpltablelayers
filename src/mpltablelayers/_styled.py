"""Draw what a pandas Styler gives: cell styles and formatted texts on a drawn table.

`table` reads a Styler with `read` and applies the result with `apply` after the back
end has built the cells. The reading itself is pure and lives in `styler.py`.
"""

from __future__ import annotations

import warnings
from collections.abc import Set
from typing import TYPE_CHECKING, Any

from ._select.rows import _is_empty_row
from .styler import CellStyle, StyledTable, read_styler

if TYPE_CHECKING:
    from ._table import Table

__all__ = ["apply", "read"]

_RELATIVE = {"bolder": "bold", "lighter": "light"}


def read(styler: Any) -> StyledTable:
    """Read a Styler; warn at the line that called `table`, not inside the package."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        styled = read_styler(styler)
    for warning in caught:
        # read -> table -> the caller of table
        warnings.warn(warning.message, warning.category, stacklevel=3)
    return styled


def apply(table: Table, styled: StyledTable, skip_cols: Set[int] = frozenset()) -> None:
    """Set the styles and the formatted texts of `styled` on the drawn cells.

    The texts of the data columns in `skip_cols` stay as drawn (`table`'s
    ``formats`` win).
    """
    spec = table.spec
    rows = _drawn_rows(styled, spec)
    for (row, col), text in styled.texts.items():
        if row in rows and col not in skip_cols:
            cell = table.backend.cell(rows[row], spec.drawn_col(col))
            cell.get_text().set_text(text)
    for (row, col), style in styled.cells.items():
        position = _position(row, col, rows, spec)
        if position is not None:
            table.cells[position].set(**_props(style))


def _drawn_rows(styled: StyledTable, spec) -> dict[int, int]:
    """Return the drawn row of each body row of `styled` that the table draws.

    The row layout leaves out empty rows (no drawn label, no values), so a row of
    `styled.data` and a row of the drawn body can differ.
    """
    data = styled.data
    kept = [
        r
        for r, (key, (_, values)) in enumerate(
            zip(data.index, data.iterrows(), strict=True)
        )
        if not _is_empty_row(key, values)
    ]
    drawn = {row: spec.drawn_row(pos) for pos, row in enumerate(kept)}
    return drawn


def _position(row: int, col: int, rows: dict[int, int], spec) -> tuple[int, int] | None:
    """Return the drawn cell of a `StyledTable` key, or None if it is not drawn.

    Header rows count from -1 (next to the body) upwards; the label column is -1.
    """
    if row < 0:
        level = spec.n_header + row
        if col < 0 or level < 0:
            return None
        return spec.header_row(level), spec.drawn_col(col)
    if row not in rows:
        return None
    if col < 0:
        if spec.n_label_cols == 0:
            return None
        return rows[row], spec.label_col(0)
    return rows[row], spec.drawn_col(col)


def _props(style: CellStyle) -> dict[str, Any]:
    """Return the `Selection.set` properties of a cell style."""
    props: dict[str, Any] = {}
    if style.background is not None:
        props["facecolor"] = style.background
    if style.weight is not None:
        # CSS's relative weights; matplotlib knows only absolute ones
        props["fontweight"] = _RELATIVE.get(style.weight, style.weight)
    if style.style is not None:
        props["fontstyle"] = style.style
    if style.color is not None:
        props["color"] = style.color
    if style.align is not None:
        # matplotlib's Cell places its text by the text's horizontal alignment
        props["ha"] = style.align
    return props
