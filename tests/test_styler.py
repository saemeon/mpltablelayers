"""Read a pandas Styler: cell styles, texts, hidden rows, decimals and markup."""

import ast
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import mpltablelayers.styler

pytest.importorskip("jinja2", reason="pandas' Styler needs jinja2")

CellStyle = mpltablelayers.styler.CellStyle
TURQUOISE = "#cae7ea"


@pytest.fixture
def df():
    return pd.DataFrame(
        [[1.0, 2.0, 3.0], [4.0, 5.26, np.nan], [7.0, 8.0, 9.0]],
        index=["a", "b", "c"],
        columns=["x", "y", "z"],
    )


def read(styler):
    """Return `read_styler` of a Styler that sets only CSS the reader reads."""
    return mpltablelayers.styler.read_styler(styler)


# pandas internals


def test_the_private_styler_parts_that_the_reader_uses_still_exist(df):
    styler = df.style.map(lambda v: "color: red").format(precision=1)
    styler._compute()
    assert styler.ctx[(0, 0)] == [("color", "red")]
    assert isinstance(styler.ctx_index, dict)
    assert isinstance(styler.ctx_columns, dict)
    assert styler._display_funcs[(0, 0)](1.0) == "1.0"
    relabelled = df.style.format_index(str.upper).format_index(
        str.upper, axis="columns"
    )
    assert relabelled._display_funcs_index[(0, 0)]("a") == "A"  # keyed (row, level)
    assert relabelled._display_funcs_columns[(0, 1)]("y") == "Y"  # (level, column)
    assert styler.hidden_rows == [] and styler.hidden_columns == []
    assert list(styler.hide_index_) == [False]
    assert list(styler.hide_columns_) == [False]


def test_the_reader_imports_only_pandas_and_the_standard_library():
    tree = ast.parse(Path(mpltablelayers.styler.__file__).read_text(encoding="utf-8"))
    names = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    names |= {
        node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
    }
    third_party = {n.split(".")[0] for n in names} - set(sys.stdlib_module_names)
    assert third_party == {"pandas"}


def test_is_styler_tells_a_styler_from_its_frame(df):
    assert mpltablelayers.styler.is_styler(df.style)
    assert not mpltablelayers.styler.is_styler(df)


# cell styles


def test_the_reader_gives_the_styles_by_cell_label_and_header(df):
    styled = read(
        df.style.apply(
            lambda _: np.where(df > 7, f"background-color: {TURQUOISE}", ""), axis=None
        )
        .map_index(lambda v: "font-weight: 500" if v == "b" else "", axis=0)
        .map_index(lambda v: "font-style: italic" if v == "y" else "", axis=1)
        .format(precision=1)
    )
    assert styled.cells == {
        (2, 1): CellStyle(background=TURQUOISE),  # 8 > 7
        (2, 2): CellStyle(background=TURQUOISE),  # 9 > 7
        (1, -1): CellStyle(weight="500"),
        (-1, 1): CellStyle(style="italic"),
    }
    assert styled.texts[(1, 1)] == "5.3"
    assert (1, 2) not in styled.texts  # a missing value stays empty without na_rep


def test_colour_names_and_rgb_become_hex_and_text_align_is_read(df):
    styled = read(
        df.style.set_properties(
            subset=["x"], color="rgb(255, 102, 0)", **{"text-align": "end"}
        ).set_properties(subset=["y"], **{"background-color": "White"})
    )
    assert styled.cells[(0, 0)] == CellStyle(color="#ff6600", align="right")
    assert styled.cells[(0, 1)] == CellStyle(background="#ffffff")


def test_the_reader_leaves_out_hidden_rows_and_columns(df):
    styled = read(
        df.style.map(lambda v: "font-weight: bold" if v == 9 else "")
        .hide(["a"])
        .hide(["x"], axis="columns")
    )
    assert list(styled.data.index) == ["b", "c"]
    assert list(styled.data.columns) == ["y", "z"]
    assert styled.cells == {(1, 1): CellStyle(weight="bold")}  # (c, z) is now (1, 1)


