"""Cell marks: data bars and icons, one per cell, sized or chosen by the cell's value.

Each mark is a configuration of a base layer (`PatchLayer`, `PathLayer`,
`TextLayer`) on the cell's ``Selection.transform``.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd
from matplotlib.patches import Rectangle

from .layers import Layer, LayerGroup, PatchLayer, PathLayer, TextLayer

if TYPE_CHECKING:
    from .grid import Selection

__all__ = ["data_bars", "delta_arrows", "icons"]


class _DataBars(LayerGroup):
    """Data bars and their zero lines; `layers` holds both, bars first."""

    def __init__(
        self, selection: Selection, bars: Sequence[Layer], zero_lines: Sequence[Layer]
    ) -> None:
        super().__init__(selection, [*bars, *zero_lines])
        self.bars = list(bars)
        self.zero_lines = list(zero_lines)

    def remove(self) -> None:
        """Remove the bars and the zero lines from the figure."""
        super().remove()
        self.bars, self.zero_lines = [], []


def _numbers(selection: Selection) -> list[float]:
    values = pd.to_numeric(pd.Series(selection.values, dtype=object), errors="coerce")
    numbers = [float(v) for v in values]
    return numbers


def _cell(selection: Selection, position: tuple[int, int]) -> Selection:
    return replace(selection, positions=(position,))


def data_bars(
    selection: Selection,
    *,
    vmin: float | None = None,
    vmax: float | None = None,
    color: Any = "0.75",
    negative_color: Any = "#e4a9a7",
    height: float = 0.6,
    pad: float = 2,
    zero_line: bool = True,
    **props: Any,
) -> LayerGroup:
    """Draw a bar inside each cell, its length by the cell's value.

    Natural mode: per cell; one bar in each cell, no ``per=``.

    All bars share one scale, from `vmin` to `vmax`. A bar starts at zero, so a
    negative value draws to the left of zero. The bars sit above the cell fills
    and below the cell texts, so the texts stay readable; a light `color` keeps
    the contrast.

    Parameters
    ----------
    selection : Selection
        Cells to draw in. Cells without a numeric value (missing, NaN, header or
        label cells) get no bar.
    vmin, vmax : float or None
        Ends of the scale at the left and the right edge of each cell. If None,
        the smallest (largest) value of the selection, extended to include 0.
        Bars beyond the scale stop at the cell edge.
    color : color
        Fill colour of a bar for a value of 0 or more.
    negative_color : color
        Fill colour of a bar for a negative value.
    height : float
        Height of a bar, as a fraction of the row height; the bar is centred.
    pad : float
        Space between the bar's scale and the left and right cell edges, in
        points.
    zero_line : bool
        If True and the scale has values on both sides of 0, draw a vertical line
        through 0 in each cell with a value.
    **props
        Patch properties of each bar, as ``Patch.set``.

    Returns
    -------
    LayerGroup
        One `PatchLayer` per bar, then one `PathLayer` per zero line. The
        attributes ``bars`` and ``zero_lines`` hold the two kinds apart.

    Raises
    ------
    ValueError
        If the selection has no numeric value and `vmin` or `vmax` is None.
    """
    numbers = _numbers(selection)
    finite = [v for v in numbers if not math.isnan(v)]
    if not finite and (vmin is None or vmax is None):
        raise ValueError("the selection holds no numeric value; give vmin and vmax")
    low = min(0.0, *finite) if vmin is None else float(vmin)
    high = max(0.0, *finite) if vmax is None else float(vmax)
    span = high - low if high > low else 1.0

    def frac(value: float) -> float:
        return float(np.clip((value - low) / span, 0, 1))

    zero = frac(0.0)
    props.setdefault("edgecolor", "none")
    props.setdefault("linewidth", 0)
    bottom = (1 - height) / 2
    bars, lines = [], []
    for position, value in zip(selection.positions, numbers, strict=True):
        if math.isnan(value):
            continue
        cell = _cell(selection, position)
        x0, x1 = sorted((zero, frac(value)))
        patch = Rectangle((x0, bottom), x1 - x0, height)
        fill = negative_color if value < 0 else color
        bars.append(PatchLayer(cell, patch, pad=(-pad, 0), facecolor=fill, **props))
        if zero_line and low < 0 < high:
            xy = [(zero, 0.0), (zero, 1.0)]
            lines.append(
                PathLayer(cell, xy, pad=(-pad, 0), color="0.35", linewidth=0.8)
            )
    group = _DataBars(selection, bars, lines)
    return group


def _icon_layers(
    selection: Selection,
    pick: Any,
    loc: str,
    offset: float,
    props: dict[str, Any],
) -> LayerGroup:
    if loc not in ("left", "right"):
        raise ValueError(f"loc {loc!r}: use 'left' or 'right'")
    x, dx = (0.0, offset) if loc == "left" else (1.0, -offset)
    props.setdefault("ha", loc)
    layers = []
    for position, value in zip(selection.positions, _numbers(selection), strict=True):
        if math.isnan(value):
            continue
        mark = pick(value)
        if mark is None:
            continue
        glyph, color = mark
        cell = _cell(selection, position)
        style = props if color is None else {**props, "color": color}
        layers.append(TextLayer(cell, glyph, (x, 0.5), offset=(dx, 0), **style))
    group = LayerGroup(selection, layers)
    return group


def icons(
    selection: Selection,
    thresholds: Sequence[float],
    glyphs: Sequence[str],
    *,
    colors: Sequence[Any] | None = None,
    loc: str = "left",
    offset: float = 3,
    **props: Any,
) -> LayerGroup:
    """Draw an icon in each cell, chosen by the class of the cell's value.

    Natural mode: per cell; one icon in each cell, no ``per=``.

    The thresholds split the values into classes, as ``numpy.digitize``: a value
    below ``thresholds[0]`` is in the first class, a value equal to a threshold
    is in the class above it.

    Parameters
    ----------
    selection : Selection
        Cells to mark. Cells without a numeric value get no icon.
    thresholds : sequence of float
        Class limits, increasing.
    glyphs : sequence of str
        Glyph of each class, from the lowest; one more than `thresholds`. Any
        text works, e.g. ``"●"``, ``"▲"`` or ``"★★☆"``; the font must have the
        glyph.
    colors : sequence of color or None
        Colour of each class, from the lowest. If None, the text colour.
    loc : {"left", "right"}
        Side of the cell the icon sits on.
    offset : float
        Space between the cell edge and the icon, in points.
    **props
        Text properties of each icon, as ``Text.set``.

    Returns
    -------
    LayerGroup
        One `TextLayer` per icon.
    """
    if len(glyphs) != len(thresholds) + 1:
        msg = (
            f"give one icon more than thresholds: {len(thresholds)} thresholds, "
            f"{len(glyphs)} icons"
        )
        raise ValueError(msg)
    if colors is not None and len(colors) != len(glyphs):
        raise ValueError(f"give one colour per icon: {len(glyphs)} icons")
    limits = np.asarray(thresholds, dtype=float)

    def pick(value: float) -> tuple[str, Any]:
        k = int(np.digitize(value, limits))
        return glyphs[k], None if colors is None else colors[k]

    group = _icon_layers(selection, pick, loc, offset, props)
    return group


def delta_arrows(
    selection: Selection,
    *,
    up: str = "▲",
    down: str = "▼",
    colors: tuple[Any, Any] = ("#4a7ab5", "#c0504d"),
    loc: str = "left",
    offset: float = 3,
    **props: Any,
) -> LayerGroup:
    """Draw an up or a down arrow in each cell, by the sign of the cell's value.

    Natural mode: per cell; one arrow in each cell, no ``per=``.

    A value of 0 gets no arrow.

    Parameters
    ----------
    selection : Selection
        Cells to mark, e.g. a column of changes. Cells without a numeric value
        get no arrow.
    up, down : str
        Glyphs for a positive and a negative value.
    colors : (color, color)
        Colours for a positive and a negative value.
    loc : {"left", "right"}
        Side of the cell the arrow sits on.
    offset : float
        Space between the cell edge and the arrow, in points.
    **props
        Text properties of each arrow, as ``Text.set``.

    Returns
    -------
    LayerGroup
        One `TextLayer` per arrow.
    """

    def pick(value: float) -> tuple[str, Any] | None:
        if value > 0:
            return up, colors[0]
        if value < 0:
            return down, colors[1]
        return None

    group = _icon_layers(selection, pick, loc, offset, props)
    return group
