"""Read a pandas Styler (``df.style``): cell styles, formatted texts, markup in texts.

Pure: pandas and the standard library only, no matplotlib.
"""

from __future__ import annotations

import math
import numbers
import re
import warnings
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import pandas as pd

__all__ = [
    "CSS_COLORS",
    "CSS_PROPERTIES",
    "MARKUP_TAGS",
    "CellStyle",
    "StyledTable",
    "TextRun",
    "body_alignment",
    "cell_decimals",
    "css_color",
    "has_markup",
    "is_styler",
    "read_styler",
    "rectangles",
    "text_decimals",
    "text_runs",
    "to_mathtext",
    "unknown_tags",
    "value_decimals",
]

#: The CSS properties read from a Styler; another property is listed and warned about.
CSS_PROPERTIES = (
    "background-color",
    "background",
    "font-weight",
    "font-style",
    "color",
    "text-align",
)
_ALIGN = {
    "left": "left",
    "start": "left",
    "right": "right",
    "end": "right",
    "center": "center",
}

# CSS font weights of 600 and more (CSS Fonts 4: semi bold and heavier)
_BOLD = {
    "semibold",
    "demibold",
    "bold",
    "bolder",
    "heavy",
    "black",
    "600",
    "700",
    "800",
    "900",
}

_CSS_NAMES = (
    "aliceblue f0f8ff antiquewhite faebd7 aqua 00ffff aquamarine 7fffd4 "
    "azure f0ffff beige f5f5dc bisque ffe4c4 black 000000 blanchedalmond ffebcd "
    "blue 0000ff blueviolet 8a2be2 brown a52a2a burlywood deb887 cadetblue 5f9ea0 "
    "chartreuse 7fff00 chocolate d2691e coral ff7f50 cornflowerblue 6495ed "
    "cornsilk fff8dc crimson dc143c cyan 00ffff darkblue 00008b darkcyan 008b8b "
    "darkgoldenrod b8860b darkgray a9a9a9 darkgreen 006400 darkgrey a9a9a9 "
    "darkkhaki bdb76b darkmagenta 8b008b darkolivegreen 556b2f darkorange ff8c00 "
    "darkorchid 9932cc darkred 8b0000 darksalmon e9967a darkseagreen 8fbc8f "
    "darkslateblue 483d8b darkslategray 2f4f4f darkslategrey 2f4f4f "
    "darkturquoise 00ced1 darkviolet 9400d3 deeppink ff1493 deepskyblue 00bfff "
    "dimgray 696969 dimgrey 696969 dodgerblue 1e90ff firebrick b22222 "
    "floralwhite fffaf0 forestgreen 228b22 fuchsia ff00ff gainsboro dcdcdc "
    "ghostwhite f8f8ff gold ffd700 goldenrod daa520 gray 808080 green 008000 "
    "greenyellow adff2f grey 808080 honeydew f0fff0 hotpink ff69b4 "
    "indianred cd5c5c indigo 4b0082 ivory fffff0 khaki f0e68c lavender e6e6fa "
    "lavenderblush fff0f5 lawngreen 7cfc00 lemonchiffon fffacd lightblue add8e6 "
    "lightcoral f08080 lightcyan e0ffff lightgoldenrodyellow fafad2 "
    "lightgray d3d3d3 lightgreen 90ee90 lightgrey d3d3d3 lightpink ffb6c1 "
    "lightsalmon ffa07a lightseagreen 20b2aa lightskyblue 87cefa "
    "lightslategray 778899 lightslategrey 778899 lightsteelblue b0c4de "
    "lightyellow ffffe0 lime 00ff00 limegreen 32cd32 linen faf0e6 magenta ff00ff "
    "maroon 800000 mediumaquamarine 66cdaa mediumblue 0000cd mediumorchid ba55d3 "
    "mediumpurple 9370db mediumseagreen 3cb371 mediumslateblue 7b68ee "
    "mediumspringgreen 00fa9a mediumturquoise 48d1cc mediumvioletred c71585 "
    "midnightblue 191970 mintcream f5fffa mistyrose ffe4e1 moccasin ffe4b5 "
    "navajowhite ffdead navy 000080 oldlace fdf5e6 olive 808000 olivedrab 6b8e23 "
    "orange ffa500 orangered ff4500 orchid da70d6 palegoldenrod eee8aa "
    "palegreen 98fb98 paleturquoise afeeee palevioletred db7093 papayawhip ffefd5 "
    "peachpuff ffdab9 peru cd853f pink ffc0cb plum dda0dd powderblue b0e0e6 "
    "purple 800080 rebeccapurple 663399 red ff0000 rosybrown bc8f8f "
    "royalblue 4169e1 saddlebrown 8b4513 salmon fa8072 sandybrown f4a460 "
    "seagreen 2e8b57 seashell fff5ee sienna a0522d silver c0c0c0 skyblue 87ceeb "
    "slateblue 6a5acd slategray 708090 slategrey 708090 snow fffafa "
    "springgreen 00ff7f steelblue 4682b4 tan d2b48c teal 008080 thistle d8bfd8 "
    "tomato ff6347 turquoise 40e0d0 violet ee82ee wheat f5deb3 white ffffff "
    "whitesmoke f5f5f5 yellow ffff00 yellowgreen 9acd32"
)
_CSS_PAIRS = _CSS_NAMES.split()
#: The 148 colour names of CSS Color 4, lower case -> hex, e.g. "white" -> "#ffffff".
CSS_COLORS: dict[str, str] = {
    name: f"#{value}"
    for name, value in zip(_CSS_PAIRS[::2], _CSS_PAIRS[1::2], strict=True)
}


