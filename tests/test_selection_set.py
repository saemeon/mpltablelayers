"""Selection.set: cell, text and row-height properties on any selection.

Figures are 4 x 3 in at 100 dpi with an axes that fills the figure, and tables
fill the axes (``bbox=(0, 0, 1, 1)``), so axes coordinates times (400, 300) are
pixels. The vertical pad of ``va="top"``/``"bottom"`` is 0.25 em of the text's
font size: 0.25 * fontsize / 72 * 100 px.
"""

import warnings

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import to_rgba

import mpltablelayers as mtl
from tests.sizing import equal_columns

matplotlib.use("Agg")

COLUMNS = pd.MultiIndex.from_tuples([("A", "x"), ("A", "y"), ("B", "z")])
HEADED = pd.DataFrame([[1, 2, 3], [4, 5, 6]], index=["r1", "r2"], columns=COLUMNS)
ROW_INDEX = pd.MultiIndex.from_tuples([("P", None), ("P", "a"), ("Q", "b"), ("Q", "c")])
ROWS = pd.DataFrame({"v": [1.0, 2.0, 3.0, 4.0]}, index=ROW_INDEX)
PLAIN = pd.DataFrame({"c": [1, 2]}, index=["r1", "r2"])


def _pad(fontsize):
    return 0.25 * fontsize / 72 * 100


@pytest.fixture
def draw():
    figures = []

    def _draw(data, **kwargs):
        fig = plt.figure(figsize=(4, 3), dpi=100)
        ax = fig.add_axes((0, 0, 1, 1))
        ax.axis("off")
        kwargs.setdefault("bbox", (0, 0, 1, 1))
        t = mtl.table(data, ax=ax, **kwargs)
        equal_columns(t)  # hand-computed grid of equal columns
        fig.canvas.draw()
        figures.append(fig)
        return t, fig, ax

    yield _draw
    for fig in figures:
        plt.close(fig)


def _extent(text, fig):
    return text.get_window_extent(fig.canvas.get_renderer())


def _ink(fig, x0, y0, x1, y1, dark=True):
    """Return (left, bottom, right, top) of the inked pixels in a display box.

    Display coordinates count from the bottom; the image rows from the top.
    Ink is dark pixels, or red ones with ``dark=False``.
    """
    fig.canvas.draw()
    img = np.asarray(fig.canvas.buffer_rgba())[..., :3].astype(int)
    height = img.shape[0]
    region = img[height - int(y1) : height - int(y0), int(x0) : int(x1)]
    if dark:
        mask = region.sum(axis=2) < 300
    else:
        mask = (region[..., 0] > 180) & (region[..., 1] < 90) & (region[..., 2] < 90)
    rows, cols = np.nonzero(mask)
    if not len(rows):
        return None
    top = y1 - rows.min()
    bottom = y1 - rows.max() - 1
    return x0 + cols.min(), bottom, x0 + cols.max() + 1, top


# --------------------------------------------------------------------------------------
# the call


def test_set_returns_the_selection_and_takes_aliases(draw):
    t, _, _ = draw(PLAIN)
    sel = t.iloc[0, 0]
    assert sel.set(fc="red", lw=2, ha="left", c="blue") is sel
    cell = t.artist[1, 1]
    assert to_rgba(cell.get_facecolor()) == to_rgba("red")
    assert cell.get_linewidth() == 2
    assert cell.get_text().get_horizontalalignment() == "left"
    assert to_rgba(cell.get_text().get_color()) == to_rgba("blue")


def test_last_call_wins(draw):
    t, _, _ = draw(PLAIN)
    t.iloc[0, 0].set(color="red")
    t.loc["r1", :].set(color="blue")
    assert to_rgba(t.artist[1, 1].get_text().get_color()) == to_rgba("blue")


def test_unknown_key_raises_and_sets_nothing(draw):
    t, _, _ = draw(PLAIN)
    before = t.artist[1, 1].get_facecolor()
    with pytest.raises(AttributeError, match="foo"):
        t.iloc[0, 0].set(facecolor="red", foo=1)
    assert t.artist[1, 1].get_facecolor() == before


def test_width_acts_on_whole_columns(draw):
    t, _, _ = draw(PLAIN)
    t.iloc[0, 0].set(width=2)
    assert t.backend.sizes.cols == {1: 2}


def test_empty_selection_sets_nothing(draw):
    t, _, _ = draw(PLAIN)
    empty = mtl.Selection(t.spec, (), table=t)
    assert empty.set(facecolor="red") is empty


def test_cell_edges_and_fill(draw):
    t, fig, _ = draw(PLAIN, edges="open")
    t.iloc[1, 0].set(linewidth=2, visible_edges="B", facecolor="red")
    cell = t.artist[2, 1]
    assert cell.get_linewidth() == 2
    assert cell.visible_edges == "B"
    # drawn row 2 is 0-100 px, column 1 is 200-400 px: the fill is drawn
    ink = _ink(fig, 205, 5, 395, 95, dark=False)
    assert ink is not None


