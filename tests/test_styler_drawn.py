"""Draw a pandas Styler with `mtl.table`: fills, fonts, texts and hidden rows."""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import to_rgba

import mpltablelayers as mtl

matplotlib.use("Agg")
pytest.importorskip("jinja2", reason="pandas' Styler needs jinja2")

WHITE = (1.0, 1.0, 1.0, 1.0)


@pytest.fixture
def df():
    return pd.DataFrame(
        {"a": [1.234, -2.0, 3.0], "b": [4.0, 5.5, 6.0]}, index=["x", "y", "z"]
    )


@pytest.fixture
def ax():
    fig, ax = plt.subplots()
    yield ax
    plt.close(fig)


def cell(t, row, col):
    """Return the matplotlib cell at a drawn position."""
    return t.backend.cell(row, col)


def text(t, row, col):
    return cell(t, row, col).get_text()


# Drawn grid of a 3 x 2 frame: row 0 is the header, rows 1-3 the body;
# column 0 holds the row labels, columns 1-2 the data.


def test_background_colour_becomes_the_cell_fill(df, ax):
    styler = df.style.set_properties(
        subset=pd.IndexSlice["y", "b"], **{"background-color": "#ff0000"}
    )
    t = mtl.table(styler, ax=ax)
    assert cell(t, 2, 2).get_facecolor() == (1.0, 0.0, 0.0, 1.0)
    assert cell(t, 1, 2).get_facecolor() == WHITE
    assert cell(t, 2, 1).get_facecolor() == WHITE


def test_css_colour_name_and_rgba_fill(df, ax):
    styler = df.style.set_properties(
        subset=["a"], **{"background-color": "rgba(0, 0, 255, 0.5)"}
    ).set_properties(subset=["b"], **{"background-color": "lightgrey"})
    t = mtl.table(styler, ax=ax)
    # rgba alpha 0.5 is written as 0x80 = 128 / 255
    assert cell(t, 1, 1).get_facecolor() == (0.0, 0.0, 1.0, 128 / 255)
    # CSS lightgrey is #d3d3d3 = 211 / 255
    assert cell(t, 3, 2).get_facecolor() == (211 / 255,) * 3 + (1.0,)


def test_bold_italic_and_text_colour(df, ax):
    styler = df.style.map(
        lambda v: "font-weight: bold; color: red" if v < 0 else ""
    ).set_properties(subset=["b"], **{"font-style": "italic"})
    t = mtl.table(styler, ax=ax)
    assert text(t, 2, 1).get_fontweight() == "bold"
    assert to_rgba(text(t, 2, 1).get_color()) == (1.0, 0.0, 0.0, 1.0)
    assert text(t, 1, 1).get_fontweight() == "normal"
    assert to_rgba(text(t, 1, 1).get_color()) == (0.0, 0.0, 0.0, 1.0)
    assert [text(t, r, 2).get_fontstyle() for r in (1, 2, 3)] == ["italic"] * 3
    assert text(t, 1, 1).get_fontstyle() == "normal"


def test_relative_css_weight_is_drawn(df, ax):
    styler = df.style.set_properties(subset=["a"], **{"font-weight": "bolder"})
    t = mtl.table(styler, ax=ax)
    assert text(t, 1, 1).get_fontweight() == "bold"


def test_alignment(df, ax):
    styler = df.style.set_properties(subset=["a"], **{"text-align": "left"})
    t = mtl.table(styler, ax=ax)
    assert text(t, 1, 1).get_horizontalalignment() == "left"
    # the back end's default, cellLoc="right"
    assert text(t, 1, 2).get_horizontalalignment() == "right"


def test_alignment_moves_the_drawn_text(df, ax):
    styler = df.style.set_properties(subset=["a"], **{"text-align": "left"})
    t = mtl.table(styler, ax=ax)
    ax.figure.canvas.draw()
    box = cell(t, 1, 1).get_window_extent()
    x = text(t, 1, 1).get_position()[0]
    # matplotlib's Cell.PAD is 0.1: a left text starts a tenth into the cell
    assert x == pytest.approx(box.x0 + 0.1 * box.width)


