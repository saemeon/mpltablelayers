"""Highlights: shade each cell whose value meets a condition, as pandas' ``Styler``.

Each highlight is ``Selection.where`` with a condition, then one `PatchLayer` per
cell, on the cell's ``Selection.transform``.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Hashable, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd

from ._select.spec import Region
from .layers import LayerGroup, Pad, PatchLayer

if TYPE_CHECKING:
    from .grid import Selection

__all__ = ["highlight_between", "highlight_max", "highlight_min", "highlight_null"]

HIGHLIGHT_COLOR = "#e3eef8"
_AXES: dict[Any, int | None] = {0: 0, "index": 0, 1: 1, "columns": 1, None: None}
_INCLUSIVE = ("both", "neither", "left", "right")

Cell = tuple[int, int]


def _has_body(selection: Selection) -> bool:
    spec = selection.spec
    for position in selection.positions:
        row_track, col_track = spec.region(*position)
        if row_track.region is Region.BODY and col_track.region is Region.BODY:
            return True
    return False


def _numeric(frame: pd.DataFrame) -> pd.DataFrame:
    """Return the values as floats; a value that is no number becomes NaN."""
    numbers = frame.apply(pd.to_numeric, errors="coerce").astype(float)
    return numbers


def _axis(axis: Any) -> int | None:
    if not isinstance(axis, Hashable) or axis not in _AXES:
        raise ValueError(f"axis {axis!r}: use 0 or 'index', 1 or 'columns', or None")
    return _AXES[axis]


def _shade(
    selection: Selection,
    cond: Callable[[pd.DataFrame], Any],
    facecolor: Any,
    pad: Pad,
    props: dict[str, Any],
) -> LayerGroup:
    """Shade each cell of ``selection.where(cond)``, one `PatchLayer` per cell."""
    if "edgecolor" not in props:
        props = {"edgecolor": "none", "linewidth": 0, **props}
    # header and label cells have no value: nothing to highlight
    positions = selection.where(cond).positions if _has_body(selection) else ()
    layers = [
        PatchLayer(
            replace(selection, positions=(position,)),
            pad=pad,
            facecolor=facecolor,
            **props,
        )
        for position in positions
    ]
    group = LayerGroup(selection, layers)
    return group


def _extreme(
    selection: Selection,
    axis: Any,
    pick: str,
    facecolor: Any,
    pad: Pad,
    props: dict[str, Any],
) -> LayerGroup:
    direction = _axis(axis)

    def cond(frame: pd.DataFrame) -> pd.DataFrame:
        numbers = _numeric(frame)
        if direction is None:
            return numbers == getattr(numbers, pick)(axis=None)
        target = getattr(numbers, pick)(axis=direction)
        return numbers.eq(target, axis=1 - direction)

    group = _shade(selection, cond, facecolor, pad, props)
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

    Natural mode: per cell; one patch on each cell that meets the condition, no
    ``per=``.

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
    group = _extreme(selection, axis, "max", facecolor, pad, props)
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

    Natural mode: per cell; one patch on each cell that meets the condition, no
    ``per=``.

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
    group = _extreme(selection, axis, "min", facecolor, pad, props)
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

    Natural mode: per cell; one patch on each cell that meets the condition, no
    ``per=``.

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
    closed_low = inclusive in ("both", "left")
    closed_high = inclusive in ("both", "right")

    def cond(frame: pd.DataFrame) -> np.ndarray:
        values = _numeric(frame).to_numpy()
        n_groups = 1 if direction is None else values.shape[1 - direction]
        lows = np.array(_ends(left, n_groups, direction, "left"))
        highs = np.array(_ends(right, n_groups, direction, "right"))
        if direction == 1:
            lows, highs = lows[:, None], highs[:, None]
        with np.errstate(invalid="ignore"):
            above = np.isnan(lows) | (values >= lows if closed_low else values > lows)
            below = np.isnan(highs) | (
                values <= highs if closed_high else values < highs
            )
        inside = ~np.isnan(values) & above & below
        return inside

    group = _shade(selection, cond, facecolor, pad, props)
    return group


def highlight_null(
    selection: Selection,
    *,
    facecolor: Any = HIGHLIGHT_COLOR,
    pad: Pad = 0,
    **props: Any,
) -> LayerGroup:
    """Shade the cells with a missing value, as ``Styler.highlight_null``.

    Natural mode: per cell; one patch on each cell that meets the condition, no
    ``per=``.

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
    group = _shade(selection, lambda frame: frame.isna(), facecolor, pad, props)
    return group
