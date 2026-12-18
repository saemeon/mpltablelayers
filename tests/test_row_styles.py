"""Row styles drawn on a table: indent, parents, title rows and label columns.

The figure is 4 x 3 in at 100 dpi and the axes fills it, so axes coordinates times
(400, 300) are pixels. The rows ("P",), ("P", "a"), ("Q", "b"), ("Q", "c") give the
layout: P a parent, a one step in, Q a title row above b and c.
"""

import dataclasses

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import mpltablelayers as mtl
from tests.sizing import equal_columns

matplotlib.use("Agg")

INDEX = pd.MultiIndex.from_tuples([("P", None), ("P", "a"), ("Q", "b"), ("Q", "c")])
DATA = pd.DataFrame({"v": [1.0, 2.0, 3.0, 4.0]}, index=INDEX)
# 10 pt in pixels at 100 dpi
EM = 10 / 72 * 100


@pytest.fixture
def draw():
    figures = []

    def _draw(style, data=DATA, **kwargs):
        fig = plt.figure(figsize=(4, 3), dpi=100)
        ax = fig.add_axes((0, 0, 1, 1))
        ax.axis("off")
        t = mtl.table(data, ax=ax, rows=style, bbox=(0, 0, 1, 1), fontsize=10, **kwargs)
        equal_columns(t)  # hand-computed grid of equal columns
        fig.canvas.draw()
        figures.append(fig)
        return t, fig, ax

    yield _draw
    for fig in figures:
        plt.close(fig)


def _by_gid(ax, gid):
    return [a for a in ax.get_children() if a.get_gid() == gid]


def _text_px(text):
    return text.get_transform().transform(text.get_position())


def _label(t, label):
    return t.labels[label].one()


def test_indent_shifts_each_level_by_em(draw):
    # drawn rows: header, P, a, title Q, b, c: 6 rows of 50 px; 2 columns of 200 px
    t, _, _ = draw(mtl.indented_rows)
    p = t.artist[1, 0].get_text()
    a = t.artist[2, 0].get_text()
    b = t.artist[4, 0].get_text()
    assert [p.get_text(), a.get_text(), b.get_text()] == ["P", "a", "b"]
    # a label cell pads its text by 0.5 em
    np.testing.assert_allclose(_text_px(p), [0.5 * EM, 225])
    np.testing.assert_allclose(_text_px(a), [0.5 * EM + EM, 175])
    np.testing.assert_allclose(_text_px(b), [0.5 * EM, 75])
    assert a.get_horizontalalignment() == "left"


def test_indent_in_em_follows_the_font_size(draw):
    t, fig, _ = draw(dataclasses.replace(mtl.indented_rows, indent=2.0))
    t.artist.set_fontsize(5)
    fig.canvas.draw()
    a = t.artist[2, 0].get_text()
    # pad 0.5 em and indent 2 em, both of 5 pt
    np.testing.assert_allclose(_text_px(a)[0], 2.5 * 5 / 72 * 100)


def test_title_row_is_a_text_over_the_full_width(draw):
    t, _, ax = draw(mtl.indented_rows)
    assert [r for r in range(6) if t.artist[r, 0].get_text().get_text() == "Q"] == []
    (title,) = _by_gid(ax, "mtl-title-text")
    assert title.get_text() == "Q"
    # title row is drawn row 3: 100-150 px
    np.testing.assert_allclose(_text_px(title), [0.5 * EM, 125])


def test_title_props_go_to_text_and_cells(draw):
    style = dataclasses.replace(
        mtl.title_rows, title_props={"fontweight": "bold", "facecolor": "0.9"}
    )
    t, _, ax = draw(style)
    (title,) = _by_gid(ax, "mtl-title-text")
    assert title.get_fontweight() == "bold"
    assert t.artist[3, 1].get_facecolor() == pytest.approx((0.9, 0.9, 0.9, 1))