def test_css_the_reader_does_not_read_is_listed_and_warned(df):
    styler = df.style.bar().set_properties(
        **{"font-size": "8pt", "border": "1px solid", "text-align": "justify"}
    )
    with pytest.warns(UserWarning) as caught:
        styled = mpltablelayers.styler.read_styler(styler)
    # one warning per property, each naming it
    assert [str(w.message).split(": ", 1)[1] for w in caught] == list(styled.left_out)
    assert styled.left_out == (
        "background (gradient, e.g. Styler.bar)",
        "border",
        "font-size",
        "text-align: justify",
        "width",
    )
    assert styled.cells == {}


def test_labels_that_repeat_are_refused_with_the_reason():
    df = pd.DataFrame({"A": [1.0, 2.0, 3.0, 4.0]}, index=["G", "S", "G", "S"])
    with pytest.raises(ValueError, match=r"'G'.*unique.*pd.concat\(\{\"m/m\""):
        read(df.style.set_properties(**{"font-weight": "bold"}))


def test_labels_may_repeat_where_pandas_allows_it():
    df = pd.DataFrame({"A": [1.0, 2.0]}, index=["G", "G"])
    styled = read(df.style.format(precision=2).map_index(lambda v: "color: red"))
    assert styled.texts == {(0, 0): "1.00", (1, 0): "2.00"}
    red = CellStyle(color="#ff0000")
    assert styled.cells == {(0, -1): red, (1, -1): red}


@pytest.mark.parametrize("axis", ["index", "columns"])
def test_a_hidden_index_or_header_gives_empty_labels(df, axis):
    styler = df.style.map_index(lambda v: "font-weight: bold", axis=0).map_index(
        lambda v: "font-weight: bold", axis=1
    )
    styled = read(styler.hide(axis=axis))
    if axis == "index":
        assert list(styled.data.index) == ["", "", ""]
        assert {k for k in styled.cells if k[1] == -1} == set()
        assert {k for k in styled.cells if k[0] < 0} == {(-1, 0), (-1, 1), (-1, 2)}
    else:
        assert list(styled.data.columns) == ["", "", ""]
        assert {k for k in styled.cells if k[0] < 0} == set()
        assert {k for k in styled.cells if k[1] == -1} == {(0, -1), (1, -1), (2, -1)}


def test_hiding_some_levels_of_the_index_is_refused():
    df = pd.DataFrame([[1.0]], index=pd.MultiIndex.from_tuples([("a", "b")]))
    with pytest.raises(ValueError, match="hide all or none"):
        read(df.style.hide(axis="index", level=0))


def test_a_styled_label_counts_only_on_its_own_level():
    # "Goods" is level 0 of its sub-row too: only its own row gets the style
    index = pd.MultiIndex.from_tuples([("Goods", None), ("Goods", "Food")])
    df = pd.DataFrame({"A": [1.0, 2.0]}, index=index)
    styled = read(
        df.style.map_index(
            lambda v: "font-weight: bold" if v == "Goods" else "", level=0
        )
    )
    assert styled.cells == {(0, -1): CellStyle(weight="bold")}


def test_header_levels_count_upwards_from_the_body():
    columns = pd.MultiIndex.from_tuples([("2026", "Q1"), ("2026", "Q2")])
    df = pd.DataFrame([[1.0, 2.0]], index=["a"], columns=columns)
    styled = read(
        df.style.map_index(lambda v: "font-weight: bold", axis="columns", level=0)
    )
    assert styled.cells == {
        (-2, 0): CellStyle(weight="bold"),
        (-2, 1): CellStyle(weight="bold"),
    }


@pytest.mark.parametrize(
    ("weight", "bold"),
    [("bold", True), ("600", True), ("bolder", True), ("500", False), (None, False)],
)
def test_bold_means_semi_bold_or_heavier(weight, bold):
    assert CellStyle(weight=weight).bold is bold


# texts


def blocks() -> pd.DataFrame:
    """Return two blocks under short keys, as `pd.concat` builds them."""
    first = pd.DataFrame([[0.4], [1.1]], index=["CPI", "Core"], columns=["Q1"])
    second = pd.DataFrame([[1.5]], index=["GDP"], columns=["Q1"])
    return pd.concat({"dev": first, "act": second})


LONG = {"dev": "Inflation", "act": "Activity"}


