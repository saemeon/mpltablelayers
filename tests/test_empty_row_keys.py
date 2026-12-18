"""Empty rows are selected by the key they had in the index.

Expected cells are drawn (row, column) positions, counted by hand from the layout
in each comment.
"""

import dataclasses

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import mpltablelayers as mtl
from mpltablelayers._select import RowLayout, TableSpec, keys

NA = np.nan


def spec_of(index, values, columns=("x",), space_below=0):
    data = pd.DataFrame(values, index=index, columns=list(columns))
    layout = RowLayout.from_frame(data)
    if space_below:
        empty = [0] * space_below + list(layout.empty_rows)
        layout = dataclasses.replace(layout, empty_rows=empty)
    spec = TableSpec.from_frame(layout.data, rows=layout)
    return spec, layout.data


def select(spec, data, how, key):
    return list(keys.Indexer(spec, how, data=data)[key].positions)


# flat: drawn rows a 0, "" (empty) 1, b 2, "_chart" (empty) 3; columns label 0, x 1,
# y 2
@pytest.fixture
def flat():
    return spec_of(
        ["a", "", "b", "_chart"],
        [[1, 2], [NA, NA], [3, 4], [NA, NA]],
        columns=("x", "y"),
    )


def test_rows_selects_an_empty_row_by_its_key(flat):
    assert select(*flat, keys.rows, "_chart") == [(3, 0), (3, 1), (3, 2)]
    assert select(*flat, keys.rows, "") == [(1, 0), (1, 1), (1, 2)]


def test_rows_takes_a_list_of_data_and_empty_keys(flat):
    found = select(*flat, keys.rows, ["a", "_chart"])
    assert found == [(0, 0), (0, 1), (0, 2), (3, 0), (3, 1), (3, 2)]


def test_loc_selects_the_body_cells_of_an_empty_row(flat):
    assert select(*flat, keys.loc, "_chart") == [(3, 1), (3, 2)]
    assert select(*flat, keys.loc, ("_chart", "y")) == [(3, 2)]
    assert select(*flat, keys.loc, (["b", "_chart"], "x")) == [(2, 1), (3, 1)]


def test_labels_selects_the_label_cell_of_an_empty_row(flat):
    assert select(*flat, keys.labels, "_chart") == [(3, 0)]


def test_unknown_keys_and_masks_keep_their_errors(flat):
    with pytest.raises(KeyError):
        select(*flat, keys.rows, "nope")
    with pytest.raises(KeyError):
        select(*flat, keys.rows, ["a", "nope"])
    # a mask has one value per data row: the empty rows are not in it
    assert select(*flat, keys.rows, [False, True]) == [(2, 0), (2, 1), (2, 2)]


def test_a_key_of_several_empty_rows_selects_all_of_them():
    # drawn rows: a 0, "_c" 1, b 2, "_c" 3
    spec, data = spec_of(["a", "_c", "b", "_c"], [[1], [NA], [2], [NA]])
    assert select(spec, data, keys.rows, "_c") == [(1, 0), (1, 1), (3, 0), (3, 1)]


def test_a_flat_key_of_a_data_row_and_an_empty_row_selects_both():
    # "" with values is a data row, "" without is an empty row:
    # drawn rows a 0, "" 1, b 2, "" (empty) 3
    spec, data = spec_of(["a", "", "b", ""], [[1], [5], [2], [NA]])
    assert len(data) == 3
    assert select(spec, data, keys.rows, "") == [(1, 0), (1, 1), (3, 0), (3, 1)]
    assert select(spec, data, keys.loc, "") == [(1, 1), (3, 1)]


# MultiIndex: drawn rows A 0, ("_", None) 1, B 2, ("_1", "") 3, ("_", None) 4;
# columns label 0, x 1
MULTI = pd.MultiIndex.from_tuples(
    [("A", None), ("_", None), ("B", None), ("_1", ""), ("_", None)]
)
MULTI_VALUES = [[1], [NA], [2], [NA], [NA]]


@pytest.fixture
def multi():
    return spec_of(MULTI, MULTI_VALUES)


def test_multiindex_empty_rows_by_full_and_partial_key(multi):
    both = [(1, 0), (1, 1), (4, 0), (4, 1)]
    assert select(*multi, keys.rows, ("_", None)) == both
    assert select(*multi, keys.rows, "_") == both
    assert select(*multi, keys.rows, ("_1", "")) == [(3, 0), (3, 1)]


def test_multiindex_empty_rows_in_loc_and_labels(multi):
    assert select(*multi, keys.loc, ("_", None)) == [(1, 1), (4, 1)]
    assert select(*multi, keys.loc, (("_1", ""), "x")) == [(3, 1)]
    assert select(*multi, keys.labels, ("_", None)) == [(1, 0), (4, 0)]
    assert select(*multi, keys.labels, ("_1", "")) == [(3, 0)]


def test_rows_inserted_before_the_data_have_no_key():
    # two rows of space below the header: empty 0, empty 1, A 2, ("_", None) 3,
    # B 4, ("_1", "") 5, ("_", None) 6
    spec, data = spec_of(MULTI, MULTI_VALUES, space_below=2)
    assert select(spec, data, keys.rows, "_") == [(3, 0), (3, 1), (6, 0), (6, 1)]
    assert select(spec, data, keys.rows, ("_1", "")) == [(5, 0), (5, 1)]


def test_a_partial_key_of_a_data_row_and_an_empty_row_selects_both():
    # drawn rows ("_m", "S") 0, ("_m", None) (empty) 1
    index = pd.MultiIndex.from_tuples([("_m", "S"), ("_m", None)])
    spec, data = spec_of(index, [[1], [NA]])
    assert select(spec, data, keys.rows, "_m") == [(0, 0), (0, 1), (1, 0), (1, 1)]


def test_drawn_table_selects_the_chart_row_by_key():
    data = pd.DataFrame({"x": [1.0, 2.0, NA]}, index=["a", "b", "_chart"])
    fig, ax = plt.subplots()
    t = mtl.table(data, ax=ax)
    plt.close(fig)
    # one header row, rows a, b, then the chart row
    assert t.rows["_chart"].positions == t.cells[-1, :].positions == ((3, 0), (3, 1))
    assert t.loc["_chart"].positions == ((3, 1),)
    assert t.labels["_chart"].positions == ((3, 0),)


@pytest.fixture
def chart_table():
    # one header row, rows a 1, b 2, then the chart row 3; columns label 0, x 1
    data = pd.DataFrame({"x": [1.0, -2.0, NA]}, index=["a", "b", "_chart"])
    fig, ax = plt.subplots()
    yield mtl.table(data, ax=ax)
    plt.close(fig)


def test_values_of_an_empty_row_are_none(chart_table):
    t = chart_table
    assert t.rows[["a", "_chart"]].values == [None, 1.0, None, None]
    assert t.loc["_chart"].values == [None]


def test_where_drops_the_cells_of_an_empty_row(chart_table):
    t = chart_table
    found = t.loc[["a", "b", "_chart"]].where(lambda d: d["x"] > 0)
    assert found.positions == ((1, 1),)
    found = t.rows[["a", "_chart"]].where(pd.Series([True], index=["a"]))
    assert found.positions == ((1, 0), (1, 1))
    found = t.loc[["b", "_chart"]].where(t.data > 0)
    assert found.positions == ()


def test_where_on_empty_rows_only_needs_data_as_on_title_rows(chart_table):
    with pytest.raises(ValueError, match="no body cell"):
        chart_table.rows["_chart"].where(lambda d: d["x"] > 0)
