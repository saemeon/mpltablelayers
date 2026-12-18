"""Set properties on the cells of a selection: the cell, its text, its row and column.

`apply` is what `Selection.set` does. A text that spans several cells (a header
label over its columns, a title text) is a `SpanText`; it counts as the text of
every cell it covers, so a text property set on any of them reaches it.
"""

from __future__ import annotations

import warnings
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

from matplotlib import cbook
from matplotlib.patches import Patch
from matplotlib.text import Text
from matplotlib.transforms import ScaledTranslation

from . import _sizes
from ._backend import VPAD_EM, PlottableBackend, get_figure

if TYPE_CHECKING:
    from ._table import Table
    from .grid import Selection

#: Keys set on the cell's patch.
PATCH_KEYS = frozenset(
    {"facecolor", "edgecolor", "linewidth", "linestyle", "fill", "hatch", "antialiased"}
)
#: Keys set as attributes of the cell.
CELL_ATTRS = frozenset({"visible_edges", "pad"})
#: Keys that a plottable table cannot take: plottable places its own cells.
PLOTTABLE_REFUSED = frozenset(
    {"height", "width", "verticalalignment", "pad", "visible_edges"}
)


def split(
    props: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Split properties into those of the cell, its text and its rows and columns.

    matplotlib's aliases (``fc``, ``lw``, ``ha``, ``va``, ...) become full names.
    A key that a cell and a text both have (``color``, ``alpha``, ``visible``)
    goes to the text.

    Raises
    ------
    AttributeError
        If a key is neither a cell nor a text property.
    """
    props = cbook.normalize_kwargs(props, Patch)
    props = cbook.normalize_kwargs(props, Text)
    cell, text, row = {}, {}, {}
    for key, value in props.items():
        if key in PATCH_KEYS or key in CELL_ATTRS:
            cell[key] = value
        elif key in ("height", "width"):
            row[key] = value
        elif hasattr(Text, f"set_{key}"):
            text[key] = value
        else:
            msg = f"Selection.set() got an unexpected keyword argument {key!r}"
            raise AttributeError(msg)
    return cell, text, row


def apply(sel: Selection, props: dict[str, Any]) -> None:
    """Set `props` on every cell of `sel`; see `Selection.set`."""
    cell_props, text_props, row_props = split(props)
    if not sel.positions:
        return
    table = sel._bound()
    if isinstance(table.backend, PlottableBackend):
        _apply_plottable(table.backend, sel, cell_props, text_props, row_props)
        return
    if "fontsize" in text_props:
        _warn_auto_fontsize(table)
    attrs = {key: cell_props.pop(key) for key in CELL_ATTRS & cell_props.keys()}
    spans: dict[int, SpanText] = {}
    for row, col in sel.positions:
        cell = table.backend.cell(row, col)
        if cell_props:
            cell.set(**cell_props)
        if "visible_edges" in attrs:
            cell.visible_edges = attrs["visible_edges"]
        if "pad" in attrs:
            # our cells (_BackFill) read it; the Cell stub does not know it
            cast(Any, cell)._mtl_pad_em = attrs["pad"]
            cell.stale = True
        covering = table._span_texts.get((row, col), [])
        for span in covering:
            spans[id(span)] = span
        if text_props and not covering:
            cell.get_text().set(**text_props)
    if text_props:
        for span in spans.values():
            span.set(text_props)
    if row_props:
        sizes = _sizes.of(table)
        if "height" in row_props:
            for row in sel.rows:
                sizes.rows[row] = row_props["height"]
        if "width" in row_props:
            for col in sel.cols:
                sizes.cols[col] = row_props["width"]
        table.artist.stale = True


def _apply_plottable(
    backend: PlottableBackend,
    sel: Selection,
    cell_props: dict[str, Any],
    text_props: dict[str, Any],
    row_props: dict[str, Any],
) -> None:
    given = cell_props.keys() | text_props.keys() | row_props.keys()
    refused = sorted(PLOTTABLE_REFUSED & given)
    if refused:
        msg = (
            f"cannot set {', '.join(refused)} on a plottable table: plottable "
            "places its own cells; set this with plottable's ColumnDefinition"
        )
        raise NotImplementedError(msg)
    for row, col in sel.positions:
        cell = backend.cell(row, col)
        if cell_props:
            cell.rectangle_patch.set(**cell_props)
        text = getattr(cell, "text", None)
        if text_props and text is not None:
            text.set(**text_props)


def _warn_auto_fontsize(table: Table) -> None:
    if table._fontsize_warned or not getattr(table.artist, "_autoFontsize", False):
        return
    table._fontsize_warned = True
    msg = (
        "the table sizes its font automatically, which overwrites a cell's font "
        "size at each draw; pass fontsize= to mtl.table for a fixed size"
    )
    # apply <- Selection.set <- the caller
    warnings.warn(msg, UserWarning, stacklevel=4)


class SpanText:
    """A text over several cells that counts as the text of each of them.

    At each layout it takes the font size of its first cell (unless a font size
    was set on it) and places itself by its own alignment: left and right at the
    padding of the first and last cell, top and bottom `VPAD_EM` from the edge,
    as a cell text.

    Parameters
    ----------
    table : Table
        Table the text belongs to.
    text : matplotlib.text.Text
        The text artist, already in the axes.
    sel : Selection
        Cells the text covers.
    """

    def __init__(self, table: Table, text: Text, sel: Selection) -> None:
        self.text = text
        self.fontsize_set = False
        rows, cols = sel.rows, sel.cols
        backend = table.backend
        self._first = backend.cell(rows[0], cols[0])
        self._last = backend.cell(rows[0], cols[-1])
        block = slice(rows[0], rows[-1] + 1)
        self._anchors = {
            "left": table.cells[block, cols[0]],
            "right": table.cells[block, cols[-1]],
            "center": sel,
        }
        self._state: tuple | None = None
        for position in sel.positions:
            table._span_texts.setdefault(position, []).append(self)
        sizes = getattr(backend, "sizes", None)
        if sizes is not None and len(rows) == 1:
            # its lines count for the height of its row
            sizes.span_texts.setdefault(rows[0], []).append(text)
        backend.on_layout(self.update)
        self.update()

    def set(self, props: dict[str, Any]) -> None:
        """Set text properties and place the text again."""
        if "fontsize" in props:
            self.fontsize_set = True
        self.text.set(**props)
        self.update()

    def update(self) -> None:
        """Follow the first cell's font size and place the text by its alignment."""
        text = self.text
        if not self.fontsize_set:
            size = self._first.get_fontsize()
            if text.get_fontsize() != size:
                text.set_fontsize(size)
        ha, va = text.get_horizontalalignment(), text.get_verticalalignment()
        cell = {"left": self._first, "right": self._last}.get(ha)
        fig = get_figure(text)
        # the cell's padding in display units, as inches for the translation
        pad = _pad_px(cell) / fig.dpi if cell is not None else 0.0
        fontsize = text.get_fontsize()
        state = (ha, va, pad, fontsize)
        if state == self._state:
            return
        self._state = state
        x = {"left": 0.0, "right": 1.0}.get(ha, 0.5)
        dx = {"left": pad, "right": -pad}.get(ha, 0.0)
        y, sign = {"top": (1.0, -1), "bottom": (0.0, 1)}.get(va, (0.5, 0))
        transform = self._anchors.get(ha, self._anchors["center"]).transform
        # Text.get_fontsize returns points; the stub also allows a str
        dy = sign * VPAD_EM * fontsize / 72  # ty: ignore[unsupported-operator]
        if dx or dy:
            transform = transform + ScaledTranslation(dx, dy, fig.dpi_scale_trans)
        text.set_position((x, y))
        text.set_transform(transform)


def _pad_px(cell: Any) -> float:
    """Return a cell's horizontal text padding, in display units."""
    pad_px = getattr(cell, "_mtl_pad_px", None)
    if pad_px is not None:
        return pad_px()
    return cell.PAD * cell.get_window_extent().width


__all__: Sequence[str] = []
