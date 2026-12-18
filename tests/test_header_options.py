"""Header style options: row height, vertical alignment, edge width, lines.

Positions are checked on rendered pixels: 4 x 3 in at 100 dpi, so the table fills
400 x 300 px. Image rows count from the top; window y from the bottom.
"""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import mpltablelayers as mtl
from tests.sizing import equal_columns

matplotlib.use("agg")

COLUMNS = pd.MultiIndex.from_tuples([("A", "x"), ("A", "y"), ("B", "z")])
DATA = pd.DataFrame([[1, 2, 3], [4, 5, 6]], index=["r1", "r2"], columns=COLUMNS)


@pytest.fixture
def draw():
    figures = []

    def _draw(style, data=DATA, **kwargs):
        fig = plt.figure(figsize=(4, 3), dpi=100)
        ax = fig.add_axes((0, 0, 1, 1))
        ax.axis("off")
        kwargs.setdefault("fontsize", 10)
        t = mtl.table(data, ax=ax, header=style, bbox=(0, 0, 1, 1), **kwargs)
        equal_columns(t)  # hand-computed grid of equal columns
        fig.canvas.draw()
        figures.append(fig)
        return t, fig, ax

    yield _draw
    for fig in figures:
        plt.close(fig)


def _pixels(fig):
    """Return the darkness (0 white, 1 black) of each pixel, rows from the top."""
    fig.canvas.draw()
    rgb = np.asarray(fig.canvas.buffer_rgba())[:, :, :3] / 255
    return 1 - rgb.mean(axis=2)


def _dark_rows(dark, x0, x1, y0, y1):
    """Return the window y of the pixel rows with ink in a window box."""
    height = dark.shape[0]
    box = dark[height - y1 : height - y0, x0:x1]
    rows = np.nonzero(box.max(axis=1) > 0.3)[0]
    return height - y1 + rows, height


def _ink_y(dark, x0, x1, y0, y1):
    """Return the lowest and highest window y with ink in a window box."""
    rows, height = _dark_rows(dark, x0, x1, y0, y1)
    return height - rows.max() - 1, height - rows.min() - 1


def _vlines(ax):
    return [a for a in ax.get_children() if a.get_gid() == "mtl-header-vline"]


def _ends(line):
    xy = line.get_transform().transform(np.column_stack(line.get_data()))
    return tuple(float(v) for v in np.round(xy.ravel(), 6))


# --------------------------------------------------------------------------------------
# row height and vertical alignment through Selection.set


@pytest.mark.parametrize("span", ["spancell", "blank"])
def test_header_rows_are_taller_and_texts_sit_at_the_bottom(draw, span):
    t, fig, _ = draw(mtl.HeaderStyle(span=span, header_rule=False))
    t.header[:].set(height=1.4, va="bottom")
    # 2 header rows of 1.4 and 2 body rows of 1: 300 / 4.8 = 62.5 px per row
    row, head = 62.5, 87.5
    dark = _pixels(fig)
    # header row 1 spans y 125-212.5, row 0 spans y 212.5-300; 0.25 em = 3.47 px
    pad = 0.25 * 10 / 72 * 100
    low, high = _ink_y(dark, 105, 395, int(2 * row) + 1, int(2 * row + head) - 1)
    assert low == pytest.approx(2 * row + pad, abs=2)
    assert high < 2 * row + head / 2
    # "A" and "B" have no descender: their ink starts up to 0.25 em higher
    low, high = _ink_y(dark, 105, 395, int(2 * row + head) + 1, 299)
    assert 2 * row + head + pad - 1 <= low <= 2 * row + head + 2 * pad + 1
    assert high < 2 * row + 1.5 * head
    # the body rows keep their height: their texts stay centred
    low, high = _ink_y(dark, 105, 395, int(row) + 1, int(2 * row) - 1)
    assert (low + high) / 2 == pytest.approx(1.5 * row, abs=2)


def test_header_height_and_alignment_follow_a_resize(draw):
    t, fig, _ = draw(mtl.plain_header)
    t.header[:].set(height=1.4, va="bottom")
    fig.set_size_inches(6, 4)
    # 400 / 4.8 = 83.33 px per body row, 116.67 per header row
    row, head = 400 / 4.8, 1.4 * 400 / 4.8
    pad = 0.25 * 10 / 72 * 100
    dark = _pixels(fig)
    low, _ = _ink_y(dark, 155, 595, int(2 * row) + 2, int(2 * row + head) - 2)
    assert low == pytest.approx(2 * row + pad, abs=2)
    # the header rule follows the taller rows: at the bottom of header row 1
    rows, height = _dark_rows(dark, 5, 140, int(2 * row) - 3, int(2 * row) + 3)
    assert rows.size > 0
    assert (height - rows.mean() - 1) == pytest.approx(2 * row, abs=1.5)


# --------------------------------------------------------------------------------------
# edge width through Selection.set