def css_color(value: str) -> str:
    """Return a CSS colour name or ``rgb(...)`` / ``rgba(...)`` as hex.

    Other values, e.g. hex or a matplotlib colour name, are returned as given.
    ``rgba(0, 0, 0, 0.5)`` gives ``"#00000080"``.

    Parameters
    ----------
    value : str
        Colour as written in CSS.

    Returns
    -------
    str
        Hex colour, or `value` unchanged.
    """
    text = value.strip().lower()
    if text in CSS_COLORS:
        return CSS_COLORS[text]
    match = re.fullmatch(
        r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*([\d.]+)\s*)?\)", text
    )
    if match is None:
        return value
    red, green, blue = (min(int(v), 255) for v in match.group(1, 2, 3))
    alpha = (
        ""
        if match.group(4) is None
        else f"{round(min(float(match.group(4)), 1.0) * 255):02x}"
    )
    result = f"#{red:02x}{green:02x}{blue:02x}{alpha}"
    return result


@dataclass(frozen=True)
class CellStyle:
    """Style of one cell, as a Styler gives it in CSS.

    Parameters
    ----------
    background : str or None
        Background colour, hex for a CSS colour name or ``rgb(...)``, else as written.
    weight : str or None
        Font weight, e.g. "bold" or "500".
    style : str or None
        Font style, e.g. "italic".
    color : str or None
        Text colour, as `background`.
    align : {"left", "right", "center"} or None
        Horizontal alignment of the text.
    """

    background: str | None = None
    weight: str | None = None
    style: str | None = None
    color: str | None = None
    align: str | None = None

    @property
    def bold(self) -> bool:
        """Whether the weight is semi bold (600) or heavier."""
        return self.weight in _BOLD

    @property
    def italic(self) -> bool:
        """Whether the style is italic or oblique."""
        return self.style in ("italic", "oblique")


@dataclass(frozen=True)
class StyledTable:
    """Data of a Styler with the style of its cells and its formatted texts.

    Parameters
    ----------
    data : pandas.DataFrame
        Data without hidden rows and columns, with the label texts the Styler shows.
    cells : dict
        Style of each styled cell, by (row, column) from 0. The column of the row
        labels is -1; the header rows count from -1 (next to the body) upwards.
    texts : dict
        Text of each body cell that the Styler formats, by (row, column).
    left_out : tuple of str
        The CSS that `read_styler` does not read, e.g. "font-size" or "background
        (gradient, e.g. Styler.bar)". The table is drawn without it.
    """

    data: pd.DataFrame
    cells: dict[tuple[int, int], CellStyle]
    texts: dict[tuple[int, int], str]
    left_out: tuple[str, ...] = ()


