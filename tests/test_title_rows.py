"""Title rows: the `Table.titles` selection, and their height, alignment and padding.

The figure is 4 x 3 in at 100 dpi with an axes that fills it, and the table fills
the axes, so axes coordinates times (400, 300) are pixels. The rows ("P",),
("P", "a"), ("Q", "b"), ("Q", "c") give the drawn rows header, P, a, title Q, b,
c; the title row is drawn row 3. Two columns: labels and values, each half the
width.

With the title row at 1.4 rows, the table is 5 + 1.4 = 6.4 rows high; one row is
height / 6.4. The title row's top is 3 rows below the top of the table.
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
TWO_TITLES = pd.DataFrame(
    {"v": [1.0, 2.0, 3.0]},
    index=pd.MultiIndex.from_tuples([("Q", "b"), ("R", "c"), ("R", "d")]),
)
# vertical pad of va="top": 0.25 em of 10 pt, in pixels at 100 dpi
VPAD = 0.25 * 10 / 72 * 100


@pytest.fixture(params=["matplotlib", "blume"])
def draw(request):
    if request.param == "blume":
        pytest.importorskip(
            "blume", reason="blume is not installed (uv sync --group doc)"
        )
    figures = []

    def _draw(data=DATA, rows=mtl.indented_rows):
        fig = plt.figure(figsize=(4, 3), dpi=100)
        ax = fig.add_axes((0, 0, 1, 1))
        ax.axis("off")
        t = mtl.table(
            data, ax=ax, rows=rows, bbox=(0, 0, 1, 1), fontsize=10, edges="open",
            backend=request.param,
        )  # fmt: skip
        equal_columns(t)  # hand-computed grid of equal columns
        fig.canvas.draw()
        figures.append(fig)
        return t, fig, ax

    yield _draw
    for fig in figures:
        plt.close(fig)


def _title(ax):
    (title,) = [a for a in ax.get_children() if a.get_gid() == "mtl-title-text"]
    return title


def _ink(fig, x0, y0, x1, y1):
    """Return (left, bottom, right, top) of the dark pixels in a display box."""
    fig.canvas.draw()
    img = np.asarray(fig.canvas.buffer_rgba())[..., :3].astype(int)
    height = img.shape[0]
    region = img[height - int(y1) : height - int(y0), int(x0) : int(x1)]
    rows, cols = np.nonzero(region.sum(axis=2) < 300)
    assert len(rows), "no ink in the box"
    return x0 + cols.min(), y1 - rows.max() - 1, x0 + cols.max() + 1, y1 - rows.min()


# --------------------------------------------------------------------------------------
# the selection


def test_titles_selects_every_cell_of_the_title_rows(draw):
    t, _, _ = draw(TWO_TITLES)
    # drawn rows: header, title Q, b, title R, c, d
    assert t.titles.positions == ((1, 0), (1, 1), (3, 0), (3, 1))
    assert t.titles.table is t


def test_titles_is_empty_without_title_rows(draw):
    t, _, _ = draw(pd.DataFrame({"v": [1, 2]}, index=["a", "b"]))
    assert len(t.titles) == 0
    assert t.titles.set(height=2.0) is not None


# --------------------------------------------------------------------------------------
# height, alignment and padding


def _check_top_left(t, fig, ax, pad):
    """Title flush left at `pad` em of 10 pt, top a pad below the row top."""
    title = _title(ax)
    for size in ((4, 3), (5, 4)):
        fig.set_size_inches(*size)
        fig.canvas.draw()
        width, height = 100 * size[0], 100 * size[1]
        row_h = height / 6.4
        top, bottom = height - 3 * row_h, height - 4.4 * row_h
        left = pad * 10 / 72 * 100
        cell = t.artist[3, 1]
        assert cell.get_height() * height == pytest.approx(1.4 * row_h)
        extent = title.get_window_extent(fig.canvas.get_renderer())
        assert extent.x0 == pytest.approx(left)
        assert extent.y1 == pytest.approx(top - VPAD)
        ink = _ink(fig, 1, bottom + 1, width / 2, top - 1)
        # the ink starts after the glyph's side bearing, about 2 px
        assert ink[0] == pytest.approx(left, abs=3)
        assert ink[3] == pytest.approx(top - VPAD, abs=2)


def test_titles_set_height_top_left_and_pad(draw):
    t, fig, ax = draw()
    t.titles.set(height=1.4, ha="left", va="top", pad=0.5)
    _check_top_left(t, fig, ax, pad=0.5)


def test_row_style_title_props_take_height_va_and_pad(draw):
    style = dataclasses.replace(
        mtl.indented_rows, title_props={"height": 1.4, "va": "top", "pad": 0.5}
    )
    t, fig, ax = draw(rows=style)
    _check_top_left(t, fig, ax, pad=0.5)


def test_titles_set_reaches_the_title_text_only(draw):
    t, _, ax = draw()
    t.titles.set(color="red")
    assert _title(ax).get_color() == "red"
    # the body rows keep their text colour
    assert t.artist[4, 0].get_text().get_color() != "red"
