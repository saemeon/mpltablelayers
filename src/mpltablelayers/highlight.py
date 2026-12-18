"""Highlights: shade each cell whose value meets a condition, as pandas' ``Styler``.

Each highlight is one `PatchLayer` per cell, on the cell's ``Selection.transform``.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Hashable, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd

from ._spec import Region
from .layers import LayerGroup, Pad, PatchLayer

if TYPE_CHECKING:
    from .grid import Selection

__all__ = ["highlight_between", "highlight_max", "highlight_min", "highlight_null"]

HIGHLIGHT_COLOR = "#fbe7a1"
_AXES: dict[Any, int | None] = {0: 0, "index": 0, 1: 1, "columns": 1, None: None}
_INCLUSIVE = ("both", "neither", "left", "right")

Cell = tuple[int, int]


def _body_cells(selection: Selection) -> list[tuple[Cell, Any]]:
    """Return the body cells of the selection with their values, in selection order."""
    spec = selection.spec
    cells = []
    for position, value in zip(selection.positions, selection.values, strict=True):
        row_track, col_track = spec.region(*position)
        if row_track.region is Region.BODY and col_track.region is Region.BODY:
            cells.append((position, value))
    return cells


def _number(value: Any) -> float:
    number = pd.to_numeric(pd.Series([value], dtype=object), errors="coerce").iloc[0]
    return float(number)


def _axis(axis: Any) -> int | None:
    if not isinstance(axis, Hashable) or axis not in _AXES:
        raise ValueError(f"axis {axis!r}: use 0 or 'index', 1 or 'columns', or None")
    return _AXES[axis]


def _groups(
    selection: Selection, axis: int | None
) -> dict[int, list[tuple[Cell, float]]]:
    """Group the numeric body cells: by column (axis 0), by row (1) or all (None)."""
    groups: dict[int, list[tuple[Cell, float]]] = {}
    for position, value in _body_cells(selection):
        key = 0 if axis is None else position[1 - axis]
        groups.setdefault(key, []).append((position, _number(value)))
    return groups


def _shade(
    selection: Selection,
    cells: Sequence[Cell],
    facecolor: Any,
    pad: Pad,
    props: dict[str, Any],
) -> LayerGroup:
    if "edgecolor" not in props:
        props = {"edgecolor": "none", "linewidth": 0, **props}
    order = set(cells)
    layers = [
        PatchLayer(
            replace(selection, positions=(position,)),
            pad=pad,
            facecolor=facecolor,
            **props,
        )
        for position in selection.positions
        if position in order
    ]
    group = LayerGroup(selection, layers)
    return group


def _extreme(
    selection: Selection,
    axis: Any,
    pick: Callable[[list[float]], float],
    facecolor: Any,
    pad: Pad,
    props: dict[str, Any],
) -> LayerGroup:
    cells = []
    for members in _groups(selection, _axis(axis)).values():
        finite = [v for _, v in members if not math.isnan(v)]
        if not finite:
            continue
        target = pick(finite)
        cells += [position for position, v in members if v == target]
    group = _shade(selection, cells, facecolor, pad, props)
    return group


def highlight_max(
    selection: Selection,
    *,
    axis: int | str | None = 0,
    facecolor: Any = HIGHLIGHT_COLOR,
    pad: Pad = 0,
    **props: Any,
) -> LayerGroup:
    """Shade the cells with the largest value, as ``Styler.highlight_max``.

    All cells that tie for the largest value are shaded. Only the selected cells
    take part in the comparison.

    Parameters
    ----------
    selection : Selection
        Cells to compare. Cells without a numeric value (missing, NaN, header or
        label cells) are left out.
    axis : {0 or "index", 1 or "columns", None}
        Compare within each column (0), within each row (1) or over the whole
        selection (None).
    facecolor : color
        Fill colour of a highlight.
    pad : float or (float, float)
        Space added on each side of a cell, in points.
    **props
        Patch properties of each highlight, as ``Patch.set``; e.g.
        ``edgecolor="C3", fill=False`` draws an outline instead of a fill. The
        cell borders draw above a highlight, so give an outline a negative `pad`.

    Returns
    -------
    LayerGroup
        One `PatchLayer` per highlighted cell.
    """
    group = _extreme(selection, axis, max, facecolor, pad, props)
    return group


def highlight_min(
    selection: Selection,
    *,
    axis: int | str | None = 0,
    facecolor: Any = HIGHLIGHT_COLOR,
    pad: Pad = 0,
    **props: Any,
) -> LayerGroup:
    """Shade the cells with the smallest value, as ``Styler.highlight_min``.

    All cells that tie for the smallest value are shaded. Only the selected cells
    take part in the comparison.

    Parameters
    ----------
    selection : Selection
        Cells to compare. Cells without a numeric value (missing, NaN, header or
        label cells) are left out.
    axis : {0 or "index", 1 or "columns", None}
        Compare within each column (0), within each row (1) or over the whole
        selection (None).
    facecolor : color
        Fill colour of a highlight.
    pad : float or (float, float)
        Space added on each side of a cell, in points.
    **props
        Patch properties of each highlight, as ``Patch.set``; e.g.
        ``edgecolor="C3", fill=False`` draws an outline instead of a fill. The
        cell borders draw above a highlight, so give an outline a negative `pad`.

    Returns
    -------
    LayerGroup
        One `PatchLayer` per highlighted cell.
    """
    group = _extreme(selection, axis, min, facecolor, pad, props)
    return group


def _ends(end: Any, n_groups: int, axis: int | None, name: str) -> list[float]:
    """Return one end per group: a scalar repeated, or a sequence checked."""
    if end is None:
        return [math.nan] * n_groups
    if np.ndim(end) == 0:
        return [float(end)] * n_groups
    if axis is None:
        msg = f"{name} has one value per row or column: give axis=0 or axis=1"
        raise ValueError(msg)
    values = [float(v) for v in end]
    if len(values) != n_groups:
        kind = "columns" if axis == 0 else "rows"
        msg = f"{name} has {len(values)} values, the selection has {n_groups} {kind}"
        raise ValueError(msg)
    return values


def highlight_between(
    selection: Selection,
    left: float | Sequence[float] | None = None,
    right: float | Sequence[float] | None = None,
    *,
    axis: int | str | None = 0,
    inclusive: str = "both",
    facecolor: Any = HIGHLIGHT_COLOR,
    pad: Pad = 0,
    **props: Any,
) -> LayerGroup:
    """Shade the cells with a value in a range, as ``Styler.highlight_between``.

    Parameters
    ----------
    selection : Selection
        Cells to test. Cells without a numeric value (missing, NaN, header or
        label cells) are never shaded.
    left, right : float, sequence of float or None
        Lower and upper end of the range. A sequence gives one end per column
        (`axis` 0) or per row (`axis` 1) of the selection, from the left or the
        top. If None, the range is open on that side.
    axis : {0 or "index", 1 or "columns", None}
        Direction a sequence of ends runs in; unused for scalar ends.
    inclusive : {"both", "neither", "left", "right"}
        Ends that belong to the range.
    facecolor : color
        Fill colour of a highlight.
    pad : float or (float, float)
        Space added on each side of a cell, in points.
    **props
        Patch properties of each highlight, as ``Patch.set``; e.g.
        ``edgecolor="C3", fill=False`` draws an outline instead of a fill. The
        cell borders draw above a highlight, so give an outline a negative `pad`.

    Returns
    -------
    LayerGroup
        One `PatchLayer` per highlighted cell.
    """
    if inclusive not in _INCLUSIVE:
        raise ValueError(f"inclusive {inclusive!r}: use one of {_INCLUSIVE}")
    direction = _axis(axis)
    groups = _groups(selection, direction)
    keys = sorted(groups)
    lows = _ends(left, len(keys), direction, "left")
    highs = _ends(right, len(keys), direction, "right")
    closed_low = inclusive in ("both", "left")
    closed_high = inclusive in ("both", "right")

    def inside(value: float, low: float, high: float) -> bool:
        if math.isnan(value):
            return False
        above = math.isnan(low) or (value >= low if closed_low else value > low)
        below = math.isnan(high) or (value <= high if closed_high else value < high)
        return above and below

    cells = [
        position
        for key, low, high in zip(keys, lows, highs, strict=True)
        for position, value in groups[key]
        if inside(value, low, high)
    ]
    group = _shade(selection, cells, facecolor, pad, props)
    return group


def highlight_null(
    selection: Selection,
    *,
    facecolor: Any = HIGHLIGHT_COLOR,
    pad: Pad = 0,
    **props: Any,
) -> LayerGroup:
    """Shade the cells with a missing value, as ``Styler.highlight_null``.

    A value is missing if ``pandas.isna`` says so (None, NaN, NaT, ``pd.NA``).

    Parameters
    ----------
    selection : Selection
        Cells to test. Header and label cells have no data value and are never
        shaded.
    facecolor : color
        Fill colour of a highlight.
    pad : float or (float, float)
        Space added on each side of a cell, in points.
    **props
        Patch properties of each highlight, as ``Patch.set``; e.g.
        ``edgecolor="C3", fill=False`` draws an outline instead of a fill. The
        cell borders draw above a highlight, so give an outline a negative `pad`.

    Returns
    -------
    LayerGroup
        One `PatchLayer` per highlighted cell.
    """
    cells = [p for p, v in _body_cells(selection) if np.ndim(v) == 0 and pd.isna(v)]
    group = _shade(selection, cells, facecolor, pad, props)
    return group
