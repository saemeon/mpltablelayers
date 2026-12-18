"""Brackets, braces and badges on one side of a selection of table cells.

Each is a plain matplotlib artist on a transform built from ``Selection.transform``,
so it follows the cells; lengths across the side are in points.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.lines import Line2D
from matplotlib.text import Text
from matplotlib.transforms import ScaledTranslation, Transform

from .layers import (
    Layer,
    LayerGroup,
    TextLayer,
    _axes,
    _figure,
    _place,
    _refuse_per,
    _split,
    _table,
)

if TYPE_CHECKING:
    from .grid import Selection

__all__ = ["add_badge", "add_bracket"]

_SIDES = ("left", "right", "above", "below")
_KINDS = ("square", "curly")

# Knots of a curly brace along its side, in canonical units (0 .. 1) and as
# (fraction of the side, number of curl radii from that point): the curls keep
# their size in points while the straight parts take up the rest.
_BRACE_KNOTS = np.array([0, 0.125, 0.375, 0.5, 0.625, 0.875, 1])
_BRACE_AT = [(0, 0), (0, 1), (0.5, -1), (0.5, 0), (0.5, 1), (1, -1), (1, 0)]


class _SideTransform(Transform):
    """Map (along, out) on one side of a selection to display coordinates.

    ``along`` runs from 0 to 1 over the side of `along_trans` (bottom to top, or
    left to right). ``out`` is the distance from the edge of `edge_trans`, in
    points, away from the cells. With `curl` (points), ``along`` is canonical
    brace units (`_BRACE_KNOTS`), so the curls keep their size in points.
    """

    input_dims = 2
    output_dims = 2
    is_separable = False
    has_inverse = False
    # nothing resets the invalid flag of a non-affine transform, so without this a
    # second change of the cells would not reach the line's cached path
    pass_through = True

    def __init__(
        self,
        side: str,
        along_trans: Transform,
        edge_trans: Transform,
        dpi_trans: Transform,
        curl: float = 0,
    ) -> None:
        super().__init__()
        self._side = side
        self._along = along_trans
        self._edge = edge_trans
        self._dpi = dpi_trans
        self._curl = curl
        self.set_children(along_trans, edge_trans, dpi_trans)

    def _invalidate_internal(self, level: int, invalidating_node: Any) -> None:
        # the result is not affine in the children: any change of them is full;
        # private matplotlib API, guarded by test_drawn_bracket_follows_a_resize
        full = 2  # TransformNode._INVALID_FULL
        super()._invalidate_internal(full, invalidating_node)  # ty: ignore[unresolved-attribute]

    def transform_non_affine(self, values: Any) -> np.ndarray:
        values = np.asarray(values, dtype=float)
        along, out = values[:, 0], values[:, 1]
        (ax0, ay0), (ax1, ay1) = self._along.transform([[0, 0], [1, 1]])
        (ex0, ey0), (ex1, ey1) = self._edge.transform([[0, 0], [1, 1]])
        px = self._dpi.get_matrix()[0, 0] / 72
        vertical = self._side in ("left", "right")
        start, length = (ay0, ay1 - ay0) if vertical else (ax0, ax1 - ax0)
        if self._curl:
            radius = min(self._curl * px, abs(length) / 4)
            targets = [f * length + n * radius for f, n in _BRACE_AT]
            position = start + np.interp(along, _BRACE_KNOTS, targets)
        else:
            position = start + along * length
        sign = 1 if self._side in ("right", "above") else -1
        edge = {"left": ex0, "right": ex1, "above": ey1, "below": ey0}[self._side]
        across = edge + sign * out * px
        points = np.column_stack([across, position] if vertical else [position, across])
        return points

    def transform_path_non_affine(self, path: Any) -> Any:
        from matplotlib.path import Path

        return Path(self.transform_non_affine(path.vertices), path.codes)


def _brace(pad: float, depth: float, n: int = 16) -> np.ndarray:
    """Return the vertices of a curly brace in canonical units and points out."""
    r = depth / 2
    theta = np.linspace(0, np.pi / 2, n)
    # end curl: quarter circle from the end of the side to the middle line
    end = np.column_stack([0.125 * (1 - np.cos(theta)), pad + r * np.sin(theta)])
    # tip curl: quarter circle from the middle line out to the tip
    tip = np.column_stack(
        [0.375 + 0.125 * np.sin(theta), pad + 2 * r - r * np.cos(theta)]
    )
    half = np.vstack([end, tip])
    mirrored = np.column_stack([1 - half[::-1, 0], half[::-1, 1]])
    vertices = np.vstack([half, mirrored[1:]])
    return vertices


def add_bracket(
    selection: Selection,
    side: str = "right",
    text: str | None = None,
    *,
    kind: str = "square",
    outside: bool = False,
    pad: float = 3,
    depth: float = 5,
    labelpad: float = 3,
    textprops: dict[str, Any] | None = None,
    **props: Any,
) -> LayerGroup:
    """Draw a bracket or a curly brace along one side of a selection.

    Natural mode: per group; one bracket over the whole selection, no ``per=``.

    The bracket spans the side of the box of the selection, with its arms (or the
    ends of the brace) toward the cells. A label beside it names the group.

    Parameters
    ----------
    selection : Selection
        Cells to bracket; with gaps, the bracket spans the gaps too.
    side : {"right", "left", "above", "below"}
        Side of the box.
    text : str or None
        Label beside the bracket. If None, no label.
    kind : {"square", "curly"}
        Shape: a square bracket or a curly brace.
    outside : bool
        If True, the bracket sits at the outer edge of the whole table, in its
        margin, and still spans the selection; if False, at the edge of the
        selection.
    pad : float
        Space between the edge and the bracket, in points.
    depth : float
        Width of the bracket away from the cells, in points.
    labelpad : float
        Space between the bracket and its label, in points.
    textprops : dict or None
        Text properties of the label, as ``Text.set``.
    **props
        Line properties, as ``Line2D.set``.

    Returns
    -------
    LayerGroup
        The layer of the line, and the layer of the label if `text` is given.

    Raises
    ------
    TypeError
        If ``per`` is given.
    """
    _refuse_per("add_bracket", props)
    if side not in _SIDES:
        raise ValueError(f"side {side!r}: use one of {', '.join(map(repr, _SIDES))}")
    if kind not in _KINDS:
        raise ValueError(f"kind {kind!r}: use one of {', '.join(map(repr, _KINDS))}")
    ax = _axes(selection)
    dpi = _figure(selection).dpi_scale_trans
    edge = _table(selection).cells[:, :].transform if outside else selection.transform

    if kind == "square":
        xy = np.array([(0, pad), (0, pad + depth), (1, pad + depth), (1, pad)])
        curl = 0.0
    else:
        xy = _brace(pad, depth)
        curl = depth / 2
    line = Line2D(xy[:, 0], xy[:, 1])
    props.setdefault("color", "black")
    props.setdefault("linewidth", 0.8)
    props["transform"] = _SideTransform(side, selection.transform, edge, dpi, curl)
    _place(line, ax, props)
    layers = [Layer(selection, [line])]

    if text is not None:
        ha, va = {
            "right": ("left", "center"),
            "left": ("right", "center"),
            "above": ("center", "bottom"),
            "below": ("center", "top"),
        }[side]
        label_props = {"ha": ha, "va": va, **(textprops or {})}
        label_props["transform"] = _SideTransform(side, selection.transform, edge, dpi)
        label = Text(0.5, pad + depth + labelpad, text)
        _place(label, ax, label_props)
        layers.append(Layer(selection, [label]))
    group = LayerGroup(selection, layers)
    return group


_BADGE_ANCHORS = {
    # anchor in selection coordinates, outward direction
    "right": ((1.0, 0.5), (1, 0)),
    "left": ((0.0, 0.5), (-1, 0)),
    "above": ((0.5, 1.0), (0, 1)),
    "below": ((0.5, 0.0), (0, -1)),
}
_ALIGN_AWAY = {(1, 0): ("left", "center"), (-1, 0): ("right", "center")}
_ALIGN_AWAY |= {(0, 1): ("center", "bottom"), (0, -1): ("center", "top")}


def add_badge(
    selection: Selection,
    text: str,
    *,
    side: str = "right",
    offset: float = 2,
    per: str = "block",
    **props: Any,
) -> TextLayer | LayerGroup:
    """Write a small boxed text next to a selection, as a "new" or "rev." mark.

    Natural mode: switchable with ``per=``; one badge per block by default.

    Parameters
    ----------
    selection : Selection
        Cells to mark; the badge sits at the middle of one side of their box.
    text : str
        Text of the badge.
    side : {"right", "left", "above", "below"}
        Side of the box.
    offset : float
        Space between the side and the box of the badge, in points. If negative,
        the badge sits inside the cells, ``-offset`` points from the side.
    per : {"block", "cell", "box"}
        Badges to draw: one per rectangular block of adjacent selected cells, one
        per cell, or one on the box of the selection, gaps included, as in
        `shade`.
    **props
        Text properties, as ``Text.set``. ``bbox`` updates the box properties
        (``boxstyle``, ``facecolor``, ...).

    Returns
    -------
    TextLayer or LayerGroup
        The layer of the one badge, or a `LayerGroup` of one `TextLayer` per
        badge.
    """
    if side not in _SIDES:
        raise ValueError(f"side {side!r}: use one of {', '.join(map(repr, _SIDES))}")
    parts = _split(selection, per)
    if parts is not None:
        layers = [
            add_badge(part, text, side=side, offset=offset, per="box", **props)
            for part in parts
        ]
        return LayerGroup(selection, layers)
    xy, (nx, ny) = _BADGE_ANCHORS[side]
    inside = offset < 0
    ha, va = _ALIGN_AWAY[(-nx, -ny) if inside else (nx, ny)]
    box = {"boxstyle": "round,pad=0.3", "facecolor": "#4a7ab5", "edgecolor": "none"}
    props["bbox"] = box | props.get("bbox", {})
    props.setdefault("ha", ha)
    props.setdefault("va", va)
    props.setdefault("color", "white")
    props.setdefault("fontsize", "x-small")
    props.setdefault("fontweight", "bold")
    layer = TextLayer(selection, text, xy, **props)
    # the box reaches its pad beyond the text: move the text by it too
    label = cast("Text", layer.artist)
    patch = label.get_bbox_patch()
    boxpad = 0.0
    if patch is not None:
        boxpad = getattr(patch.get_boxstyle(), "pad", 0) * float(label.get_fontsize())
    distance = offset + boxpad if not inside else offset - boxpad
    shift = ScaledTranslation(
        nx * distance / 72, ny * distance / 72, _figure(selection).dpi_scale_trans
    )
    label.set_transform(selection.transform + shift)
    return layer
