"""Draw a `HeaderStyle` and a `RowStyle` on a table.

Texts that fit one cell stay cell texts, so selections and the table's auto font
size reach them. Span texts, title texts, rules, boxes and lines are plain
matplotlib artists on a selection's ``transform``, so they follow the cells.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from matplotlib.artist import Artist
from matplotlib.axes import Axes
from matplotlib.lines import Line2D
from matplotlib.patches import ConnectionPatch, Rectangle
from matplotlib.text import Text
from matplotlib.transforms import Affine2DBase, ScaledTranslation, Transform

from . import _backend, _table
from ._backend import TABLE_ZORDER
from ._spec import Region, TableSpec
from .headers import BreakRule, HeaderLayout, HeaderStyle, expand
from .rows import RowLayout, RowStyle, _paths

#: Rules, boxes and lines sit above the cell edges and below the texts.
LINE_ZORDER = TABLE_ZORDER + 0.1
#: Gap at each end of a trimmed span rule, in em (booktabs' ``cmidrulekern``).
TRIM_EM = 0.5


@dataclass
class Parts:
    """What `prepare` worked out for `draw`.

    Attributes
    ----------
    body : pandas.DataFrame
        Data drawn in the body, without its empty rows.
    spec : TableSpec
        Structure of the drawn table.
    texts : list of list of str
        Text of each drawn cell.
    header : HeaderLayout
        Header levels and spans.
    rows : RowLayout
        Row labels, as drawn.
    header_style : HeaderStyle or None
        Style of the header; None for plain cells.
    row_style : RowStyle or None
        Style of the row labels; None for plain cells.
    paths : list of tuple
        Labels of each body row, down to its own, for the "columns" mode.
    """

    body: pd.DataFrame
    spec: TableSpec
    texts: list[list[str]]
    header: HeaderLayout
    rows: RowLayout
    header_style: HeaderStyle | None
    row_style: RowStyle | None
    paths: list[tuple[Any, ...]]


def prepare(
    data: pd.DataFrame,
    header: HeaderStyle | None = None,
    header_layout: HeaderLayout | None = None,
    rows: RowStyle | None = None,
    *,
    empty_cols: Sequence[int] = (),
    breaks: BreakRule | Sequence[BreakRule] | None = None,
) -> Parts:
    """Return the spec and the cell texts of a table with styles."""
    row_layout = RowLayout.from_frame(data)
    body = row_layout.data
    if header_layout is None:
        expander = None if header is None else expand.auto
        header_layout = HeaderLayout.from_columns(
            body.columns, expand=expander, breaks=breaks
        )
    paths = _row_paths(body.index)
    label_cols = 1
    if rows is not None and rows.mode == "columns":
        label_cols = max(len(p) for p in paths) if paths else 1
        row_layout = dataclasses.replace(row_layout, title_rows=[])
    if header is not None and header.space_below:
        empty = [0] * header.space_below + list(row_layout.empty_rows)
        row_layout = dataclasses.replace(row_layout, empty_rows=empty)
    spec = TableSpec.from_frame(
        body,
        header=header_layout,
        rows=row_layout,
        label_cols=label_cols,
        empty_cols=empty_cols,
    )
    parts = Parts(body, spec, [], header_layout, row_layout, header, rows, paths)
    if header is None and rows is None:
        parts.texts = _table._texts(spec, body, header_layout, row_layout)
    else:
        parts.texts = _texts(parts)
    return parts


def draw(t: _table.Table, parts: Parts) -> list[Artist]:
    """Draw the styles of `parts` on a table; return the artists added."""
    artists = []
    if parts.header_style is not None:
        artists += _draw_header(t, parts.header, parts.header_style)
    if parts.row_style is not None:
        artists += _draw_rows(t, parts)
    return artists


# --------------------------------------------------------------------------------------
# texts


def _row_paths(index: pd.Index) -> list[tuple[Any, ...]]:
    if isinstance(index, pd.MultiIndex):
        return _paths(index)
    return [(label,) for label in index]


def _texts(parts: Parts) -> list[list[str]]:
    spec, header, style = parts.spec, parts.header, parts.header_style
    if style is not None and style.span == "blank":
        header_texts = header.blanked()
    else:
        header_texts = [list(level) for level in header.texts]
        if style is not None:
            for span in header.spans:
                if span.width > 1:
                    for col in range(span.start_col, span.end_col + 1):
                        header_texts[span.level][col] = ""
    labels = _label_texts(parts)
    # without a row style, a title is the text of its first label cell, as in `table`
    titles = iter(text for _, text in sorted(parts.rows.title_rows, key=lambda t: t[0]))
    texts = []
    for row_track in spec.drawn_rows:
        title = ""
        if row_track.region is Region.TITLE and parts.row_style is None:
            title = next(titles)
        line = []
        for col_track in spec.drawn_cols:
            row, col = row_track.region, col_track.region
            text = ""
            if row is Region.HEADER and col is Region.BODY:
                text = header_texts[row_track.pos][col_track.pos]
            elif row is Region.TITLE and col is Region.LABEL and col_track.pos == 0:
                text = title
            elif row is Region.BODY and col is Region.LABEL:
                text = labels[row_track.pos][col_track.pos]
            elif row is Region.BODY and col is Region.BODY:
                value = parts.body.iat[row_track.pos, col_track.pos]
                text = "" if _table._is_missing(value) else str(value)
            line.append(text)
        texts.append(line)
    return texts


def _label_texts(parts: Parts) -> list[list[str]]:
    n_cols = parts.spec.n_label_cols
    style = parts.row_style
    if style is None or style.mode != "columns":
        return [[label] + [""] * (n_cols - 1) for label in parts.rows.labels]
    texts = [[""] * n_cols for _ in parts.paths]
    # an outer label stands once, in the first row of its run, as in a pivot table
    for level, first, _last, label in _runs(parts):
        texts[first][level] = label
    return texts


def _runs(parts: Parts) -> list[tuple[int, int, int, str]]:
    """Return the label runs of the "columns" mode: (level, first row, last row, text).

    On each level, adjacent rows with the same labels down to that level form one
    run; an empty row between them breaks it.
    """
    paths, breaks = parts.paths, set(parts.rows.empty_rows)
    runs = []
    for level in range(parts.spec.n_label_cols):
        start = None
        for r in range(len(paths) + 1):
            same = (
                start is not None
                and r < len(paths)
                and r not in breaks
                and len(paths[r]) > level
                and paths[r][: level + 1] == paths[start][: level + 1]
            )
            if same:
                continue
            if start is not None:
                runs.append((level, start, r - 1, str(paths[start][level])))
            start = r if r < len(paths) and len(paths[r]) > level else None
    return runs


# --------------------------------------------------------------------------------------
# header


def _draw_header(
    t: _table.Table, layout: HeaderLayout, style: HeaderStyle
) -> list[Artist]:
    spec, ax = t.spec, _backend.get_axes(t.artist)
    n_levels, (n_rows, n_cols) = spec.n_header, spec.shape
    artists: list[Artist] = []
    if n_levels == 0:
        return artists
    for row in range(n_levels):
        for col in range(n_cols):
            cell = t.backend.cell(row, col)
            cell.visible_edges = ""
            text = cell.get_text()
            # align_of is a plain str, which matplotlib checks; the stub wants a Literal
            text.set_horizontalalignment(style.align_of(row))  # ty: ignore[invalid-argument-type]
            if row in style.bold_levels:
                text.set_fontweight("bold")
            if style.pad is not None:
                cell.PAD = style.pad
    ref = t.backend.cell(n_levels - 1, n_cols - 1)

    for span in layout.spans:
        first, last = spec.drawn_col(span.start_col), spec.drawn_col(span.end_col)
        sel = t.cells[span.level, first : last + 1]
        if style.span == "spancell" and span.width > 1:
            artists.append(
                _span_text(
                    t,
                    span.label,
                    sel,
                    style.align_of(span.level),
                    bold=span.level in style.bold_levels,
                    pad=style.pad,
                )
            )
        if style.box_spans:
            box = Rectangle(
                (0, 0), 1, 1, transform=sel.transform, fill=False,
                linewidth=style.rule_width, zorder=LINE_ZORDER, clip_on=False,
                gid="mtl-header-box",
            )  # fmt: skip
            artists.append(ax.add_patch(box))
        if style.span_rules and span.width > 1 and span.level < n_levels - 1:
            artists.append(
                _span_rule(
                    ax, sel.transform, style, ref.get_fontsize(), "mtl-span-rule"
                )
            )

    full = slice(None)
    rules = [
        (style.top_rule, t.cells[0, full], 1, "mtl-top-rule"),
        (style.header_rule, t.cells[n_levels - 1, full], 0, "mtl-header-rule"),
        (style.bottom_rule, t.cells[n_rows - 1, full], 0, "mtl-bottom-rule"),
    ]
    for wanted, sel, y, gid in rules:
        if wanted:
            artists.append(_hline(ax, sel.transform, y, style.rule_width, gid))

    for row0, col in _vertical_lines(spec, layout, style):
        sel = t.cells[row0:n_levels, col]
        line = Line2D(
            [0, 0], [0, 1], transform=sel.transform, color="k",
            linewidth=style.rule_width, zorder=LINE_ZORDER, clip_on=False,
            gid="mtl-header-vline",
        )  # fmt: skip
        artists.append(ax.add_line(line))
    return artists


def _vertical_lines(
    spec: TableSpec, layout: HeaderLayout, style: HeaderStyle
) -> list[tuple[int, int]]:
    """Return (first header row, drawn column) of each line at a column's left."""
    if style.vertical_lines == "none":
        return []
    levels = [0] if style.vertical_lines == "groups" else range(layout.nlevels)
    lines = []
    for span in layout.spans:
        col = spec.drawn_col(span.start_col)
        if span.level in levels and col > 0:
            lines.append((span.level, col))
    return lines