def is_styler(obj: Any) -> bool:
    """Return whether `obj` is a pandas Styler.

    The check does not import the Styler, which needs jinja2.

    Parameters
    ----------
    obj : object
        Any object.

    Returns
    -------
    bool
        True if `obj` is a ``pandas.io.formats.style.Styler``.
    """
    return type(obj).__name__ == "Styler" and type(obj).__module__.startswith("pandas.")


def _style(declarations: list[tuple[str, str]], left_out: set[str]) -> CellStyle | None:
    """Return the style of CSS declarations, or None if they set nothing.

    Adds each declaration that it does not read to `left_out`.
    """
    values: dict[str, str] = {}
    for name, value in declarations:
        name, value = name.strip().lower(), str(value).strip()
        if name not in CSS_PROPERTIES:
            left_out.add(name)
        elif name.startswith("background") and "gradient(" in value.lower():
            left_out.add("background (gradient, e.g. Styler.bar)")
        elif name == "text-align" and value.lower() not in _ALIGN:
            left_out.add(f"text-align: {value}")
        elif value:
            key = {"background-color": "background", "text-align": "align"}.get(
                name, name.replace("font-", "")
            )
            values[key] = value
    if not values:
        return None
    style = CellStyle(
        background=css_color(values["background"]) if "background" in values else None,
        weight=values.get("weight", "").lower() or None,
        style=values.get("style", "").lower() or None,
        color=css_color(values["color"]) if "color" in values else None,
        align=_ALIGN[values["align"].lower()] if "align" in values else None,
    )
    return style


def body_alignment(styled: StyledTable) -> tuple[str | None, bool]:
    """Return the alignment of the body cells if all share it, and whether they differ.

    Parameters
    ----------
    styled : StyledTable
        Result of `read_styler`.

    Returns
    -------
    align : {"left", "right", "center"} or None
        Alignment of all body cells, or None if they share none.
    differ : bool
        True if the Styler aligns only some body cells, or cells differently.
    """
    shape = styled.data.shape
    aligns = [
        styled.cells.get((r, c), CellStyle()).align
        for r in range(shape[0])
        for c in range(shape[1])
    ]
    found = set(aligns)
    if found == {None}:
        return None, False
    if len(found) == 1:
        return aligns[0], False
    return None, True


