"""Selection coverage: level names in ``pd.col``, set operations, titles and levels.

Expected cells are worked out by hand from the drawn layouts below.
"""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import mpltablelayers as mtl
from mpltablelayers import grid
from mpltablelayers._select import keys
from mpltablelayers._select.cells import Cells

matplotlib.use("Agg")

needs_col = pytest.mark.skipif(
    not hasattr(pd, "col"), reason="pd.col needs pandas 3 (Python 3.11 or later)"
)

# Named MultiIndex rows and columns, default row style (title rows): header rows
# 0-1, a title row per region (2, 5), label column 0.
#
#   year                  2025     2025     2026      header row 0
#   half                    H1       H2       H1      header row 1
#   North  (title)                                    drawn row 2
#   North  Oslo              1        4        7      drawn row 3
#   North  Bergen            5        2        8      drawn row 4
#   South  (title)                                    drawn row 5
#   South  Rome              3        6      NaN      drawn row 6
#   South  Oslo              9        0        2      drawn row 7
#                     drawn col 1      2        3
NAMED = pd.DataFrame(
    [[1, 4, 7], [5, 2, 8], [3, 6, np.nan], [9, 0, 2]],
    index=pd.MultiIndex.from_tuples(
        [("North", "Oslo"), ("North", "Bergen"), ("South", "Rome"), ("South", "Oslo")],
        names=["region", "city"],
    ),
    columns=pd.MultiIndex.from_tuples(
        [("2025", "H1"), ("2025", "H2"), ("2026", "H1")], names=["year", "half"]
    ),
)

# The same with label_columns: header rows 0-1, body rows 2-5, label columns 0
# (region) and 1 (city), data columns 2-4.
#
#   region  city    2025 H1  2025 H2  2026 H1
#   North   Oslo       1        4        7        drawn row 2
#           Bergen     5        2        8        drawn row 3
#   South   Rome       3        6      NaN        drawn row 4
#           Oslo       9        0        2        drawn row 5

# Parent rows, indented_rows: header row 0, body rows 1-4, label column 0.
#
#   A        1        drawn row 1   (own level 0)
#     a1     2        drawn row 2   (own level 1)
#   B        3        drawn row 3   (own level 0)
#     b1     4        drawn row 4   (own level 1)
PARENTS = pd.DataFrame(
    {"x": [1, 2, 3, 4]},
    index=pd.MultiIndex.from_tuples(
        [("A", None), ("A", "a1"), ("B", None), ("B", "b1")]
    ),
)

FLAT = pd.DataFrame(
    {"Q3": [5, 12], "Q4": [11, 3], "name": ["Apple", "Bread"]},
    index=pd.Index(["a", "b"], name="Q4"),
)


def _draw(frame, **kwargs):
    fig, ax = plt.subplots()
    ax.axis("off")
    table = mtl.table(frame, ax=ax, **kwargs)
    return fig, table


@pytest.fixture
def named():
    fig, table = _draw(NAMED)
    yield table
    plt.close(fig)


@pytest.fixture
def pivot():
    fig, table = _draw(NAMED, rows=mtl.label_columns)
    yield table
    plt.close(fig)


@pytest.fixture
def parents():
    fig, table = _draw(PARENTS, rows=mtl.indented_rows)
    yield table
    plt.close(fig)


@pytest.fixture
def flat():
    fig, table = _draw(FLAT)
    yield table
    plt.close(fig)


def test_layouts_as_drawn(named, pivot, parents):
    # the drawn positions the expected cells below are worked out from
    assert [named.spec.drawn_row(i) for i in range(4)] == [3, 4, 6, 7]
    assert named.spec.title_rows() == [2, 5]
    assert named.spec.n_header == 2
    assert named.spec.n_label_cols == 1
    assert pivot.spec.n_label_cols == 2
    assert [pivot.spec.drawn_row(i) for i in range(4)] == [2, 3, 4, 5]
    assert pivot.spec.drawn_col(0) == 2
    assert [parents.spec.drawn_row(i) for i in range(4)] == [1, 2, 3, 4]
    assert parents.spec.n_label_cols == 1


# --- 1. row side: pd.col names a data column or a row-index level -------------


@needs_col
def test_loc_level_name(named):
    selection = named.loc[pd.col("region") == "South"]
    assert selection.rows == [6, 7]
    assert selection.cols == [1, 2, 3]


@needs_col
def test_loc_level_name_with_column_key(named):
    selection = named.loc[pd.col("city") == "Oslo", ("2025", "H1")]
    assert selection.positions == ((3, 1), (7, 1))


@needs_col
def test_loc_level_and_data_column(named):
    # North rows with 2025 H1 above 2: Bergen (5) only
    selection = named.loc[(pd.col("region") == "North") & (pd.col(("2025", "H1")) > 2)]
    assert selection.rows == [4]