def test_pad_sets_the_cell_padding(draw):
    t, _, _ = draw(PLAIN)
    t.iloc[0, 0].set(pad=0.25)
    assert t.artist[1, 1]._mtl_pad_em == 0.25


# --------------------------------------------------------------------------------------
# height


def test_height_is_a_multiple_of_the_default_row_height(draw):
    t, fig, _ = draw(PLAIN, bbox=None)
    base = 1.2 * 10 / 72 / 3  # 1.2 em of 10 pt over an axes of 3 in
    t.cells[0, :].set(height=1.4)
    fig.canvas.draw()
    assert [t.artist[0, c].get_height() for c in (0, 1)] == pytest.approx(
        [1.4 * base] * 2
    )
    assert t.artist[1, 0].get_height() == pytest.approx(base)
    assert t._row_heights == {0: 1.4}


def test_height_on_one_cell_sets_its_whole_row(draw):
    t, fig, _ = draw(PLAIN, bbox=None)
    base = 1.2 * 10 / 72 / 3
    t.cells[1, 0].set(height=2)
    fig.canvas.draw()
    assert [t.artist[1, c].get_height() for c in (0, 1)] == pytest.approx(
        [2 * base] * 2
    )


def test_height_keeps_its_share_in_a_bbox(draw):
    t, fig, _ = draw(PLAIN)
    t.cells[0, :].set(height=1.4)
    fig.canvas.draw()
    # three drawn rows of 1.4, 1 and 1 in 300 px
    extent = t.cells[0, :].get_window_extent()
    assert extent.height == pytest.approx(300 * 1.4 / 3.4)


# --------------------------------------------------------------------------------------
# vertical alignment of cell texts


@pytest.fixture(params=["matplotlib", "blume"])
def big_h(request, draw):
    """One body cell "H" at 20 pt, drawn row 1 (0-150 px), column 1 (200-400 px)."""
    if request.param == "blume":
        pytest.importorskip(
            "blume", reason="blume is not installed (uv sync --group doc)"
        )
    data = pd.DataFrame({"": ["H"]}, index=[""])
    return draw(data, fontsize=20, edges="open", backend=request.param)


def test_va_top_places_the_text_a_pad_below_the_top(big_h):
    t, fig, _ = big_h
    t.iloc[0, 0].set(va="top")
    text = t.artist[1, 1].get_text()
    for top, size in ((150, (4, 3)), (200, (5, 4))):
        fig.set_size_inches(*size)
        fig.canvas.draw()
        assert _extent(text, fig).y1 == pytest.approx(top - _pad(20))
        ink = _ink(fig, 205 * size[0] / 4, 2, 395 * size[0] / 4, top - 1)
        assert ink[3] == pytest.approx(top - _pad(20), abs=2)


def test_va_bottom_places_the_text_a_pad_above_the_bottom(big_h):
    t, fig, _ = big_h
    t.iloc[0, 0].set(va="bottom")
    text = t.artist[1, 1].get_text()
    for top, size in ((150, (4, 3)), (200, (5, 4))):
        fig.set_size_inches(*size)
        fig.canvas.draw()
        assert _extent(text, fig).y0 == pytest.approx(_pad(20))
        ink = _ink(fig, 205 * size[0] / 4, 1, 395 * size[0] / 4, top - 2)
        # the ink of "H" stands on the baseline, a descent above the extent
        assert _pad(20) <= ink[1] <= _pad(20) + 0.3 * 20 / 72 * 100 + 1


# --------------------------------------------------------------------------------------
# span texts


def _span(ax, label):
    (text,) = [
        a
        for a in ax.get_children()
        if a.get_gid() == "mtl-span-text" and a.get_text() == label
    ]
    return text


def test_set_on_a_covered_cell_reaches_the_span_text(draw):
    # 4 drawn rows of 75 px (two header levels), 4 columns of 100 px; "A" spans
    # drawn columns 1-2 of row 0
    t, fig, ax = draw(HEADED, header=mtl.booktabs, fontsize=10)
    t.cells[0, 2].set(color="red")
    assert to_rgba(_span(ax, "A").get_color()) == to_rgba("red")
    assert _ink(fig, 105, 227, 295, 298, dark=False) is not None


def test_span_text_va_top_follows_a_resize(draw):
    t, fig, ax = draw(HEADED, header=mtl.booktabs, fontsize=10)
    t.cells[0, 1:3].set(va="top")
    text = _span(ax, "A")
    for size in ((4, 3), (5, 4)):
        fig.set_size_inches(*size)
        fig.canvas.draw()
        width, height = 100 * size[0], 100 * size[1]
        extent = _extent(text, fig)
        assert extent.y1 == pytest.approx(height - _pad(10))
        assert (extent.x0 + extent.x1) / 2 == pytest.approx(width / 2, abs=0.5)
        ink = _ink(
            fig, width / 4 + 5, height * 3 / 4 + 1, width * 3 / 4 - 5, height - 1
        )
        assert ink[3] == pytest.approx(height - _pad(10), abs=2)