def read_styler(styler: Any) -> StyledTable:
    """Read the data, the cell styles and the formatted texts of a pandas Styler.

    Reads the CSS that the Styler computes (`apply`, `map`, `set_properties`,
    `map_index`, `highlight_*`), the texts of `format`, the rows and columns of `hide`,
    and the label texts of `format_index` and `relabel_index`. The label keys keep their
    structure (fillers, "_" labels, titles); a function that returns None keeps the
    label. ``hide(axis="index")`` or ``hide(axis="columns")`` gives a table without row
    labels or without a header: its labels become empty texts. Labels may repeat where
    pandas allows it (`format`, `hide`, `map_index`).

    Uses the Styler's private `_compute`, `ctx`, `ctx_index`, `ctx_columns`,
    `_display_funcs`, `_display_funcs_index` and `_display_funcs_columns`; a test
    guards them.

    Parameters
    ----------
    styler : pandas.io.formats.style.Styler
        Styler of a DataFrame, e.g. ``df.style.map(...)``.

    Returns
    -------
    StyledTable
        Data without hidden rows and columns, cell styles and texts.

    Raises
    ------
    ValueError
        If the Styler hides some levels of the index or header but not all, or sets cell
        styles on labels that repeat.

    Warns
    -----
    UserWarning
        If the Styler sets CSS that a table does not read (listed in
        `StyledTable.left_out`), e.g. ``font-size`` or the gradient of ``Styler.bar``.
    """
    df: pd.DataFrame = styler.data
    # in a row MultiIndex, a row's label is its last level that is no filler
    own_level = (
        [_own_level(key) for key in df.index]
        if isinstance(df.index, pd.MultiIndex)
        else None
    )
    no_labels, no_header = all(styler.hide_index_), all(styler.hide_columns_)
    if (any(styler.hide_index_) and not no_labels) or (
        any(styler.hide_columns_) and not no_header
    ):
        msg = (
            "a Styler that hides some levels of the index or header: not supported; "
            "hide all or none"
        )
        raise ValueError(msg)
    try:
        styler._compute()
    except KeyError as error:
        # pandas: cell styles need unique keys; format, hide and map_index do not
        if df.index.is_unique and df.columns.is_unique:
            raise
        repeated = [
            *df.index[df.index.duplicated()],
            *df.columns[df.columns.duplicated()],
        ]
        msg = (
            f"labels that repeat, e.g. {repeated[0]!r}: pandas' Styler sets cell "
            "styles (map, apply, set_properties) only on unique keys; give each "
            "repeated block a first level of its own, e.g. "
            'pd.concat({"m/m": block, "y/y": block}), which draws "m/m" as a title '
            'above its rows; a first label starting with "_", e.g. "_m/m", is not drawn'
        )
        raise ValueError(msg) from error
    hidden_rows, hidden_columns = set(styler.hidden_rows), set(styler.hidden_columns)
    rows = [r for r in range(df.shape[0]) if r not in hidden_rows]
    columns = [c for c in range(df.shape[1]) if c not in hidden_columns]
    new_row = {r: i for i, r in enumerate(rows)}
    new_column = {c: j for j, c in enumerate(columns)}
    levels = df.columns.nlevels

    cells: dict[tuple[int, int], CellStyle] = {}
    left_out: set[str] = set()
    for (r, c), declarations in styler.ctx.items():
        if (
            r in new_row
            and c in new_column
            and (style := _style(declarations, left_out))
        ):
            cells[(new_row[r], new_column[c])] = style
    for (r, level), declarations in styler.ctx_index.items():
        if own_level is not None and level != own_level[r]:
            continue  # the label of a parent or a title, repeated in this row's key
        if r in new_row and (style := _style(declarations, left_out)):
            cells[(new_row[r], -1)] = style
    for (level, c), declarations in styler.ctx_columns.items():
        if c in new_column and (style := _style(declarations, left_out)):
            cells[(level - levels, new_column[c])] = style

    texts: dict[tuple[int, int], str] = {}
    for (r, c), formatter in styler._display_funcs.items():
        if r in new_row and c in new_column:
            value = df.iloc[r, c]
            text = str(formatter(value))
            # without na_rep, a missing value stays empty
            if not (pd.isna(value) and text == "nan"):
                texts[(new_row[r], new_column[c])] = text
    data = df.iloc[rows, columns]
    # a text for a missing value (`format(na_rep=...)`) stands in the cell,
    # as a text in the data does
    missing = {k: text for k, text in texts.items() if pd.isna(data.iloc[k])}
    if missing:
        data = data.astype(object)
        for (r, c), text in missing.items():
            data.iloc[r, c] = text
    data = data.set_axis(_shown(df.index, styler._display_funcs_index, rows), axis=0)
    data = data.set_axis(
        _shown(df.columns, styler._display_funcs_columns, columns, header=True), axis=1
    )
    if no_labels:  # a table without row labels
        data = data.set_axis([""] * len(rows), axis=0)
        cells = {k: s for k, s in cells.items() if k[1] != -1}
    if no_header:  # a table without a header
        data = data.set_axis([""] * len(columns), axis=1)
        cells = {k: s for k, s in cells.items() if k[0] >= 0}
    styled = StyledTable(
        data=data, cells=cells, texts=texts, left_out=tuple(sorted(left_out))
    )
    if styled.left_out:
        names = ", ".join(styled.left_out)
        msg = f"the Styler sets CSS that a table does not draw: {names}"
        warnings.warn(msg, UserWarning, stacklevel=2)
    return styled