@needs_col
def test_rows_level_name(named):
    selection = named.rows[pd.col("city") == "Rome"]
    assert selection.positions == ((6, 0), (6, 1), (6, 2), (6, 3))


@needs_col
def test_labels_level_name(named):
    assert named.labels[pd.col("city") == "Oslo"].positions == ((3, 0), (7, 0))


@needs_col
def test_unnamed_levels_are_numbers():
    frame = NAMED.rename_axis(index=[None, None])
    fig, table = _draw(frame)
    assert table.loc[pd.col(1) == "Oslo", ("2026", "H1")].positions == ((3, 3), (7, 3))
    plt.close(fig)


@needs_col
def test_name_of_level_and_column_raises(flat):
    with pytest.raises(ValueError, match="both"):
        flat.loc[pd.col("Q4") > 5]


@needs_col
def test_unambiguous_name_next_to_ambiguous_one(flat):
    # "Q4" is both, but this expression does not use it
    assert flat.loc[pd.col("Q3") > 6, "Q3"].positions == ((2, 1),)


@needs_col
def test_unknown_name_raises(named):
    with pytest.raises(ValueError, match="'town'.*region.*city"):
        named.loc[pd.col("town") == "Oslo"]


@needs_col
def test_where_level_name(named):
    selection = named.loc[:, :].where(pd.col("city") == "Oslo")
    assert selection.positions == ((3, 1), (3, 2), (3, 3), (7, 1), (7, 2), (7, 3))


@needs_col
def test_where_level_name_on_part_of_the_rows(named):
    selection = named.loc[["North"], ("2025", "H2")].where(pd.col("city") == "Bergen")
    assert selection.positions == ((4, 2),)


# --- 2. header side: pd.col names a column level -------------------------------


@needs_col
def test_header_level_expression(named):
    selection = named.header[:, pd.col("year") == "2026"]
    assert selection.positions == ((0, 3), (1, 3))


@needs_col
def test_header_level_expression_one_level(named):
    assert named.header[1, pd.col("half") == "H2"].positions == ((1, 2),)


@needs_col
def test_loc_column_level_expression(named):
    selection = named.loc[:, pd.col("half") == "H1"]
    assert selection.rows == [3, 4, 6, 7]
    assert selection.cols == [1, 3]


@needs_col
def test_loc_both_positions_by_level(named):
    selection = named.loc[pd.col("region") == "North", pd.col("year") == "2025"]
    assert selection.positions == ((3, 1), (3, 2), (4, 1), (4, 2))


@needs_col
def test_column_expression_on_unnamed_flat_columns():
    frame = FLAT.rename_axis(index=None)
    fig, table = _draw(frame)
    assert table.loc[:, pd.col(0) == "Q4"].cols == [2]
    plt.close(fig)


@needs_col
def test_column_expression_unknown_level_raises(named):
    with pytest.raises(ValueError, match="column level.*year.*half"):
        named.loc[:, pd.col("2025") > 1]
    with pytest.raises(ValueError, match="column level"):
        named.header[0, pd.col("Q4") > 1]


def test_column_function_still_gets_the_data(named):
    selection = named.loc[:, lambda d: d.columns.get_level_values("half") == "H1"]
    assert selection.cols == [1, 3]


# --- 3. set operations ----------------------------------------------------------


def test_union(named):
    row = named.loc[("North", "Oslo")]
    col = named.loc[:, ("2026", "H1")]
    union = row | col
    assert union.positions == ((3, 1), (3, 2), (3, 3), (4, 3), (6, 3), (7, 3))
    assert union.table is named


def test_intersection(named):
    row = named.loc[("North", "Oslo")]
    col = named.loc[:, ("2026", "H1")]
    assert (row & col).positions == ((3, 3),)
    assert (col & row).positions == ((3, 3),)


def test_difference(named):
    row = named.loc[("North", "Oslo")]
    col = named.loc[:, ("2026", "H1")]
    assert (col - row).positions == ((4, 3), (6, 3), (7, 3))
    assert (row - col).positions == ((3, 1), (3, 2))


def test_set_operations_across_regions(named):
    # header cells and body cells in one selection
    both = named.header[1, ("2025", "H2")] | named.loc[:, ("2025", "H2")]
    assert both.positions == ((1, 2), (3, 2), (4, 2), (6, 2), (7, 2))


def test_union_has_gaps(named):
    union = named.loc[("North", "Oslo")] | named.loc[:, ("2026", "H1")]
    # row 3 is one block; column 3 below it is the second (title row 5 does not split)
    assert union.blocks() == [
        ((3, 1), (3, 2), (3, 3)),
        ((4, 3), (6, 3), (7, 3)),
    ]