def test_title_text_moves_right_and_up(draw):
    # drawn rows: header, P, a, title Q, b, c; the title row is row 3
    t, fig, ax = draw(ROWS, rows=mtl.indented_rows, fontsize=10, edges="open")
    t.cells[3, :].set(ha="right", va="top")
    (title,) = [a for a in ax.get_children() if a.get_gid() == "mtl-title-text"]
    for size in ((4, 3), (5, 4)):
        fig.set_size_inches(*size)
        fig.canvas.draw()
        width, row_h = 100 * size[0], 100 * size[1] / 6
        top = 3 * row_h
        extent = _extent(title, fig)
        # right column is the second of two; its padding is 0.1 of its width
        assert extent.x1 == pytest.approx(width - 0.1 * width / 2)
        assert extent.y1 == pytest.approx(top - _pad(10))
        ink = _ink(fig, width / 2, 2 * row_h + 1, width - 1, top - 1)
        assert ink[2] == pytest.approx(width - 0.1 * width / 2, abs=2)
        assert ink[3] == pytest.approx(top - _pad(10), abs=2)


def test_visible_false_hides_header_texts_and_keeps_the_cells(draw):
    t, fig, ax = draw(HEADED, header=mtl.booktabs, fontsize=10)
    t.cells[0:2, :].set(visible=False)
    assert not _span(ax, "A").get_visible()
    assert not t.artist[1, 1].get_text().get_visible()
    assert t.artist[1, 1].get_visible()
    # header rows are 150-300 px; the rules sit at 150 and 300
    assert _ink(fig, 5, 155, 395, 295) is None


def test_span_text_keeps_a_set_font_size(draw):
    t, fig, ax = draw(HEADED, header=mtl.booktabs, fontsize=10)
    t.cells[0, 1].set(fontsize=14)
    t.artist.set_fontsize(8)
    fig.canvas.draw()
    assert _span(ax, "A").get_fontsize() == 14
    assert t.artist[1, 1].get_text().get_fontsize() == 8


# --------------------------------------------------------------------------------------
# font size with the auto font size


def test_fontsize_warns_once_with_the_auto_font_size(draw):
    t, _, _ = draw(PLAIN)
    with pytest.warns(UserWarning, match="fontsize="):
        t.iloc[0, 0].set(fontsize=5)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        t.iloc[1, 0].set(fontsize=5)


def test_fontsize_does_not_warn_with_a_fixed_font_size(draw):
    t, _, _ = draw(PLAIN, fontsize=10)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        t.iloc[0, 0].set(fontsize=5)
    assert t.artist[1, 1].get_fontsize() == 5


# --------------------------------------------------------------------------------------
# the Styler route


def test_styler_css_on_a_spanned_header_reaches_the_span_text(draw):
    styler = HEADED.style.map_index(
        lambda v: "color: #ff0000" if v == "A" else "", axis="columns", level=0
    )
    _, _, ax = draw(styler, header=mtl.booktabs, fontsize=10)
    assert to_rgba(_span(ax, "A").get_color()) == to_rgba("#ff0000")


# --------------------------------------------------------------------------------------
# plottable


@pytest.fixture
def wrapped():
    plottable = pytest.importorskip(
        "plottable", reason="plottable is not installed (uv sync --group doc)"
    )
    fig, ax = plt.subplots(figsize=(4, 3), dpi=100)
    data = pd.DataFrame({"a": [1.0, 2.0]}, index=pd.Index(["x", "y"], name="k"))
    tab = plottable.Table(data, ax=ax)
    t = mtl.Table.wrap(tab)
    fig.canvas.draw()
    yield t, tab
    plt.close(fig)


def test_plottable_takes_patch_and_text_keys(wrapped):
    t, tab = wrapped
    t.iloc[0, 0].set(facecolor="red", color="blue")
    cell = tab.cells[0, 1]
    assert to_rgba(cell.rectangle_patch.get_facecolor()) == to_rgba("red")
    assert to_rgba(cell.text.get_color()) == to_rgba("blue")


@pytest.mark.parametrize("key", ["height", "va", "pad", "visible_edges"])
def test_plottable_refuses_layout_keys(wrapped, key):
    t, _ = wrapped
    value = {"height": 2, "va": "top", "pad": 0.1, "visible_edges": "B"}[key]
    with pytest.raises(NotImplementedError, match="plottable"):
        t.iloc[0, 0].set(**{key: value})
