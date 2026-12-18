"""Regression tests for the first-look fixes of 0.1.1.

The row-label column grows to fit its labels, an empty row keeps whole-number
columns whole, and a column MultiIndex spans its upper levels without ``header=``.
"""

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
import pytest

import mpltablelayers as mtl

matplotlib.use("Agg")


@pytest.fixture
def ax():
    fig, ax = plt.subplots(figsize=(6, 4.2), dpi=100)
    ax.axis("off")
    yield ax
    plt.close(fig)


def _overflow(t, row, col):
    """Return how far a cell's text reaches past either edge of its cell, in pixels."""
    renderer = t.artist.figure.canvas.get_renderer()
    cell = t.backend.cell(row, col)
    text_box = cell.get_text().get_window_extent(renderer)
    cell_box = cell.get_window_extent(renderer)
    return max(text_box.x1 - cell_box.x1, cell_box.x0 - text_box.x0)


# Five data columns, so the label column gets one sixth of the width by default;
# "Mountain bikes" at 11 pt is wider than that in a 6-inch figure.
SALES = pd.DataFrame(
    [[12, 15, 9, 20, 18], [30, 28, 31, 35, 33], [7, 6, 8, 9, 5]],
    index=["Mountain bikes", "Road bikes", "Sandwiches"],
    columns=["Jan", "Feb", "Mar", "Apr", "May"],
)


@pytest.mark.parametrize("rows", [None, mtl.indented_rows])
@pytest.mark.parametrize("bbox", [(0, 0, 1, 1), None])
def test_label_column_fits_long_labels(ax, rows, bbox):
    t = mtl.table(SALES, ax=ax, rows=rows, bbox=bbox, fontsize=11)
    ax.figure.canvas.draw()
    for r in range(len(SALES)):
        assert _overflow(t, t.spec.drawn_row(r), 0) <= 0


@pytest.mark.parametrize("rows", [None, mtl.indented_rows])
def test_label_column_fits_long_labels_blume(ax, rows):
    pytest.importorskip("blume", reason="blume is not installed")
    t = mtl.table(
        SALES, ax=ax, rows=rows, bbox=(0, 0, 1, 1), fontsize=11, backend="blume"
    )
    ax.figure.canvas.draw()
    for r in range(len(SALES)):
        assert _overflow(t, t.spec.drawn_row(r), 0) <= 0


def test_label_column_fits_indented_labels(ax):
    # ("Bikes", "Mountain bikes") is indented one em by indented_rows
    index = pd.MultiIndex.from_tuples(
        [("Bikes", None), ("Bikes", "Mountain bikes"), ("Bikes", "Road bikes")]
    )
    data = SALES.set_axis(index)
    t = mtl.table(data, ax=ax, rows=mtl.indented_rows, bbox=(0, 0, 1, 1), fontsize=11)
    ax.figure.canvas.draw()
    assert _overflow(t, t.spec.drawn_row(1), 0) <= 0


def test_label_column_shrinks_to_short_labels(ax):
    data = SALES.set_axis(["A", "B", "C"])
    t = mtl.table(data, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
    ax.figure.canvas.draw()
    widths = [t.backend.cell(1, c).get_width() for c in range(6)]
    # one-letter labels need less than a sixth; the data columns share the rest
    assert widths[0] < 1 / 6
    assert widths[1:] == pytest.approx([(1 - widths[0]) / 5] * 5)


@pytest.mark.parametrize(
    "index",
    [
        pd.MultiIndex.from_tuples([("A", None), ("_", None), ("B", None)]),
        pd.Index(["A", "", "B"]),
    ],
)
def test_empty_row_keeps_whole_numbers_whole(ax, index):
    data = pd.DataFrame({"2024": [412, None, 31], "2025": [1.5, None, 2.0]}, index)
    t = mtl.table(data, ax=ax)
    texts = [
        t.backend.cell(t.spec.drawn_row(r), 1).get_text().get_text() for r in (0, 1)
    ]
    assert texts == ["412", "31"]
    # a column with a fraction stays float
    assert t.backend.cell(t.spec.drawn_row(1), 2).get_text().get_text() == "2.0"
    assert t.data["2024"].tolist() == [412, 31]


def test_float_column_without_empty_row_stays_float(ax):
    data = pd.DataFrame({"x": [1.0, 2.0]}, index=["A", "B"])
    t = mtl.table(data, ax=ax)
    assert t.backend.cell(1, 1).get_text().get_text() == "1.0"


def test_missing_value_in_a_kept_row_stays_float(ax):
    data = pd.DataFrame({"x": [1, None, None, 2]}, index=["A", "B", "", "C"])
    t = mtl.table(data, ax=ax)
    assert t.backend.cell(1, 1).get_text().get_text() == "1.0"


MULTI = pd.DataFrame(
    [[3, 1, 0, 2], [1, 1, 2, 2]],
    index=["Hawks", "Bears"],
    columns=pd.MultiIndex.from_product([["Goals", "Shots"], ["Home", "Away"]]),
)


def test_column_multiindex_spans_without_header(ax):
    t = mtl.table(MULTI, ax=ax)
    top = [t.backend.cell(0, c).get_text().get_text() for c in range(1, 5)]
    # one span text per group, not "Goals" in each cell
    assert top.count("Goals") == 0
    span_texts = [a.get_text() for a in t.artists if hasattr(a, "get_text")]
    assert span_texts.count("Goals") == 1
    assert span_texts.count("Shots") == 1


def test_flat_columns_without_header_unchanged(ax):
    t = mtl.table(SALES, ax=ax)
    assert t.artists == []
    assert t.backend.cell(0, 1).visible_edges == "BRTL"
    assert t.backend.cell(1, 1).visible_edges == "BRTL"