def _edge_width_px(dark, x, y):
    """Return the ink across the vertical line through window (x, y), in px."""
    height = dark.shape[0]
    line = dark[height - y, x - 10 : x + 10]
    return float(line.sum())


def test_linewidth_sets_the_drawn_edge_width(draw):
    t, fig, _ = draw(None, data=DATA.droplevel(0, axis=1))
    before = _edge_width_px(_pixels(fig), 200, 50)
    t.cells[:, :].set(linewidth=3)
    after = _edge_width_px(_pixels(fig), 200, 50)
    # matplotlib's default cell edge is 1 pt (1.4 px); 3 pt is 4.2 px
    assert before == pytest.approx(1.4, abs=0.5)
    assert after == pytest.approx(4.2, abs=0.8)


# --------------------------------------------------------------------------------------
# vertical lines


def _period_data():
    columns = [*pd.period_range("2024Q4", periods=3, freq="Q"), "Weights"]
    data = pd.DataFrame([[1.0] * 4], index=["CPI"], columns=columns)
    layout = mtl.HeaderLayout.from_columns(
        data.columns,
        expand=mtl.expand_periods(),
        breaks=[mtl.breaks_empty_labels, mtl.breaks_frequency],
    )
    return data, layout


@pytest.mark.parametrize("value", ["groups", "all"])
@pytest.mark.parametrize("span", ["spancell", "blank"])
def test_vertical_lines_are_drawn_once_per_column(draw, value, span):
    style = mtl.HeaderStyle(span=span, vertical_lines=value, header_rule=False)
    t, fig, ax = draw(style)
    xs = [_ends(line)[0] for line in _vlines(ax)]
    assert len(xs) == len(set(xs))
    # pixels: the line left of A is as dark in level 1 as in level 0
    t.cells[:, :].set(visible=False)
    dark = _pixels(fig)
    height = dark.shape[0]
    upper = dark[height - 262, 95:105].max()
    lower = dark[height - 187, 95:105].max()
    assert upper > 0.3
    assert lower == pytest.approx(upper, abs=0.02)


def test_labels_draws_a_line_left_of_each_label(draw):
    data, layout = _period_data()
    style = mtl.HeaderStyle(span="blank", vertical_lines="labels", header_rule=False)
    t, fig, ax = draw(style, data=data, header_layout=layout)
    # 5 columns of 80 px, 3 rows of 100 px; header rows 100-300 px
    # row 0: "", 2024, 2025, "", Weights; row 1: "", Q4, Q1, Q2, ""
    lines = sorted(_ends(v) for v in _vlines(ax))
    assert lines == [
        (80, 100, 80, 300),
        (160, 100, 160, 300),
        (240, 100, 240, 200),
        (320, 200, 320, 300),
    ]
    t.cells[:, :].set(visible=False)
    dark = _pixels(fig)
    height = dark.shape[0]

    def ink(x, y):
        return dark[height - y, x - 4 : x + 4].max() > 0.3

    # no line left of the blank repeat of 2025, none through the cell under Weights
    assert [ink(240, 250), ink(240, 150)] == [False, True]
    assert [ink(320, 250), ink(320, 150)] == [True, False]
    assert [ink(80, 250), ink(80, 150), ink(160, 250), ink(160, 150)] == [True] * 4


def test_labels_follows_a_resize(draw):
    data, layout = _period_data()
    style = mtl.HeaderStyle(span="blank", vertical_lines="labels", header_rule=False)
    t, fig, ax = draw(style, data=data, header_layout=layout)
    t.cells[:, :].set(visible=False)
    fig.set_size_inches(6, 4)
    # 5 columns of 120 px, 3 rows of 133.3 px
    dark = _pixels(fig)
    height = dark.shape[0]

    def ink(x, y):
        return dark[height - y, x - 4 : x + 4].max() > 0.3

    assert [ink(480, 333), ink(480, 200)] == [True, False]
    assert [ink(360, 333), ink(360, 200)] == [False, True]


def test_labels_with_spancell_skips_empty_labels(draw):
    data, layout = _period_data()
    style = mtl.HeaderStyle(vertical_lines="labels", header_rule=False)
    t, fig, ax = draw(style, data=data, header_layout=layout)
    lines = sorted(_ends(v) for v in _vlines(ax))
    # 2025 spans Q1 and Q2 as one cell: no line at 240 in row 0
    assert lines == [
        (80, 100, 80, 300),
        (160, 100, 160, 300),
        (240, 100, 240, 200),
        (320, 200, 320, 300),
    ]
    t.cells[:, :].set(visible=False)
    dark = _pixels(fig)
    height = dark.shape[0]

    def ink(x, y):
        return dark[height - y, x - 4 : x + 4].max() > 0.3

    assert [ink(240, 250), ink(240, 150)] == [False, True]
    assert [ink(320, 250), ink(320, 150)] == [True, False]
    assert [ink(80, 250), ink(80, 150), ink(160, 250), ink(160, 150)] == [True] * 4