@pytest.mark.parametrize(
    "look",
    [
        lambda s: s.format_index(LONG.get, level=0),  # None for the others: kept
        lambda s: s.relabel_index([(LONG[k0], k1) for k0, k1 in blocks().index]),
    ],
    ids=["format_index", "relabel_index"],
)
def test_the_data_has_the_label_texts_the_styler_shows(look):
    styled = read(look(blocks().style))
    assert list(styled.data.index) == [
        ("Inflation", "CPI"),
        ("Inflation", "Core"),
        ("Activity", "GDP"),
    ]


def test_the_shown_texts_keep_fillers_and_underscore_labels():
    index = pd.MultiIndex.from_tuples([("_a", "x", None), ("_a", "x", "y")])
    df = pd.DataFrame({"A": [1.0, 2.0]}, index=index)
    styled = read(df.style.format_index(str.upper))
    index = styled.data.index
    assert list(index.get_level_values(0)) == ["_a", "_a"]  # a marker stays
    assert list(index.get_level_values(1)) == ["X", "X"]
    assert pd.isna(index[0][2]) and index[1][2] == "Y"  # a filler stays


def test_format_index_on_the_header_gives_the_shown_texts():
    df = pd.DataFrame({"fc": [1.0], "ac": [2.0]}, index=["a"])
    styled = read(
        df.style.format_index({"fc": "Forecast", "ac": "Actual"}.get, axis="columns")
    )
    assert list(styled.data.columns) == ["Forecast", "Actual"]


def test_na_rep_stands_in_the_data(df):
    styled = read(df.style.format(precision=1, na_rep="n.a."))
    assert styled.texts[(1, 2)] == "n.a."
    assert styled.data.iloc[1, 2] == "n.a."
    assert styled.data.iloc[1, 1] == 5.26  # the other values stay


# alignment and rectangles


@pytest.mark.parametrize(
    ("subset", "expected"),
    [(None, ("left", False)), (["x"], (None, True))],
    ids=["all", "one column"],
)
def test_body_alignment(df, subset, expected):
    styled = read(df.style.set_properties(subset=subset, **{"text-align": "left"}))
    assert mpltablelayers.styler.body_alignment(styled) == expected


def test_body_alignment_without_text_align(df):
    assert mpltablelayers.styler.body_alignment(read(df.style)) == (None, False)


@pytest.mark.parametrize(
    ("cells", "shape", "expected"),
    [
        (  # a whole column, a column with one other cell, an empty column
            {
                **{(r, 2): "t" for r in range(4)},
                (0, 0): "g",
                (1, 0): "g",
                (2, 0): "w",
                (3, 0): "g",
            },
            (4, 3),
            {
                (0, 3, 2, 2, "t"),
                (0, 1, 0, 0, "g"),
                (2, 2, 0, 0, "w"),
                (3, 3, 0, 0, "g"),
            },
        ),
        ({(0, 0): "r", (0, 1): "r"}, (2, 2), {(0, 0, 0, 1, "r")}),  # a whole row
        ({(1, 0): "v", (1, 1): "v"}, (2, 3), {(1, 1, 0, 1, "v")}),  # equal runs
        (
            {(r, c): "a" for r in range(2) for c in range(2)},
            (2, 2),
            {(0, 1, 0, 1, "a")},
        ),
        ({(-1, 0): "h", (0, -1): "l"}, (1, 1), set()),  # header and labels: no body
    ],
)
def test_rectangles_group_equal_cells(cells, shape, expected):
    found = mpltablelayers.styler.rectangles(cells, shape)
    assert set(found) == expected
    assert len(found) == len(expected)


# colours


@pytest.mark.parametrize(
    ("css", "hex_color"),
    [
        ("White", "#ffffff"),
        ("rgb(202, 231, 234)", "#cae7ea"),
        ("rgba(255, 0, 0, 0.5)", "#ff000080"),
        ("rgb(300, 0, 0)", "#ff0000"),  # clipped to 255
        ("#cae7ea", "#cae7ea"),
        ("C0", "C0"),  # not CSS: as given
    ],
)
def test_css_colours_become_hex(css, hex_color):
    assert mpltablelayers.styler.css_color(css) == hex_color


# decimals


@pytest.mark.parametrize(
    ("value", "decimals"),
    [
        (1.0, 1),
        (2, 0),
        (0.125, 3),
        (1.23456789, 4),  # at most 4
        (1e-05, 4),
        (1e-03, 3),
        ("1.50", 2),
        ("−2.5", 1),  # a minus sign
        ("n.a.", None),
        (np.nan, None),
        (True, None),
    ],
)
def test_value_decimals(value, decimals):
    assert mpltablelayers.styler.value_decimals(value) == decimals