def _hline(ax: Axes, transform: Transform, y: float, width: float, gid: str) -> Line2D:
    line = Line2D(
        [0, 1], [y, y], transform=transform, color="k", linewidth=width,
        solid_capstyle="butt", zorder=LINE_ZORDER, clip_on=False, gid=gid,
    )  # fmt: skip
    return ax.add_line(line)


def _span_rule(
    ax: Axes, transform: Transform, style: HeaderStyle, fontsize: float, gid: str
) -> Artist:
    if not style.trim_span_rules:
        return _hline(ax, transform, 0, style.rule_width, gid)
    trim = TRIM_EM * fontsize / 72  # inches
    dpi = _backend.get_figure(ax).dpi_scale_trans
    rule = ConnectionPatch(
        (0, 0), (1, 0),
        coordsA=transform + ScaledTranslation(trim, 0, dpi),
        coordsB=transform + ScaledTranslation(-trim, 0, dpi),
        arrowstyle="-", shrinkA=0, shrinkB=0, linewidth=style.rule_width,
        capstyle="butt", zorder=LINE_ZORDER, clip_on=False, gid=gid,
    )  # fmt: skip
    ax.add_artist(rule)
    return rule


def _span_text(
    t: _table.Table,
    label: str,
    sel,
    align: str,
    *,
    bold: bool = False,
    pad: float | None = None,
    props: dict[str, Any] | None = None,
    gid: str = "mtl-span-text",
) -> Text:
    """Draw a text over the cells of a selection, padded as a cell text.

    Left and right texts keep the padding of the first and last cell; the font
    size follows the table's cell texts.
    """
    rows, cols = sel.rows, sel.cols
    first = t.backend.cell(rows[0], cols[0])
    last = t.backend.cell(rows[0], cols[-1])
    if align == "left":
        pad_ = first.PAD if pad is None else pad
        anchor, x = t.cells[rows[0] : rows[-1] + 1, cols[0]], pad_
    elif align == "right":
        pad_ = last.PAD if pad is None else pad
        anchor, x = t.cells[rows[0] : rows[-1] + 1, cols[-1]], 1 - pad_
    else:
        anchor, x = sel, 0.5
    cell_text = first.get_text()
    text = Text(
        x, 0.5, label, transform=anchor.transform,
        # align is a plain str, which matplotlib checks; the stub wants a Literal
        horizontalalignment=align,  # ty: ignore[invalid-argument-type]
        verticalalignment="center",
        fontproperties=cell_text.get_fontproperties(), color=cell_text.get_color(),
        clip_on=False, gid=gid,
    )  # fmt: skip
    if bold:
        text.set_fontweight("bold")
    if props:
        text.update(props)
    _backend.get_axes(t.artist).add_artist(text)
    _follow_fontsize(t, text, first)
    return text