def test_formatted_texts(df, ax):
    t = mtl.table(df.style.format("{:.1f}").format("{:+.2f}", subset=["b"]), ax=ax)
    assert [text(t, r, 1).get_text() for r in (1, 2, 3)] == ["1.2", "-2.0", "3.0"]
    assert [text(t, r, 2).get_text() for r in (1, 2, 3)] == ["+4.00", "+5.50", "+6.00"]
    # the values stay the data's
    assert t.loc["x", "a"].values == [1.234]


def test_without_format_values_are_drawn_as_text(df, ax):
    t = mtl.table(df.style, ax=ax)
    assert text(t, 1, 1).get_text() == "1.234"


def test_missing_value_with_na_rep(ax):
    data = pd.DataFrame({"a": [1.0, np.nan]}, index=["x", "y"])
    t = mtl.table(data.style.format("{:.1f}", na_rep="–"), ax=ax)
    assert [text(t, r, 1).get_text() for r in (1, 2)] == ["1.0", "–"]


def test_hidden_rows_and_columns_are_not_drawn(df, ax):
    t = mtl.table(df.style.hide(["y"]).hide(["a"], axis="columns"), ax=ax)
    assert t.spec.shape == (3, 2)
    assert [text(t, r, 0).get_text() for r in (1, 2)] == ["x", "z"]
    assert text(t, 0, 1).get_text() == "b"
    assert [text(t, r, 1).get_text() for r in (1, 2)] == ["4.0", "6.0"]


def test_style_after_a_hidden_row_lands_on_its_own_row(df, ax):
    styler = df.style.hide(["x"]).set_properties(
        subset=pd.IndexSlice["z", "a"], **{"background-color": "#00ff00"}
    )
    t = mtl.table(styler, ax=ax)
    # "z" is the second drawn body row after "x" is hidden
    assert cell(t, 2, 1).get_facecolor() == (0.0, 1.0, 0.0, 1.0)
    assert cell(t, 1, 1).get_facecolor() == WHITE


def test_header_and_label_styles(df, ax):
    styler = df.style.map_index(
        lambda v: "font-weight: bold" if v == "b" else "", axis="columns"
    ).map_index(lambda v: "background-color: #0000ff" if v == "z" else "")
    t = mtl.table(styler, ax=ax)
    assert text(t, 0, 2).get_fontweight() == "bold"
    assert text(t, 0, 1).get_fontweight() == "normal"
    assert cell(t, 3, 0).get_facecolor() == (0.0, 0.0, 1.0, 1.0)
    assert cell(t, 2, 0).get_facecolor() == WHITE


def test_style_below_an_empty_row_lands_on_its_own_row(ax):
    # ("_", None) without values is drawn as an empty row, not as a body row
    index = pd.MultiIndex.from_tuples([("a", None), ("_", None), ("b", None)])
    data = pd.DataFrame({"v": [1.0, np.nan, 2.0]}, index=index)
    styler = data.style.set_properties(
        subset=pd.IndexSlice[[("b", None)], :], **{"background-color": "#ff0000"}
    )
    t = mtl.table(styler, ax=ax)
    # drawn rows: header, a, empty, b
    assert t.spec.shape[0] == 4
    assert cell(t, 3, 1).get_facecolor() == (1.0, 0.0, 0.0, 1.0)
    assert cell(t, 2, 1).get_facecolor() == WHITE


def test_unknown_css_warns_once_per_property_at_the_callers_line(df, ax):
    styler = df.style.set_properties(
        **{"font-size": "8pt", "border": "1px solid black"}
    )
    with pytest.warns(UserWarning) as caught:
        mtl.table(styler, ax=ax)
    messages = sorted(str(w.message) for w in caught)
    assert messages == [
        "the Styler sets CSS that a table does not draw: border",
        "the Styler sets CSS that a table does not draw: font-size",
    ]
    assert {w.filename for w in caught} == {__file__}


def test_a_dataframe_is_drawn_without_styles(df, ax):
    t = mtl.table(df, ax=ax)
    assert cell(t, 1, 1).get_facecolor() == WHITE
    assert text(t, 1, 1).get_text() == "1.234"
