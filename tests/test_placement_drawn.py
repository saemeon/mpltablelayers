"""Placement on drawn tables: `.loc`, `.iloc` and `.cells` hit the right drawn cells.

Each expected selection is written by hand as drawn positions. Its drawn bounds are
read from a plain matplotlib table built by hand with the same grid of texts and the
same bbox, independent of the back end.
"""

import warnings

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.table import table as mpl_table
from matplotlib.transforms import Bbox

import mpltablelayers as mtl
from tests.sizing import equal_columns

matplotlib.use("Agg")

NAN = float("nan")

# The data: a title "Goods" above rows 0-1, an empty row ("_", None) above
# row 2, a title "Services" above rows 2-3; ("Services", "Rents") repeats.
INDEX = pd.MultiIndex.from_tuples(
    [
        ("Goods", "Food"),
        ("Goods", "Cars"),
        ("_", None),
        ("Services", "Rents"),
        ("Services", "Rents"),
    ]
)
COLUMNS = pd.MultiIndex.from_tuples([("2025", "Q1"), ("2025", "Q2"), ("2026", "Q1")])
VALUES = [[1, 2, 3], [4, 5, 6], [NAN, NAN, NAN], [7, 8, 9], [10, 11, 12]]

# The drawn grid, by hand: 2 header rows, title, 2 rows, empty, title, 2 rows;
# one label column and 3 data columns.
GRID = [
    ["", "", "", "2026"],  # 0 header level 0: "2025" is a span text
    ["", "Q1", "Q2", "Q1"],  # 1 header level 1
    ["Goods", "", "", ""],  # 2 title
    ["Food", "1", "2", "3"],  # 3 data row 0
    ["Cars", "4", "5", "6"],  # 4 data row 1
    ["", "", "", ""],  # 5 empty
    ["Services", "", "", ""],  # 6 title
    ["Rents", "7", "8", "9"],  # 7 data row 2
    ["Rents", "10", "11", "12"],  # 8 data row 3
]


@pytest.fixture
def drawn():
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.axis("off")
    data = pd.DataFrame(VALUES, index=INDEX, columns=COLUMNS)
    t = mtl.table(data, ax=ax, bbox=(0, 0, 1, 1))
    equal_columns(t)  # hand-computed grid of equal columns
    # the reference: matplotlib's own table with the hand-written grid
    ref_fig = plt.figure(figsize=(4, 3), dpi=100)
    ref_ax = ref_fig.add_axes((0, 0, 1, 1))
    ref = mpl_table(ref_ax, cellText=GRID, bbox=(0, 0, 1, 1))
    fig.canvas.draw()
    ref_fig.canvas.draw()
    yield t, ref
    plt.close(fig)
    plt.close(ref_fig)


def _ref_extent(ref, positions):
    renderer = ref.get_figure(root=True).canvas.get_renderer()
    boxes = [ref[row, col].get_window_extent(renderer) for row, col in positions]
    return Bbox.union(boxes)


def _assert_selection(t, ref, sel, positions):
    assert sel.positions == tuple(positions)
    texts = [t.artist[row, col].get_text().get_text() for row, col in positions]
    assert texts == [GRID[row][col] for row, col in positions]
    corners = sel.transform.transform([[0, 0], [1, 1]])
    np.testing.assert_allclose(
        corners, _ref_extent(ref, positions).get_points(), atol=1e-6
    )


def test_drawn_grid_matches_hand_built(drawn):
    t, _ = drawn
    n_rows, n_cols = t.spec.shape
    texts = [
        [t.artist[r, c].get_text().get_text() for c in range(n_cols)]
        for r in range(n_rows)
    ]
    assert texts == GRID


@pytest.mark.parametrize(
    ("key", "positions"),
    [
        (("Goods", "Cars"), [(4, 1), (4, 2), (4, 3)]),
        (("Goods", "Food"), [(3, 1), (3, 2), (3, 3)]),
        ((("Goods", "Food"), ("2025", "Q2")), [(3, 2)]),
        ("Goods", [(3, 1), (3, 2), (3, 3), (4, 1), (4, 2), (4, 3)]),
        ((slice(None), ("2026", "Q1")), [(3, 3), (4, 3), (7, 3), (8, 3)]),
        (
            (slice(None), "2025"),
            [(3, 1), (3, 2), (4, 1), (4, 2), (7, 1), (7, 2), (8, 1), (8, 2)],
        ),
        (
            (["Services"], slice(("2025", "Q2"), ("2026", "Q1"))),
            [(7, 2), (7, 3), (8, 2), (8, 3)],
        ),
        ((["Services"], ("2025", "Q2")), [(7, 2), (8, 2)]),
    ],
)
def test_loc_labels_tuples_slices(drawn, key, positions):
    t, ref = drawn
    _assert_selection(t, ref, t.loc[key], positions)