def test_titles_mode_does_not_indent_below_a_first_level_row(draw):
    t, _, _ = draw(mtl.title_rows)
    p = t.artist[1, 0].get_text()
    a = t.artist[2, 0].get_text()
    np.testing.assert_allclose(_text_px(a)[0], 0.5 * EM)
    assert p.get_fontweight() == "bold"
    assert a.get_fontweight() == "normal"


def test_parent_bold(draw):
    t, _, _ = draw(dataclasses.replace(mtl.indented_rows, parent_bold=True))
    weights = [t.artist[r, 0].get_text().get_fontweight() for r in (1, 2, 4, 5)]
    assert weights == ["bold", "normal", "normal", "normal"]


def test_columns_mode_draws_outer_labels_once_in_the_first_row(draw):
    # no title row: drawn rows header, P, a, b, c; P's run is P and a, Q's b and c
    t, _, ax = draw(mtl.label_columns)
    assert t.spec.n_label_cols == 2
    texts = [[t.artist[r, c].get_text().get_text() for c in (0, 1)] for r in range(5)]
    assert texts == [["", ""], ["P", ""], ["", "a"], ["Q", "b"], ["", "c"]]
    # 3 columns of 400/3 px, 5 rows of 60 px: Q in drawn row 3 (60-120 px)
    q = t.artist[3, 0].get_text()
    np.testing.assert_allclose(_text_px(q), [0.5 * EM, 90])
    assert q.get_horizontalalignment() == "left"


def test_columns_mode_breaks_a_run_at_an_empty_row(draw):
    index = pd.MultiIndex.from_tuples([("P", "a"), ("_", None), ("P", "b")])
    data = pd.DataFrame({"v": [1.0, None, 2.0]}, index=index)
    t, _, _ = draw(mtl.label_columns, data=data)
    rows = [t.spec.drawn_row(0), t.spec.drawn_row(1)]
    texts = [[t.artist[r, c].get_text().get_text() for c in (0, 1)] for r in rows]
    assert texts == [["P", "a"], ["P", "b"]]


def test_empty_row_height(draw):
    index = pd.MultiIndex.from_tuples([("x", None), ("_", None), ("y", None)])
    data = pd.DataFrame({"v": [1.0, None, 2.0]}, index=index)
    style = dataclasses.replace(mtl.indented_rows, empty_row_height=0.5)
    t, _, _ = draw(style, data=data)
    (empty,) = t.spec.empty_rows()
    body = t.spec.drawn_row(0)
    ratio = t.artist[empty, 1].get_height() / t.artist[body, 1].get_height()
    assert ratio == pytest.approx(0.5)


def test_label_space_widens_the_label_column_by_em(draw):
    plain, fig1, _ = draw(mtl.indented_rows)
    wide, fig2, _ = draw(dataclasses.replace(mtl.indented_rows, label_space=3.0))
    # the label columns fit their texts; 3 em of 10 pt at 100 dpi is 41.67 px
    for t in (plain, wide):
        t.backend.sizes.label_cols = (0,)
        t.artist.figure.canvas.draw()
    width = [t.artist[1, 0].get_window_extent().width for t in (plain, wide)]
    assert width[1] - width[0] == pytest.approx(3 * 10 / 72 * 100)


def test_label_text_follows_a_resize(draw):
    t, fig, _ = draw(mtl.indented_rows)
    fig.set_size_inches(8, 3)
    fig.canvas.draw()
    a = t.artist[2, 0].get_text()
    # the pad is in em, so it does not grow with the column
    np.testing.assert_allclose(_text_px(a), [0.5 * EM + EM, 175])


def test_flat_index_draws_plain_labels(draw):
    data = pd.DataFrame({"v": [1, 2]}, index=["x", "y"])
    t, _, ax = draw(mtl.indented_rows, data=data)
    assert [t.artist[r, 0].get_text().get_text() for r in (1, 2)] == ["x", "y"]
    assert _by_gid(ax, "mtl-title-text") == []