def rectangles(
    cells: Mapping[tuple[int, int], Any], shape: tuple[int, int]
) -> list[tuple[int, int, int, int, Any]]:
    """Group body cells of equal value into rectangles.

    Whole columns first, then whole rows, then runs down each column; neighbouring
    columns with the same runs are joined. Cells with a negative row or column, or the
    value None, are left out.

    Parameters
    ----------
    cells : mapping
        Value by (row, column), from 0.
    shape : (int, int)
        Number of rows and columns of the body.

    Returns
    -------
    list of tuple
        (first row, last row, first column, last column, value) of each rectangle.
    """
    n_rows, n_columns = shape
    grid = {
        (r, c): v for (r, c), v in cells.items() if r >= 0 and c >= 0 and v is not None
    }
    done: set[tuple[int, int]] = set()
    found: list[tuple[int, int, int, int, Any]] = []

    def whole(keys: list[tuple[int, int]]) -> Any:
        values = {grid.get(k) for k in keys}
        return (
            values.pop()
            if len(values) == 1 and None not in values and all(k in grid for k in keys)
            else None
        )

    def join(spans: list[tuple[int, Any]], make) -> None:
        start = 0
        while start < len(spans):
            end = start
            while (
                end + 1 < len(spans)
                and spans[end + 1][0] == spans[end][0] + 1
                and spans[end + 1][1] == spans[start][1]
            ):
                end += 1
            found.append(make(spans[start][0], spans[end][0], spans[start][1]))
            start = end + 1

    if n_rows:
        full_columns = [
            (c, v)
            for c in range(n_columns)
            if (v := whole([(r, c) for r in range(n_rows)])) is not None
        ]
        join(full_columns, lambda c0, c1, v: (0, n_rows - 1, c0, c1, v))
        done |= {(r, c) for c, _ in full_columns for r in range(n_rows)}
    if n_columns:
        full_rows = [
            (r, v)
            for r in range(n_rows)
            if (v := whole([(r, c) for c in range(n_columns)])) is not None
            and any((r, c) not in done for c in range(n_columns))
        ]
        join(full_rows, lambda r0, r1, v: (r0, r1, 0, n_columns - 1, v))
        done |= {(r, c) for r, _ in full_rows for c in range(n_columns)}

    runs: dict[int, list[tuple[int, int, Any]]] = {}
    for c in range(n_columns):
        r = 0
        while r < n_rows:
            v = grid.get((r, c))
            if v is None or (r, c) in done:
                r += 1
                continue
            end = r
            while (
                end + 1 < n_rows
                and grid.get((end + 1, c)) == v
                and (end + 1, c) not in done
            ):
                end += 1
            runs.setdefault(c, []).append((r, end, v))
            r = end + 1
    while runs:
        c = min(runs)
        r0, r1, v = runs[c].pop(0)
        c1 = c
        while (r0, r1, v) in runs.get(c1 + 1, []):
            runs[c1 + 1].remove((r0, r1, v))
            c1 += 1
        found.append((r0, r1, c, c1, v))
        runs = {k: rs for k, rs in runs.items() if rs}
    return found


def value_decimals(value: Any) -> int | None:
    """Return the decimals of a value as ``str`` draws it, at most 4.

    ``1.0`` gives 1, ``2`` gives 0, ``0.125`` gives 3.

    Parameters
    ----------
    value : object
        Value of a cell: a number or a text.

    Returns
    -------
    int or None
        Number of decimals, or None if the value is no number.
    """
    if isinstance(value, numbers.Number) and not isinstance(value, bool):
        if pd.isna(value):
            return None
        if isinstance(value, numbers.Integral):
            return 0
    else:
        try:
            float(str(value).replace("−", "-"))
        except ValueError:
            return None
    text = str(value).strip().lower()
    if "e" in text or "." not in text:  # 1e-05 or an integer
        v = float(text.replace("−", "-"))
        return next(
            (n for n in range(5) if math.isclose(v, round(v, n), abs_tol=1e-9)), 4
        )
    return min(len(text.split(".")[1]), 4)


def cell_decimals(
    data: pd.DataFrame, texts: Mapping[tuple[int, int], str] | None = None
) -> list[list[int | None]]:
    """Return the decimals of each cell as drawn: of its text, else of its value.

    Parameters
    ----------
    data : pandas.DataFrame
        Values of the body.
    texts : mapping, optional
        Texts of ``Styler.format`` by (row, column), from 0 (`StyledTable.texts`).

    Returns
    -------
    list of list
        Decimals (int or None) by row, then column; None for a cell without a number.
    """
    texts = texts or {}
    grid = [
        [
            text_decimals(texts[(r, c)])
            if (r, c) in texts and value_decimals(x) is not None
            else value_decimals(x)
            for c, x in enumerate(row)
        ]
        for r, row in enumerate(data.itertuples(index=False))
    ]
    return grid