def test_loc_boolean_masks(drawn):
    t, ref = drawn
    rows = t.data[("2026", "Q1")] > 5
    _assert_selection(t, ref, t.loc[rows, ("2026", "Q1")], [(4, 3), (7, 3), (8, 3)])
    cols = np.array([True, False, True])
    _assert_selection(t, ref, t.loc[("Goods", "Food"), cols], [(3, 1), (3, 3)])


def test_loc_label_slice_on_unsorted_rows_says_why(drawn):
    t, _ = drawn
    with pytest.raises(KeyError, match="only if it is sorted"):
        t.loc[("Goods", "Cars") : ("Services", "Rents")]


def test_loc_mask_with_empty_row_has_clear_message(drawn):
    t, _ = drawn
    data = pd.DataFrame(VALUES, index=INDEX, columns=COLUMNS)
    with pytest.raises(IndexError, match=r"one value per data row \(4\)"):
        t.loc[(data[("2026", "Q1")] > 5).to_numpy()]


def test_loc_on_unsorted_multiindex_does_not_warn(drawn):
    t, _ = drawn
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        t.loc[("Services", "Rents"), ("2025", "Q1")]
        t.labels["Goods"]


def test_loc_all_rows_of_a_column_on_multiindex_rows():
    # (slice(None), "a") is no row key; pandas 3 raises InvalidIndexError on `in`
    index = pd.MultiIndex.from_tuples([("x", "y"), ("x", "z")])
    fig, ax = plt.subplots()
    t = mtl.table(pd.DataFrame({"a": [1, 2], "b": [3, 4]}, index=index), ax=ax)
    sel = t.loc[:, "a"]
    plt.close(fig)
    # drawn: header row 0, title "x" row 1, rows 2-3; label column 0
    assert sel.positions == ((2, 1), (3, 1))


def test_duplicate_label_gives_one_message(drawn):
    t, ref = drawn
    sel = t.loc[("Services", "Rents"), ("2025", "Q2")]
    _assert_selection(t, ref, sel, [(7, 2), (8, 2)])
    with pytest.raises(
        ValueError, match=r"drawn 2 times; give the cell by its position"
    ):
        sel.one()


@pytest.mark.parametrize(
    ("key", "positions"),
    [
        ((0, 0), [(3, 1)]),
        ((2, 0), [(7, 1)]),  # the title and empty rows do not shift data positions
        ((-1, -1), [(8, 3)]),
        ((slice(1, 3), 1), [(4, 2), (7, 2)]),
        (([0, 3], [0, 2]), [(3, 1), (3, 3), (8, 1), (8, 3)]),
        (([False, True, True, False], 2), [(4, 3), (7, 3)]),
    ],
)
def test_iloc_data_positions(drawn, key, positions):
    t, ref = drawn
    _assert_selection(t, ref, t.iloc[key], positions)


@pytest.mark.parametrize(
    ("key", "positions"),
    [
        ((0, 1), [(0, 1)]),  # header
        ((2, 0), [(2, 0)]),  # title
        ((5, 2), [(5, 2)]),  # empty row
        ((-1, -1), [(8, 3)]),
        ((-3, 0), [(6, 0)]),
        ((slice(5, 7), slice(-2, None)), [(5, 2), (5, 3), (6, 2), (6, 3)]),
        ((6, slice(None)), [(6, 0), (6, 1), (6, 2), (6, 3)]),
    ],
)
def test_cells_drawn_positions(drawn, key, positions):
    t, ref = drawn
    _assert_selection(t, ref, t.cells[key], positions)


def test_labels_and_header_on_drawn_table(drawn):
    t, ref = drawn
    _assert_selection(t, ref, t.labels["Services"], [(7, 0), (8, 0)])
    _assert_selection(t, ref, t.header[1, "2026"], [(1, 3)])


# Two label columns are set by a row style, so this table is built from a spec,
# with an empty column before data column 1 and after the last.
# Drawn columns: label 0, label 1, Q1, empty, Q2, Q1, empty.
GRID_COLS = [
    ["", "", "2025", "", "2025", "2026", ""],
    ["", "", "Q1", "", "Q2", "Q1", ""],
    ["Goods", "", "", "", "", "", ""],
    ["Food", "", "1", "", "2", "3", ""],
    ["Cars", "", "4", "", "5", "6", ""],
    ["", "", "", "", "", "", ""],
    ["Services", "", "", "", "", "", ""],
    ["Rents", "", "7", "", "8", "9", ""],
    ["Rents", "", "10", "", "11", "12", ""],
]


@pytest.fixture
def drawn_cols():
    from mpltablelayers._backend import MatplotlibBackend
    from mpltablelayers._table import _texts

    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    data = pd.DataFrame(VALUES, index=INDEX, columns=COLUMNS)
    header = mtl.HeaderLayout.from_columns(data.columns)
    rows = mtl.RowLayout.from_frame(data)
    spec = mtl.TableSpec.from_frame(
        rows.data, header=header, rows=rows, empty_cols=(1, 3), label_cols=2
    )
    backend = MatplotlibBackend()
    backend.build(spec, _texts(spec, rows.data, header, rows), ax, bbox=(0, 0, 1, 1))
    t = mtl.Table(rows.data, spec, backend)
    equal_columns(t)  # hand-computed grid of equal columns
    ref_fig = plt.figure(figsize=(4, 3), dpi=100)
    ref_ax = ref_fig.add_axes((0, 0, 1, 1))
    ref = mpl_table(ref_ax, cellText=GRID_COLS, bbox=(0, 0, 1, 1))
    fig.canvas.draw()
    ref_fig.canvas.draw()
    yield t, ref
    plt.close(fig)
    plt.close(ref_fig)


