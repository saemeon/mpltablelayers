"""Tests for the selectors; expected cells from the drawn table in test_spec.py.

Drawn rows: 0-1 header, 2 title, 3 "A", 4 "B", 5 empty, 6 title, 7 "B", 8 "C".
Drawn columns: 0 label, 1 (2025, Q1), 2 (2025, Q2), 3 empty, 4 (2026, Q1).
"""

import pandas as pd
import pytest

from mpltablelayers._select import keys
from mpltablelayers._select.spec import TableSpec
from tests.layouts import RowLayout, example_frame, example_layouts


@pytest.fixture
def spec():
    header, rows = example_layouts()
    return TableSpec.from_frame(
        example_frame(), header=header, rows=rows, empty_cols=[2]
    )


# --- loc ---------------------------------------------------------------------


def test_loc_scalar_and_tuple(spec):
    assert keys.loc(spec, ("A", ("2025", "Q2"))).positions == ((3, 2),)
    assert keys.loc(spec, ("C", ("2026", "Q1"))).one() == (8, 4)


def test_loc_row_only(spec):
    assert keys.loc(spec, "C").positions == ((8, 1), (8, 2), (8, 4))


def test_loc_repeated_key_selects_all(spec):
    selection = keys.loc(spec, ("B", ("2026", "Q1")))
    assert selection.positions == ((4, 4), (7, 4))
    assert selection.keys() == [("B", ("2026", "Q1"))] * 2


def test_loc_one_raises_with_position_hint(spec):
    with pytest.raises(
        ValueError,
        match=(
            r"^row 'B' is drawn 2 times; "
            r"give the cell by its position \(\.iloc or \.cells\)$"
        ),
    ):
        keys.loc(spec, ("B", ("2026", "Q1"))).one()


def test_loc_one_raises_for_columns(spec):
    with pytest.raises(ValueError, match=r"^column '2025' is drawn 2 times"):
        keys.loc(spec, ("A", "2025")).one()


def test_loc_partial_column_key(spec):
    selection = keys.loc(spec, (slice(None), "2025"))
    assert sorted(selection.positions) == [
        (3, 1), (3, 2), (4, 1), (4, 2), (7, 1), (7, 2), (8, 1), (8, 2),
    ]  # fmt: skip


def test_loc_label_slice(spec):
    selection = keys.loc(spec, (slice("A", "B"), ("2025", "Q1")))
    assert selection.positions == ((3, 1), (4, 1), (7, 1))


def test_loc_list(spec):
    selection = keys.loc(spec, (["C", "A"], [("2026", "Q1")]))
    assert selection.positions == ((8, 4), (3, 4))


def test_loc_boolean_mask(spec):
    mask = [True, False, False, True]
    assert keys.loc(spec, (mask, ("2026", "Q1"))).positions == ((3, 4), (8, 4))
    series_mask = example_frame()[("2025", "Q1")] > 5  # rows 2 and 3
    assert keys.loc(spec, (series_mask, ("2025", "Q1"))).positions == ((7, 1), (8, 1))


def test_loc_ints_are_labels():
    spec = TableSpec(index=pd.Index([10, 20, 30]), columns=pd.Index([0, 1]))
    assert keys.loc(spec, (20, 1)).positions == ((1, 1),)
    with pytest.raises(KeyError, match="no key of the DataFrame"):
        keys.loc(spec, (1, 1))


def test_loc_missing_key(spec):
    with pytest.raises(KeyError, match="'Z': no key of the DataFrame"):
        keys.loc(spec, "Z")


def test_loc_multiindex_rows():
    index = pd.MultiIndex.from_tuples([("x", "a"), ("x", "b"), ("y", "a")])
    rows = RowLayout(
        labels=["a", "b", "a"], levels=[1, 1, 1], title_rows=[(0, "x"), (2, "y")]
    )
    spec = TableSpec(index=index, columns=pd.Index(["c0", "c1"]), rows=rows)
    # drawn rows: 0 title x, 1 (x, a), 2 (x, b), 3 title y, 4 (y, a)
    # drawn columns: 0 label, 1 c0, 2 c1
    assert keys.loc(spec, ("x", "b")).positions == ((2, 1), (2, 2))
    assert keys.loc(spec, (("y", "a"), "c1")).positions == ((4, 2),)
    assert keys.loc(spec, "x").positions == ((1, 1), (1, 2), (2, 1), (2, 2))


# --- iloc --------------------------------------------------------------------


def test_iloc_skips_inserted_rows_and_columns(spec):
    assert keys.iloc(spec, (2, 2)).positions == ((7, 4),)
    assert keys.iloc(spec, (-1, -1)).positions == ((8, 4),)
    assert keys.iloc(spec, (slice(1, 3), 0)).positions == ((4, 1), (7, 1))


def test_iloc_row_only(spec):
    assert keys.iloc(spec, 0).positions == ((3, 1), (3, 2), (3, 4))


def test_iloc_out_of_range(spec):
    with pytest.raises(IndexError):
        keys.iloc(spec, (4, 0))


# --- cells -------------------------------------------------------------------


def test_cells_are_drawn_positions(spec):
    assert keys.cells(spec, (5, 1)).positions == ((5, 1),)
    assert keys.cells(spec, (-1, -1)).positions == ((8, 4),)
    assert keys.cells(spec, (slice(0, 2), 0)).positions == ((0, 0), (1, 0))
    assert len(keys.cells(spec, (slice(None), slice(None)))) == 9 * 5


def test_cells_key(spec):
    assert keys.cells(spec, (7, 4)).keys() == [("B", ("2026", "Q1"))]
    assert keys.cells(spec, (6, 4)).keys() == [None]


# --- header, labels, titles, body --------------------------------------------


def test_header_level_and_partial_key(spec):
    assert keys.header(spec, (0, "2025")).positions == ((0, 1), (0, 2))
    assert keys.header(spec, (0, ("2026", "Q1"))).positions == ((0, 4),)


def test_header_whole_level(spec):
    assert keys.header(spec, 1).positions == ((1, 1), (1, 2), (1, 4))
    assert len(keys.header(spec, (slice(None), slice(None)))) == 2 * 3


def test_labels_of_repeated_key(spec):
    assert keys.labels(spec, "B").positions == ((4, 0), (7, 0))
    assert keys.labels(spec, ["C", "A"]).positions == ((8, 0), (3, 0))


def test_labels_need_label_column():
    spec = TableSpec(index=pd.Index(["a"]), columns=pd.Index(["x"]))
    with pytest.raises(ValueError, match="no label column"):
        keys.labels(spec, "a")


def test_titles(spec):
    expected = tuple((row, col) for row in (2, 6) for col in range(5))
    assert keys.titles(spec).positions == expected


def test_body(spec):
    expected = tuple((row, col) for row in (3, 4, 7, 8) for col in (1, 2, 4))
    assert keys.body(spec).positions == expected


def test_selection_rows_cols(spec):
    selection = keys.loc(spec, ("B", slice(None)))
    assert selection.rows == [4, 7]
    assert selection.cols == [1, 2, 4]


def test_indexer(spec):
    loc = keys.Indexer(spec, keys.loc)
    assert loc["A", ("2025", "Q1")].positions == ((3, 1),)
    cells = keys.Indexer(spec, keys.cells)
    assert cells[5, 1].positions == ((5, 1),)


def test_key_given_twice_selects_each_cell_once(spec):
    # pandas returns row "A" twice for ["A", "A"]; a cell is selected once
    assert keys.loc(spec, (["A", "A"], ("2025", "Q1"))).positions == ((3, 1),)