@pytest.mark.parametrize(
    ("text", "decimals"),
    [("1.50", 2), ("1'234.5", 1), ("12 %", 0), ("–", None), ("1,234", 0)],
)
def test_text_decimals(text, decimals):
    assert mpltablelayers.styler.text_decimals(text) == decimals


def test_cell_decimals_take_the_texts_of_format(df):
    styled = read(df.style.format(precision=2))
    found = mpltablelayers.styler.cell_decimals(styled.data, styled.texts)
    assert found == [[2, 2, 2], [2, 2, None], [2, 2, 2]]


def test_cell_decimals_of_whole_floats_are_as_drawn():
    data = pd.DataFrame([[1.0, 2.0], [1.5, 2]], dtype=object)
    assert mpltablelayers.styler.cell_decimals(data) == [[1, 1], [1, 0]]


# markup


MARKUP = [
    (
        "<strong>Core</strong> inflation",
        [("Core", True, False, None), (" inflation", False, False, None)],
    ),
    (
        r"$\mathbf{Core}$ inflation",
        [("Core", True, False, None), (" inflation", False, False, None)],
    ),
    (
        r"$\mathit{excl.}$ oil",
        [("excl.", False, True, None), (" oil", False, False, None)],
    ),
    (r"$\mathbfit{x}$", [("x", True, True, None)]),
    ("CPI<sup>a</sup>", [("CPI", False, False, None), ("a", False, False, "super")]),
    ("r<sub>t</sub>", [("r", False, False, None), ("t", False, False, "sub")]),
    (
        "oil<br/>products",
        [
            ("oil", False, False, None),
            ("\n", False, False, None),
            ("products", False, False, None),
        ],
    ),
    (r"\textbf{All}", [("All", True, False, None)]),
    (
        r"\textit{a} \emph{b}",
        [("a", False, True, None), (" ", False, False, None), ("b", False, True, None)],
    ),
    ("Row$_1$", [("Row", False, False, None), ("1", False, False, "sub")]),
    (
        r"x$^{\text{a}}$ y$_{\mathit{b}}$",
        [
            ("x", False, False, None),
            ("a", False, False, "super"),
            (" y", False, False, None),
            ("b", False, True, "sub"),
        ],
    ),
    (
        r"\textbf{a $^1$}",
        [("a ", True, False, None), ("1", True, False, "super")],
    ),
    ("<u>x</u>", [("<u>x</u>", False, False, None)]),  # unknown tags stay text
]


@pytest.mark.parametrize(("text", "expected"), MARKUP, ids=[t for t, _ in MARKUP])
def test_text_runs(text, expected):
    runs = mpltablelayers.styler.text_runs(text)
    assert [(r.text, r.bold, r.italic, r.script) for r in runs] == expected


@pytest.mark.parametrize(
    ("text", "drawn"),
    [
        ("<strong>Core</strong> inflation", r"$\mathbf{Core}$ inflation"),
        ("<strong>Core goods</strong> 50%", r"$\mathbf{Core\ goods}$ 50%"),
        ("<em>excl.</em> oil<br/>products", "$\\mathit{excl.}$ oil\nproducts"),
        ("<strong><em>x</em></strong>", r"$\mathbfit{x}$"),
        ("CPI<sup>1</sup>", "CPI$^{1}$"),
        ("no markup, 5 < 6", "no markup, 5 < 6"),
    ],
)
def test_html_markup_becomes_mathtext(text, drawn):
    assert mpltablelayers.styler.to_mathtext(text) == drawn


@pytest.mark.parametrize(
    ("text", "markup", "unknown"),
    [
        ("<strong>a</strong>", True, []),
        ("<U>a</U> <b>c</b> <br/>", True, ["b", "u"]),
        ("5 < 6 > 4", False, []),
        (r"$\mathbf{a}$", False, []),  # mathtext is no HTML markup
    ],
)
def test_has_markup_and_unknown_tags(text, markup, unknown):
    assert mpltablelayers.styler.has_markup(text) is markup
    assert mpltablelayers.styler.unknown_tags(text) == unknown