def text_decimals(text: str) -> int | None:
    """Return the decimals of the first number in a text.

    ``"1.50"`` gives 2; thousands separators (``'``, ``,``, ``’``, space) are allowed.

    Parameters
    ----------
    text : str
        Text of a cell.

    Returns
    -------
    int or None
        Number of decimals, or None if the text holds no number.
    """
    match = re.search(r"\d(?:[\d',’ ]*\d)?(?:\.(\d+))?", text)
    if match is None:
        return None
    return len(match.group(1) or "")


def _shown(
    index: pd.Index,
    funcs: Mapping[tuple[int, int], Any],
    positions: list[int],
    *,
    header: bool = False,
) -> pd.Index:
    """Return the labels at `positions` with the texts the Styler shows.

    The texts come from `format_index` and `relabel_index`.

    Fillers and "_" labels stay: they give the structure. A text that is None, or not a
    text, keeps the label. The Styler keys the functions of the header by (level,
    column), those of the index by (row, level).
    """
    nested = isinstance(index, pd.MultiIndex)
    keys = []
    for r in positions:
        key = index[r] if nested else (index[r],)
        shown = []
        for level, value in enumerate(key):
            text = (
                funcs[(level, r) if header else (r, level)](value)
                if not (_is_filler(value) or _is_marker(value))
                else None
            )
            shown.append(text if isinstance(text, str) else value)
        keys.append(tuple(shown) if nested else shown[0])
    result = (
        pd.MultiIndex.from_tuples(keys, names=index.names)
        if nested
        else pd.Index(keys, name=index.name)
    )
    return result


def _is_filler(value: Any) -> bool:
    """Return whether a level of a MultiIndex key is empty: None, NaN or ""."""
    return (
        value is None
        or (isinstance(value, float) and math.isnan(value))
        or (isinstance(value, str) and value == "")
    )


def _own_level(key: Any) -> int:
    """Return the level of a MultiIndex key that holds its own label.

    It is the last level that is no filler.
    """
    return max(
        (level for level, value in enumerate(key) if not _is_filler(value)), default=0
    )


def _is_marker(value: Any) -> bool:
    """Return whether a label only makes a key unique: a text that starts with "_"."""
    return isinstance(value, str) and value.startswith("_")


# markup inside texts

#: HTML tags read inside a text: bold, italic, superscript, subscript, line break.
MARKUP_TAGS = ("strong", "em", "sup", "sub", "br")

# private characters that stand for markup while a text is split into runs
_MARKS = {
    "bold": ("\ue004", "\ue005"),
    "italic": ("\ue006", "\ue007"),
    "super": ("\ue000", "\ue001"),
    "sub": ("\ue002", "\ue003"),
}
_TAG = re.compile(r"<\s*(/?)\s*([a-zA-Z]+)\s*/?\s*>")


@dataclass(frozen=True)
class TextRun:
    """Piece of a text in one style.

    Parameters
    ----------
    text : str
        Text of the piece; a line break is a run of its own.
    bold, italic : bool
        If True, the piece is bold (italic).
    script : {"super", "sub"} or None
        Superscript or subscript.
    """

    text: str
    bold: bool = False
    italic: bool = False
    script: str | None = None


def _wrap(kind: str, text: str) -> str:
    return _MARKS[kind][0] + text + _MARKS[kind][1]


def _math(math: str) -> str:
    """Return the markup of matplotlib's math (between $) as private marks."""
    math = re.sub(
        r"\\mathbfit\{([^{}]*)\}",
        lambda m: _wrap("bold", _wrap("italic", m.group(1))),
        math,
    )
    math = re.sub(r"\\mathbf\{([^{}]*)\}", lambda m: _wrap("bold", m.group(1)), math)
    math = re.sub(r"\\mathit\{([^{}]*)\}", lambda m: _wrap("italic", m.group(1)), math)
    math = re.sub(r"\\(?:math[a-z]+|text|operatorname)\{([^{}]*)\}", r"\1", math)
    math = re.sub(
        r"\^(?:\{([^{}]*)\}|(\S))",
        lambda m: _wrap("super", m.group(1) or m.group(2)),
        math,
    )
    math = re.sub(
        r"_(?:\{([^{}]*)\}|(\S))",
        lambda m: _wrap("sub", m.group(1) or m.group(2)),
        math,
    )
    math = re.sub(r"\\([ %&#_$])", r"\1", math)
    return math