def _follow_fontsize(t: _table.Table, text: Text, cell) -> None:
    def sync() -> None:
        size = cell.get_fontsize()
        if text.get_fontsize() != size:
            text.set_fontsize(size)

    t.backend.on_layout(sync)


# --------------------------------------------------------------------------------------
# rows


class EmOffset(Affine2DBase):
    """Shift a text to the right by a length in em of its own font size.

    The shift is read at each draw, so it follows the font size and the dpi.
    """

    def __init__(self, text: Text, em: float) -> None:
        super().__init__()
        self._text = text
        self.em = em

    def get_matrix(self) -> np.ndarray:
        fig = self._text.get_figure(root=True)
        dpi = 72.0 if fig is None else fig.dpi
        # Text.get_fontsize returns points; the stub also allows a str
        dx = self.em * self._text.get_fontsize() / 72 * dpi  # ty: ignore[unsupported-operator]
        matrix = np.array([[1.0, 0.0, dx], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]])
        return matrix


def _draw_rows(t: _table.Table, parts: Parts) -> list[Artist]:
    spec, style, layout = parts.spec, parts.row_style, parts.rows
    assert style is not None
    artists: list[Artist] = []
    text_props, cell_props = _split_props(style.title_props)
    for r in range(len(parts.body)):
        row = spec.drawn_row(r)
        for k in range(spec.n_label_cols):
            text = t.backend.cell(row, k).get_text()
            text.set_horizontalalignment("left")
        if style.mode == "columns":
            continue
        text = t.backend.cell(row, 0).get_text()
        level = _level(parts, r)
        if level and style.indent:
            text.set_transform(EmOffset(text, level * style.indent))
        if style.parent_bold and layout.parents[r]:
            text.set_fontweight("bold")
        if style.mode == "titles" and len(parts.paths[r]) == 1 and layout.parents[r]:
            text.update(text_props)

    titles = [text for _, text in sorted(layout.title_rows, key=lambda t: t[0])]
    for row, label in zip(spec.title_rows(), titles, strict=True):
        sel = t.cells[row, :]
        for col in sel.cols:
            t.backend.cell(row, col).update(cell_props)
        artists.append(
            _span_text(t, label, sel, "left", props=text_props, gid="mtl-title-text")
        )

    if style.empty_row_height != 1.0:
        for row in spec.empty_rows():
            for col in range(spec.shape[1]):
                cell = t.backend.cell(row, col)
                cell.set_height(cell.get_height() * style.empty_row_height)

    if style.label_space:
        _widen_labels(t, style.label_space)
    return artists


def _level(parts: Parts, r: int) -> int:
    """Return the indent steps of a body row under the row style."""
    level = parts.rows.levels[r]
    path = parts.paths[r]
    assert parts.row_style is not None
    if parts.row_style.mode == "titles" and level and (path[0],) in parts.paths:
        level -= 1
    return level


def _widen_labels(t: _table.Table, em: float) -> None:
    """Add `em` to the width of the last label column, at the current axes size."""
    spec, ax = t.spec, _backend.get_axes(t.artist)
    if spec.n_label_cols == 0:
        return
    col = spec.n_label_cols - 1
    fig = _backend.get_figure(ax)
    width_in = ax.get_window_extent().width / fig.dpi
    for row in range(spec.shape[0]):
        cell = t.backend.cell(row, col)
        extra = em * cell.get_fontsize() / 72 / width_in
        cell.set_width(cell.get_width() + extra)


def _split_props(props: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Split properties into those of a text and those of a cell."""
    text = {k: v for k, v in props.items() if hasattr(Text, f"set_{k}")}
    cell = {k: v for k, v in props.items() if k not in text}
    return text, cell


__all__: Sequence[str] = []
