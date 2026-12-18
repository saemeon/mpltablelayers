"""Footnote marks after cell texts, with the notes listed below the table.

A mark is an ``Annotation`` placed on the drawn extent of its cell's text, so it
follows the text's alignment, font size and position. Each table keeps one list
of notes, numbered in reading order of the marked cells.
"""

from __future__ import annotations

import weakref
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

from matplotlib.text import Annotation, Text

from . import _backend, layers
from .layers import Layer

if TYPE_CHECKING:
    from ._table import Table
    from .grid import Selection

__all__ = ["add_footnote"]

# a mark is this fraction of its cell's font size, as a superscript in LaTeX
_SIZE = 0.7
# space between a cell text and its mark, in points
_GAP = 1.0
# space above the note list, as add_note's default
_PAD = 4.0

_STYLES: dict[str, Sequence[str] | None] = {
    "numbers": None,
    "letters": "abcdefghijklmnopqrstuvwxyz",
    "symbols": "*†‡§¶‖",
}

Cell = tuple[int, int]


class _Mark(Annotation):
    """A mark at the top right of a cell text's drawn extent."""

    def __init__(self, label: str, target: Text, position: Cell, **props: Any):
        self._target = target
        self._follow_size = "fontsize" not in props and "size" not in props
        self.position = position
        props.setdefault("color", target.get_color())
        super().__init__(
            label,
            xy=(1, 1),
            xycoords=target,
            xytext=(_GAP, 0),
            textcoords="offset points",
            ha="left",
            va="top",
            annotation_clip=False,
            **props,
        )
        self.set_clip_on(False)

    def update_positions(self, renderer) -> None:
        # read at each draw: a font size set later on the cell, or matplotlib's
        # auto font size, changes the cell text after the mark was made
        if self._follow_size:
            size = _SIZE * float(self._target.get_fontsize())
            if size != self.get_fontsize():
                self.set_fontsize(size)
        super().update_positions(renderer)


class _Notes:
    """Footnotes of one table: the marks of each note and the note list."""

    def __init__(self, table: Table) -> None:
        self.table = table
        self.style: str | Sequence[str] = "numbers"
        # note text -> its layers, in the order the notes were first given
        self.layers: dict[str, list[_FootnoteLayer]] = {}
        self.artist = self._make_list()

    def _make_list(self) -> Text:
        # below the table, stacked with the notes of add_note in the order added
        layer = layers.TextLayer(
            self.table.cells[:, :],
            "",
            (0, 0),
            offset=(0, -_PAD),
            ha="left",
            va="top",
            fontsize="small",
        )
        layers._stack_below(self.table, layer.artist, _PAD)
        return cast("Text", layer.artist)

    def add(self, text: str, layer: _FootnoteLayer) -> None:
        self.layers.setdefault(text, []).append(layer)
        self.relabel()

    def drop(self, layer: _FootnoteLayer) -> None:
        for text, group in list(self.layers.items()):
            if layer in group:
                group.remove(layer)
            if not group:
                del self.layers[text]
        if self.layers:
            self.relabel()
        else:
            self.artist.remove()
            self.table._remove_artists([self.artist])
            del _REGISTRY[self.table]

    def relabel(self) -> None:
        def first(text: str) -> Cell:
            return min(m.position for layer in self.layers[text] for m in layer.marks)

        order = sorted(self.layers, key=first)
        labels = dict(zip(order, _labels(self.style, len(order)), strict=True))
        for text, group in self.layers.items():
            for layer in group:
                for mark in layer.marks:
                    mark.set_text(labels[text])
        lines = [f"{labels[text]} {text}" for text in order]
        self.artist.set_text("\n".join(lines))


_REGISTRY: weakref.WeakKeyDictionary[Table, _Notes] = weakref.WeakKeyDictionary()


def _labels(style: str | Sequence[str], n: int) -> list[str]:
    if isinstance(style, str):
        if style not in _STYLES:
            names = ", ".join(map(repr, _STYLES))
            msg = f"marks {style!r}: use one of {names} or a sequence of strings"
            raise ValueError(msg)
        sequence = _STYLES[style]
    else:
        sequence = list(style)
        if not sequence:
            raise ValueError("marks: give at least one mark")
    if sequence is None:
        return [str(i + 1) for i in range(n)]
    # used up: start again, doubled, then tripled (*, †, ..., **, ††, ...)
    k = len(sequence)
    labels = [sequence[i % k] * (i // k + 1) for i in range(n)]
    return labels


def _cell_text(table: Table, row: int, col: int) -> Text:
    cell = table.backend.cell(row, col)
    # matplotlib's and blume's cells give get_text; plottable's hold .text
    text = cell.get_text() if hasattr(cell, "get_text") else getattr(cell, "text", None)
    if not isinstance(text, Text):
        msg = f"cell ({row}, {col}) has no text artist to mark"
        raise TypeError(msg)
    return text


class _FootnoteLayer(Layer):
    """Marks of one footnote on a selection, one per cell."""

    def __init__(self, selection: Selection, marks: list[_Mark], notes: _Notes):
        self.marks = marks
        self._notes = notes
        super().__init__(selection, marks)

    @property
    def notes(self) -> Text:
        """The note list of the table, one ``Text`` shared by all footnotes."""
        return self._notes.artist

    def remove(self) -> None:
        """Remove the marks; drop the note if no mark uses it, and renumber."""
        super().remove()
        self._notes.drop(self)
        self.marks = []


def add_footnote(
    selection: Selection,
    text: str,
    *,
    marks: str | Sequence[str] | None = None,
    **props: Any,
) -> Layer:
    """Mark each cell of a selection and list the note below the table.

    Natural mode: per cell; one mark in each cell, no ``per=``.

    The mark sits right after the drawn cell text, as a superscript, so it
    follows the text's alignment, font size and position. Notes are numbered in
    reading order of their first marked cell (header first, then row by row),
    not in the order they were added. The same text on the same table reuses its
    mark. The note list sits below the table; it stacks with the notes of
    `add_note` below the table in the order they were added.

    Parameters
    ----------
    selection : Selection
        Cells to mark: body, header or row-label cells.
    text : str
        Text of the note.
    marks : {"numbers", "letters", "symbols"}, sequence of str or None
        Marks of the table's notes: 1, 2, 3; a, b, c; or \\*, †, ‡, §, ¶, ‖.
        Used-up marks repeat doubled (\\*\\*, ††). One style holds for all notes
        of a table; the last one given applies. If None, the current style
        (first: "numbers").
    **props
        Text properties of the marks, as ``Text.set``. Without a ``fontsize``
        a mark is 0.7 times its cell's font size, read at each draw.

    Returns
    -------
    Layer
        One mark per cell. Its ``notes`` attribute is the note list, a ``Text``
        shared by all footnotes of the table; ``remove`` drops the note when no
        mark uses it and numbers the others again.

    Notes
    -----
    A mark on a right-aligned text sits in the cell's padding, so the texts stay
    aligned; a long mark can reach past the cell edge.
    """
    table = selection._bound()
    notes = _REGISTRY.get(table)
    if marks is not None:
        _labels(marks, 0)  # fail before any artist is made
    if notes is None:
        notes = _REGISTRY[table] = _Notes(table)
    if marks is not None:
        notes.style = marks
    ax = _backend.get_axes(table.artist)
    made = []
    for row, col in selection._nonempty():
        mark = _Mark("", _cell_text(table, row, col), (row, col), **props)
        ax.add_artist(mark)
        made.append(mark)
    layer = _FootnoteLayer(selection, made, notes)
    notes.add(text, layer)
    return layer