def unknown_tags(text: str) -> list[str]:
    """Return the HTML tags of a text that are not in `MARKUP_TAGS`.

    ``"<u>x</u>"`` gives ``["u"]``.

    Parameters
    ----------
    text : str
        Label, header text or title.

    Returns
    -------
    list of str
        Tag names, lower case, sorted, each once.
    """
    found = sorted(
        {
            m.group(2).lower()
            for m in _TAG.finditer(str(text))
            if m.group(2).lower() not in MARKUP_TAGS
        }
    )
    return found


def has_markup(text: str) -> bool:
    """Return whether a text holds a tag of `MARKUP_TAGS`, e.g. ``<strong>``.

    Parameters
    ----------
    text : str
        Label, header text or title.

    Returns
    -------
    bool
        True if the text holds such a tag.
    """
    return any(m.group(2).lower() in MARKUP_TAGS for m in _TAG.finditer(str(text)))


def text_runs(text: str) -> tuple[TextRun, ...]:
    r"""Return a text as runs of one style each.

    Reads matplotlib's form (``$\mathbf{Core}$``, ``$\mathit{excl.}$``,
    ``$\mathbfit{x}$``, ``$^1$``, ``$x_{t}$``), LaTeX's (``\textbf{...}``,
    ``\textit{...}``, ``\emph{...}``) and the HTML tags of `MARKUP_TAGS` (``<strong>``,
    ``<em>``, ``<sup>``, ``<sub>``, ``<br/>``). Other tags stay text (`unknown_tags`).

    Parameters
    ----------
    text : str
        Label, header text or title.

    Returns
    -------
    tuple of TextRun
        Runs in the order of the text.
    """
    text = str(text)

    def tag(m: re.Match) -> str:
        closing, name = m.group(1), m.group(2).lower()
        kinds = {"strong": "bold", "em": "italic", "sup": "super", "sub": "sub"}
        if name == "br":
            return "\n"
        if name in kinds:
            return _MARKS[kinds[name]][1 if closing else 0]
        return m.group(0)

    text = _TAG.sub(tag, text)
    text = re.sub(r"\$([^$]*)\$", lambda m: _math(m.group(1)), text)
    text = re.sub(r"\\textbf\{([^{}]*)\}", lambda m: _wrap("bold", m.group(1)), text)
    text = re.sub(
        r"\\(?:textit|emph)\{([^{}]*)\}", lambda m: _wrap("italic", m.group(1)), text
    )
    marks = {
        mark: (kind, 1 - 2 * i)
        for kind, pair in _MARKS.items()
        for i, mark in enumerate(pair)
    }
    style = dict.fromkeys(_MARKS, 0)
    runs: list[TextRun] = []
    for piece in re.split(f"([{''.join(marks)}]|\n)", text):
        if piece in marks:
            kind, step = marks[piece]
            style[kind] += step
        elif piece:
            script = (
                "super" if style["super"] > 0 else "sub" if style["sub"] > 0 else None
            )
            runs.append(
                TextRun(
                    piece,
                    bold=style["bold"] > 0,
                    italic=style["italic"] > 0,
                    script=script,
                )
            )
    return tuple(runs)


def to_mathtext(text: str) -> str:
    r"""Return a text with HTML markup in matplotlib's mathtext form.

    ``"<strong>Core</strong> inflation"`` gives ``"$\mathbf{Core}$ inflation"``. A text
    without a tag of `MARKUP_TAGS` is returned as it is.

    Parameters
    ----------
    text : str
        Label, header text or title.

    Returns
    -------
    str
        Text for a matplotlib ``Text``.
    """
    if not has_markup(text):
        return text
    parts = []
    for run in text_runs(text):
        if not (run.bold or run.italic or run.script) or run.text == "\n":
            parts.append(run.text)
            continue
        math = re.sub(r"([ %&#_$])", r"\\\1", run.text)
        font = (
            "mathbfit"
            if run.bold and run.italic
            else "mathbf"
            if run.bold
            else "mathit"
            if run.italic
            else None
        )
        if font is not None:
            math = f"\\{font}{{{math}}}"
        if run.script is not None:
            math = ("^" if run.script == "super" else "_") + "{" + math + "}"
        parts.append(f"${math}$")
    result = "".join(parts)
    return result