def _assert_selection_cols(t, ref, sel, positions):
    assert sel.positions == tuple(positions)
    texts = [t.artist[row, col].get_text().get_text() for row, col in positions]
    assert texts == [GRID_COLS[row][col] for row, col in positions]
    corners = sel.transform.transform([[0, 0], [1, 1]])
    np.testing.assert_allclose(
        corners, _ref_extent(ref, positions).get_points(), atol=1e-6
    )


def test_drawn_grid_with_inserted_columns(drawn_cols):
    t, _ = drawn_cols
    n_rows, n_cols = t.spec.shape
    texts = [
        [t.artist[r, c].get_text().get_text() for c in range(n_cols)]
        for r in range(n_rows)
    ]
    assert texts == GRID_COLS


@pytest.mark.parametrize(
    ("selector", "key", "positions"),
    [
        ("loc", (("Goods", "Food"), ("2025", "Q2")), [(3, 4)]),
        ("loc", (("Goods", "Cars"), "2025"), [(4, 2), (4, 4)]),
        ("iloc", (2, 1), [(7, 4)]),
        ("iloc", (0, slice(None)), [(3, 2), (3, 4), (3, 5)]),
        ("cells", (3, 1), [(3, 1)]),  # second label column
        ("cells", (3, 3), [(3, 3)]),  # empty column
        ("cells", (-1, -1), [(8, 6)]),  # trailing empty column
        ("cells", (slice(2, 4), slice(0, 2)), [(2, 0), (2, 1), (3, 0), (3, 1)]),
    ],
)
def test_selectors_with_inserted_columns(drawn_cols, selector, key, positions):
    t, ref = drawn_cols
    sel = getattr(t, selector)[key]
    _assert_selection_cols(t, ref, sel, positions)


def test_labels_cover_all_label_columns(drawn_cols):
    t, ref = drawn_cols
    sel = t.labels[("Goods", "Cars")]
    _assert_selection_cols(t, ref, sel, [(4, 0), (4, 1)])


# Empty columns through mtl.table: label, Q1, empty, Q2, Q1, empty.
GRID_EMPTY = [[row[0], *row[2:]] for row in GRID_COLS]
# mtl.table spans "2025" over its columns (with the empty column between them)
GRID_EMPTY[0] = ["", "", "", "", "2026", ""]


@pytest.fixture
def drawn_empty():
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    data = pd.DataFrame(VALUES, index=INDEX, columns=COLUMNS)
    t = mtl.table(data, ax=ax, bbox=(0, 0, 1, 1), empty_cols=(1, 3))
    equal_columns(t)  # hand-computed grid of equal columns
    ref_fig = plt.figure(figsize=(4, 3), dpi=100)
    ref_ax = ref_fig.add_axes((0, 0, 1, 1))
    ref = mpl_table(ref_ax, cellText=GRID_EMPTY, bbox=(0, 0, 1, 1))
    fig.canvas.draw()
    ref_fig.canvas.draw()
    yield t, ref
    plt.close(fig)
    plt.close(ref_fig)


def test_table_draws_empty_columns(drawn_empty):
    t, _ = drawn_empty
    n_rows, n_cols = t.spec.shape
    texts = [
        [t.artist[r, c].get_text().get_text() for c in range(n_cols)]
        for r in range(n_rows)
    ]
    assert texts == GRID_EMPTY


@pytest.mark.parametrize(
    ("selector", "key", "positions"),
    [
        ("loc", (("Goods", "Food"), ("2025", "Q2")), [(3, 3)]),
        ("loc", (slice(None), ("2026", "Q1")), [(3, 4), (4, 4), (7, 4), (8, 4)]),
        ("iloc", (-1, 1), [(8, 3)]),
        ("cells", (3, 2), [(3, 2)]),  # empty column
        ("cells", (-1, -1), [(8, 5)]),  # trailing empty column
    ],
)
def test_selectors_with_empty_columns(drawn_empty, selector, key, positions):
    t, ref = drawn_empty
    sel = getattr(t, selector)[key]
    assert sel.positions == tuple(positions)
    texts = [t.artist[row, col].get_text().get_text() for row, col in positions]
    assert texts == [GRID_EMPTY[row][col] for row, col in positions]
    corners = sel.transform.transform([[0, 0], [1, 1]])
    np.testing.assert_allclose(
        corners, _ref_extent(ref, positions).get_points(), atol=1e-6
    )