def test_difference_can_be_empty(named):
    row = named.loc[("North", "Oslo")]
    assert len(row - row) == 0


def test_set_operation_of_two_tables_raises(named):
    fig, other = _draw(NAMED)
    with pytest.raises(ValueError, match="same table"):
        _ = named.loc[("North", "Oslo")] | other.loc[("North", "Oslo")]
    plt.close(fig)


def test_set_operation_with_other_type_raises(named):
    with pytest.raises(TypeError):
        _ = named.loc[("North", "Oslo")] | [(3, 1)]


def test_set_operations_on_a_spec(named):
    spec = named.spec
    union = keys.cells(spec, (0, 0)) | keys.cells(spec, (1, 0))
    assert union.positions == ((0, 0), (1, 0))
    assert type(union) is Cells  # not bound to a table


# --- 4. titles by key, header levels by name, labels of one level --------------


def test_titles_still_select_all(named):
    assert named.titles.rows == [2, 5]


def test_titles_by_key(named):
    assert named.titles["South"].positions == ((5, 0), (5, 1), (5, 2), (5, 3))
    assert named.titles[["North", "South"]].rows == [2, 5]


def test_titles_by_function(named):
    assert named.titles[lambda labels: labels.str.startswith("N")].rows == [2]


def test_titles_by_mask(named):
    assert named.titles[[False, True]].rows == [5]


def test_titles_unknown_key_raises(named):
    with pytest.raises(KeyError, match="West"):
        named.titles["West"]


def test_titles_key_result_is_a_plain_selection(named):
    selection = named.titles["North"]
    assert type(selection) is grid.Selection
    assert selection.table is named


def test_header_level_by_name(named):
    assert named.header["year", :].positions == ((0, 1), (0, 2), (0, 3))
    assert named.header["half"].positions == ((1, 1), (1, 2), (1, 3))


def test_header_levels_by_names(named):
    selection = named.header[["year", "half"], ("2026", "H1")]
    assert selection.positions == ((0, 3), (1, 3))


def test_header_level_unknown_name_raises(named):
    with pytest.raises(KeyError, match="'quarter'.*year.*half"):
        named.header["quarter", :]


def test_labels_level_columns_layout(pivot):
    assert pivot.labels[:, "city"].positions == ((2, 1), (3, 1), (4, 1), (5, 1))
    assert pivot.labels[("South", "Rome"), 0].positions == ((4, 0),)
    assert pivot.labels["North", "city"].positions == ((2, 1), (3, 1))


def test_labels_full_row_key_is_not_a_level(pivot):
    # a 2-tuple that is a full row key selects the row, as before
    assert pivot.labels[("North", "Oslo")].positions == ((2, 0), (2, 1))


@needs_col
def test_labels_level_with_expression(pivot):
    selection = pivot.labels[pd.col("city") == "Oslo", "region"]
    assert selection.positions == ((2, 0), (5, 0))


def test_labels_level_one_label_column(parents):
    # one label column: the rows whose own label is of that level
    assert parents.labels[:, 0].positions == ((1, 0), (3, 0))
    assert parents.labels[:, 1].positions == ((2, 0), (4, 0))


def test_labels_level_titles_layout(named):
    # the cities are drawn in the label column, the regions as title rows
    assert named.labels[:, "city"].positions == ((3, 0), (4, 0), (6, 0), (7, 0))
    assert named.labels[:, "region"].positions == ()


def test_labels_level_errors(pivot):
    with pytest.raises(KeyError, match="'town'"):
        pivot.labels[:, "town"]
    with pytest.raises(IndexError, match="level 2"):
        pivot.labels[:, 2]


# --- iter_cells -------------------------------------------------------------------


def test_iter_cells_in_reading_order(named):
    # selection order is column 3 first, then row 3; reading order is row by row
    selection = named.loc[:, ("2026", "H1")] | named.loc[("North", "Oslo")]
    cells = list(selection.iter_cells())
    assert [c.positions for c in cells] == [
        ((3, 1),),
        ((3, 2),),
        ((3, 3),),
        ((4, 3),),
        ((6, 3),),
        ((7, 3),),
    ]


def test_iter_cells_gives_plain_selections_of_the_table(named):
    cells = list(named.titles["South"].iter_cells())
    assert len(cells) == 4
    assert all(type(c) is grid.Selection for c in cells)
    assert all(c.table is named and c.spec is named.spec for c in cells)
    assert cells[0].one() == (5, 0)


def test_iter_cells_values(named):
    values = [c.values[0] for c in named.loc[("South", "Rome")].iter_cells()]
    assert values[:2] == [3, 6]
    assert np.isnan(values[2])


def test_iter_cells_of_an_empty_selection(named):
    row = named.loc[("North", "Oslo")]
    assert list((row - row).iter_cells()) == []
