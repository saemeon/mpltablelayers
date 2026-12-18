"""Selections by condition: functions, ``pd.col`` expressions and masks, as pandas.

Expected cells are worked out by hand from the drawn layouts below.
"""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import mpltablelayers as mtl
from mpltablelayers._select import keys

matplotlib.use("Agg")

needs_col = pytest.mark.skipif(
    not hasattr(pd, "col"), reason="pd.col needs pandas 3 (Python 3.11 or later)"
)

# Flat table: header row 0, label column 0.
#
#          Q3    Q4   name          drawn col 1, 2, 3
#   a       5    11   Apple pie     drawn row 1
#   b      12     3   Bread         drawn row 2
#   c       8    20   Cake          drawn row 3
#   d     NaN     7   Apple tart    drawn row 4
FLAT = pd.DataFrame(
    {
        "Q3": [5, 12, 8, np.nan],
        "Q4": [11, 3, 20, 7],
        "name": ["Apple pie", "Bread", "Cake", "Apple tart"],
    },
    index=["a", "b", "c", "d"],
)

# MultiIndex rows and columns: header rows 0-1, a title row per region (2, 5),
# label column 0.
#
#                     2025 H1  2025 H2  2026 H1     drawn col 1, 2, 3
#   North  (title)                                  drawn row 2
#   North  Oslo          1        4        7        drawn row 3
#   North  Bergen        5        2        8        drawn row 4
#   South  (title)                                  drawn row 5
#   South  Rome          3        6      NaN        drawn row 6
#   South  Oslo          9        0        2        drawn row 7
MULTI = pd.DataFrame(
    [[1, 4, 7], [5, 2, 8], [3, 6, np.nan], [9, 0, 2]],
    index=pd.MultiIndex.from_tuples(
        [("North", "Oslo"), ("North", "Bergen"), ("South", "Rome"), ("South", "Oslo")]
    ),
    columns=pd.MultiIndex.from_tuples([("2025", "H1"), ("2025", "H2"), ("2026", "H1")]),
)


def _draw(frame):
    fig, ax = plt.subplots()
    ax.axis("off")
    table = mtl.table(frame, ax=ax)
    return fig, table


@pytest.fixture
def flat():
    fig, table = _draw(FLAT)
    yield table
    plt.close(fig)


@pytest.fixture
def multi():
    fig, table = _draw(MULTI)
    yield table
    plt.close(fig)


def test_layouts_as_drawn(flat, multi):
    # the drawn positions the expected cells below are worked out from
    assert flat.loc["d", "name"].one() == (4, 3)
    assert multi.spec.n_header == 2
    assert [multi.spec.drawn_row(i) for i in range(4)] == [3, 4, 6, 7]
    assert multi.loc[("South", "Oslo"), ("2026", "H1")].one() == (7, 3)


# --- loc, row position --------------------------------------------------------


def test_loc_function_rows(flat):
    assert flat.loc[lambda d: d["Q4"] > 10, "Q4"].positions == ((1, 2), (3, 2))


def test_loc_function_returns_labels(flat):
    assert flat.loc[lambda d: d.index[:2], "Q4"].positions == ((1, 2), (2, 2))


def test_loc_function_for_whole_key(flat):
    selection = flat.loc[lambda d: (d["Q4"] > 10, ["Q3"])]
    assert selection.positions == ((1, 1), (3, 1))


def test_loc_function_row_only(flat):
    selection = flat.loc[lambda d: d["Q4"] < 5]
    assert selection.positions == ((2, 1), (2, 2), (2, 3))


def test_loc_series_mask_still_works(flat):
    mask = flat.data["Q4"] > 10
    assert flat.loc[mask, "Q4"].positions == ((1, 2), (3, 2))


@needs_col
def test_loc_expression(flat):
    assert flat.loc[pd.col("Q4") > 10, "Q4"].positions == ((1, 2), (3, 2))


@needs_col
@pytest.mark.parametrize(
    ("expr", "rows"),
    [
        (lambda: pd.col("name").str.contains("Apple"), [1, 4]),
        (lambda: pd.col("Q3") > 6, [2, 3]),  # NaN compares False
        (lambda: pd.col("Q4") == pd.col("Q4").max(), [3]),
        (lambda: (pd.col("Q4") > 5) & ~(pd.col("Q3") > 10), [1, 3, 4]),
    ],
)
def test_loc_expression_row_only(flat, expr, rows):
    selection = flat.loc[expr()]
    assert selection.rows == rows
    assert selection.cols == [1, 2, 3]


@needs_col
def test_loc_expression_missing_column(flat):
    with pytest.raises(ValueError, match="Column 'Q9' not found"):
        flat.loc[pd.col("Q9") > 1]


# --- loc, column position -----------------------------------------------------


def test_loc_function_columns(flat):
    selection = flat.loc[:, lambda d: d.columns.str.startswith("Q")]
    assert selection.rows == [1, 2, 3, 4]
    assert selection.cols == [1, 2]


def test_loc_function_both_positions(flat):
    selection = flat.loc[lambda d: d["Q4"] > 10, lambda d: ["name"]]
    assert selection.positions == ((1, 3), (3, 3))


@needs_col
def test_loc_expression_in_column_position_names_a_level(flat):
    # in the column position pd.col names a column level, not a data column
    with pytest.raises(ValueError, match="no column level"):
        flat.loc[:, pd.col("Q4") > 10]


# --- MultiIndex rows and columns ----------------------------------------------


@needs_col
def test_multi_expression_full_key(multi):
    selection = multi.loc[pd.col(("2025", "H1")) > 4, ("2026", "H1")]
    assert selection.positions == ((4, 3), (7, 3))


@needs_col
def test_multi_expression_partial_column_key(multi):
    selection = multi.loc[pd.col(("2025", "H1")) > 4, "2025"]
    assert selection.positions == ((4, 1), (4, 2), (7, 1), (7, 2))


@needs_col
def test_multi_expression_on_top_level_frame(multi):
    # max over 2025 H1 and H2: Oslo 4, Bergen 5, Rome 6, Oslo (South) 9
    selection = multi.loc[pd.col("2025").max(axis=1) > 6]
    assert selection.positions == ((7, 1), (7, 2), (7, 3))


@needs_col
def test_multi_expression_top_level_raises(multi):
    with pytest.raises(ValueError, match="one value per row"):
        multi.loc[pd.col("2025") > 2]


def test_multi_function_on_row_level(multi):
    selection = multi.loc[
        lambda d: d.index.get_level_values(1) == "Oslo", ("2025", "H2")
    ]
    assert selection.positions == ((3, 2), (7, 2))


def test_multi_function_columns(multi):
    selection = multi.loc[:, lambda d: d.columns.get_level_values(1) == "H1"]
    assert selection.rows == [3, 4, 6, 7]
    assert selection.cols == [1, 3]


# --- rows, header, labels -----------------------------------------------------


def test_rows_function(flat):
    assert flat.rows[lambda d: d["Q4"] < 5].positions == (
        (2, 0), (2, 1), (2, 2), (2, 3),
    )  # fmt: skip


@needs_col
def test_rows_expression(flat):
    selection = flat.rows[pd.col("Q4") > 10]
    assert selection.rows == [1, 3]
    assert selection.cols == [0, 1, 2, 3]


@needs_col
def test_rows_expression_multi(multi):
    selection = multi.rows[pd.col(("2026", "H1")).isna()]
    assert selection.positions == ((6, 0), (6, 1), (6, 2), (6, 3))


def test_header_function(flat):
    selection = flat.header[0, lambda d: d.columns.str.startswith("Q")]
    assert selection.positions == ((0, 1), (0, 2))


def test_header_function_multi(multi):
    selection = multi.header[1, lambda d: d.columns.get_level_values(0) == "2025"]
    assert selection.positions == ((1, 1), (1, 2))


@needs_col
def test_header_expression_names_a_level(flat):
    with pytest.raises(ValueError, match="no column level"):
        flat.header[0, pd.col("Q4") > 10]


@needs_col
def test_labels_expression(multi):
    assert multi.labels[pd.col(("2025", "H1")) > 4].positions == ((4, 0), (7, 0))


# --- keys we cannot use raise -------------------------------------------------


def test_function_mask_of_wrong_length_raises(flat):
    with pytest.raises(IndexError, match="one value per data row"):
        flat.loc[lambda d: np.array([True, False]), "Q4"]


def test_iloc_function(flat):
    # pandas calls the function with the data, not with positions
    selection = flat.iloc[lambda d: (d["Q4"] > 10).to_numpy(), 1]
    assert selection.positions == ((1, 2), (3, 2))
    assert flat.iloc[:, lambda d: [0, 2]].cols == [1, 3]
    assert flat.iloc[lambda d: ([len(d) - 1], [0])].positions == ((4, 1),)


@needs_col
def test_iloc_expression_raises(flat):
    with pytest.raises(TypeError, match="use .loc"):
        flat.iloc[pd.col("Q4") > 10]


def test_function_without_data_raises(flat):
    with pytest.raises(TypeError, match="needs the data"):
        keys.loc(flat.spec, lambda d: d["Q4"] > 10)
    with pytest.raises(TypeError, match="needs the data"):
        keys.rows(flat.spec, lambda d: d["Q4"] > 10)
    with pytest.raises(TypeError, match="needs the data"):
        keys.header(flat.spec, (0, lambda d: d.columns))
    with pytest.raises(TypeError, match="needs the data"):
        keys.iloc(flat.spec, lambda d: [0])


# --- Selection.where ----------------------------------------------------------


@needs_col
def test_where_expression_is_a_row_condition(flat):
    selection = flat.loc[:, ["Q3", "Q4"]].where(pd.col("Q4") > 10)
    assert selection.positions == ((1, 1), (1, 2), (3, 1), (3, 2))


def test_where_series_is_a_row_condition(flat):
    selection = flat.loc[:, "Q4"].where(flat.data["Q4"] > 10)
    assert selection.positions == ((1, 2), (3, 2))


def test_where_function_returning_series(flat):
    selection = flat.loc[:, ["Q4"]].where(lambda d: d["Q4"] < 10)
    assert selection.positions == ((2, 2), (4, 2))


def test_where_function_returning_frame_is_a_cell_mask(flat):
    # Q3 max 12 at b; Q4 max 20 at c
    selection = flat.loc[:, ["Q3", "Q4"]].where(lambda d: d == d.max())
    assert selection.positions == ((2, 1), (3, 2))


def test_where_frame_is_a_cell_mask(flat):
    # Q3 > 8: b (NaN is False); Q4 > 8: a, c
    selection = flat.loc[:, ["Q3", "Q4"]].where(flat.data[["Q3", "Q4"]] > 8)
    assert selection.positions == ((1, 2), (2, 1), (3, 2))


def test_where_array_is_a_cell_mask(flat):
    mask = np.array([[True, False], [False, False], [False, True], [False, False]])
    selection = flat.loc[:, ["Q3", "Q4"]].where(mask)
    assert selection.positions == ((1, 1), (3, 2))


def test_where_chained_sees_only_selected_cells(flat):
    # first: Q3 a, c; Q4 a, b, d. Then the max of what is left: Q3 8 at c, Q4 11
    # at a (20 at c is no longer selected)
    selection = (
        flat.loc[:, ["Q3", "Q4"]]
        .where(flat.data[["Q3", "Q4"]] < 12)
        .where(lambda d: d == d.max())
    )
    assert selection.positions == ((1, 2), (3, 1))


@needs_col
def test_where_row_condition_keeps_label_cells(flat):
    selection = flat.rows[:].where(pd.col("Q4") > 10)
    assert selection.rows == [1, 3]
    assert selection.cols == [0, 1, 2, 3]


@needs_col
def test_where_drops_header_cells(flat):
    selection = flat.cells[:, :].where(pd.col("Q4") > 10)
    assert selection.positions == (
        (1, 0), (1, 1), (1, 2), (1, 3), (3, 0), (3, 1), (3, 2), (3, 3),
    )  # fmt: skip


def test_where_keeps_the_table(flat):
    assert flat.loc[:, "Q4"].where(lambda d: d["Q4"] > 10).table is flat


@needs_col
def test_where_multi_full_key(multi):
    selection = multi.loc[:, "2025"].where(pd.col(("2025", "H1")) > 4)
    assert selection.positions == ((4, 1), (4, 2), (7, 1), (7, 2))


def test_where_multi_cell_mask(multi):
    assert multi.loc[:, :].where(lambda d: d.isna()).positions == ((6, 3),)


def test_where_multi_row_function(multi):
    # row max: Oslo 7, Bergen 8, Rome 6, Oslo (South) 9
    selection = multi.loc[:, :].where(lambda d: d.max(axis=1) > 7)
    assert selection.rows == [4, 7]
    assert selection.cols == [1, 2, 3]


@needs_col
def test_where_multi_top_level_raises(multi):
    # pandas' where gives all NaN here, silently
    with pytest.raises(ValueError, match="one value per row"):
        multi.loc[:, :].where(pd.col("2025") > 2)


@needs_col
def test_where_expression_on_unselected_column_raises(flat):
    # as pandas: the condition sees the selected data only
    with pytest.raises(ValueError, match="Column 'Q3' not found"):
        flat.loc[:, "Q4"].where(pd.col("Q3") > 5)


def test_where_series_without_shared_label_raises(flat):
    cond = pd.Series([True, False], index=["x", "y"])
    with pytest.raises(ValueError, match="no label"):
        flat.loc[:, "Q4"].where(cond)


def test_where_frame_without_shared_column_raises(flat):
    cond = pd.DataFrame({"Z": [True] * 4}, index=FLAT.index)
    with pytest.raises(ValueError, match="no label"):
        flat.loc[:, ["Q3", "Q4"]].where(cond)


def test_where_non_boolean_raises(flat):
    with pytest.raises(ValueError, match="boolean"):
        flat.loc[:, "Q4"].where(lambda d: d["Q4"] * 2)


def test_where_array_of_wrong_shape_raises(flat):
    with pytest.raises(ValueError, match="shape"):
        flat.loc[:, ["Q3", "Q4"]].where(np.array([True, False, True, False]))


def test_where_without_body_cells_raises(flat):
    with pytest.raises(ValueError, match="no body cell"):
        flat.header[0, :].where(lambda d: d > 0)


def test_where_missing_label_is_false(flat):
    # as pandas' where: b and d are not in the condition
    cond = pd.Series([True, True, False], index=["a", "c", "x"])
    assert flat.loc[:, "Q4"].where(cond).positions == ((1, 2), (3, 2))


def test_where_nullable_boolean_na_is_false(flat):
    cond = pd.Series([True, pd.NA, True, False], index=FLAT.index, dtype="boolean")
    assert flat.loc[:, "Q4"].where(cond).positions == ((1, 2), (3, 2))


def test_where_repeated_row_labels():
    # rows a, b, b, c: drawn rows 1-4; the mask is built on t.data
    frame = pd.DataFrame({"v": [1, 5, 2, 7]}, index=["a", "b", "b", "c"])
    fig, table = _draw(frame)
    try:
        selection = table.loc[:, "v"].where(table.data["v"] > 3)
        assert selection.positions == ((2, 1), (4, 1))
        assert table.loc["b", "v"].where(lambda d: d["v"] < 3).positions == ((3, 1),)
    finally:
        plt.close(fig)


# --- layers on a selection with gaps ------------------------------------------


def _cells_of(layer):
    # the cells of each shape the layer draws
    parts = getattr(layer, "layers", [layer])
    return [part.selection.positions for part in parts]


def _extent(layer):
    layer.artist.figure.canvas.draw()
    return layer.artist.get_window_extent()


def test_blocks(flat, multi):
    assert flat.loc[["a", "c"], "Q4"].blocks() == [((1, 2),), ((3, 2),)]
    assert flat.loc[:, ["Q3", "name"]].blocks() == [
        ((1, 1), (2, 1), (3, 1), (4, 1)),
        ((1, 3), (2, 3), (3, 3), (4, 3)),
    ]
    assert len(flat.loc[["a", "b"], ["Q3", "Q4"]].blocks()) == 1
    assert flat.loc[["b", "a"], "Q4"].blocks() == [((2, 2), (1, 2))]  # order kept
    # title row 5 between data rows 4 and 6 does not split a block
    assert len(multi.loc[:, ("2025", "H1")].blocks()) == 1
    assert len(multi.loc[[("North", "Oslo"), ("South", "Rome")], "2025"].blocks()) == 2


def test_blocks_of_an_l(flat):
    # row 2 covers column 1 but not column 2: the block of row 1 stops there
    selection = flat.loc[:, ["Q3", "Q4"]].where(
        np.array([[True, True], [True, False], [False, False], [False, False]])
    )
    assert selection.blocks() == [((1, 1), (1, 2)), ((2, 1),)]


def test_blocks_in_reading_order(flat):
    # cells:  (1,1) (1,2)        first block: row 1 grows right to (1,2); row 2
    #         (2,1) (2,2) (2,3)  covers columns 1-2 too, so the block grows down;
    #               (3,2)        (2,3) and (3,2) are left over
    mask = np.array(
        [
            [True, True, False],
            [True, True, True],
            [False, True, False],
            [False, False, False],
        ]
    )
    selection = flat.loc[:, :].where(mask)
    assert selection.blocks() == [
        ((1, 1), (1, 2), (2, 1), (2, 2)),
        ((2, 3),),
        ((3, 2),),
    ]


@pytest.mark.parametrize("name", ["shade", "outline", "rule"])
@pytest.mark.parametrize(
    ("per", "expected"),
    [
        ("block", [((1, 1), (1, 2)), ((3, 1),)]),
        ("cell", [((1, 1),), ((1, 2),), ((3, 1),)]),
        ("box", [((1, 1), (1, 2), (3, 1))]),
    ],
)
def test_layer_per(flat, name, per, expected):
    selection = flat.loc[:, ["Q3", "Q4"]].where(
        np.array([[True, True], [False, False], [True, False], [False, False]])
    )
    assert _cells_of(getattr(selection, name)(per=per)) == expected


@pytest.mark.parametrize("name", ["shade", "outline", "rule"])
def test_layer_default_is_per_block(flat, name):
    layer = getattr(flat.loc[["a", "c"], "Q4"], name)()
    assert _cells_of(layer) == [((1, 2),), ((3, 2),)]


@pytest.mark.parametrize("name", ["shade", "outline", "rule"])
def test_layer_draws_one_shape_without_gaps(flat, multi, name):
    assert _cells_of(getattr(flat.loc[["a", "b"], "Q4"], name)()) == [((1, 2), (2, 2))]
    assert len(_cells_of(getattr(multi.loc[:, ("2025", "H1")], name)())) == 1


@pytest.mark.parametrize("name", ["shade", "rule"])
def test_layer_unknown_per_raises(flat, name):
    with pytest.raises(ValueError, match="per 'region'"):
        getattr(flat.loc[["a", "c"], "Q4"], name)(per="region")


def test_shade_on_gaps_leaves_the_gap_free(flat):
    group = flat.loc[["a", "c"], "Q4"].shade()
    gap = flat.loc["b", "Q4"].get_window_extent()
    for layer in group.layers:
        box = _extent(layer)
        assert box.y1 <= gap.y0 + 0.5 or box.y0 >= gap.y1 - 0.5


def _corners(layer):
    layer.artist.figure.canvas.draw()
    path = layer.artist.get_path()
    loops, loop = [], []
    for vertex, code in path.iter_segments():
        if code == path.MOVETO:
            loop = [tuple(np.round(vertex, 3))]
            loops.append(loop)
        elif code == path.LINETO:
            loop.append(tuple(np.round(vertex, 3)))
    return loops


def _box(table, row, col):
    extent = table.cells[row, col].get_window_extent()
    return extent.x0, extent.y0, extent.x1, extent.y1


def test_outline_region_follows_steps(flat):
    # an L of (1,1) (1,2) (2,1): six corners
    selection = flat.loc[:, ["Q3", "Q4"]].where(
        np.array([[True, True], [True, False], [False, False], [False, False]])
    )
    layer = selection.outline(per="region")
    loops = _corners(layer)
    ax0, _, ax1, ay1 = _box(flat, 1, 1)
    _, by0, bx1, _ = _box(flat, 1, 2)
    _, cy0, _, _ = _box(flat, 2, 1)
    expected = [(ax0, cy0), (ax1, cy0), (ax1, by0), (bx1, by0), (bx1, ay1), (ax0, ay1)]
    assert len(loops) == 1
    assert len(loops[0]) == 6
    assert set(loops[0]) == {tuple(np.round(p, 3)) for p in expected}


def test_outline_region_of_a_rectangle_is_the_box(flat):
    layer = flat.loc[["a", "b"], ["Q3", "Q4"]].outline(per="region")
    assert type(layer.artist).__name__ == "Rectangle"


def test_outline_region_cells_touching_at_a_corner(flat):
    selection = flat.loc[:, ["Q3", "Q4"]].where(
        np.array([[True, False], [False, True], [False, False], [False, False]])
    )
    loops = _corners(selection.outline(per="region"))
    assert [len(loop) for loop in loops] == [4, 4]


def test_outline_region_with_a_hole(flat):
    # a ring of 8 cells around (2,2): the outer loop and the hole
    mask = np.ones((3, 3), dtype=bool)
    mask[1, 1] = False
    selection = flat.loc[["a", "b", "c"], :].where(mask)
    loops = _corners(selection.outline(per="region"))
    assert [len(loop) for loop in loops] == [4, 4]
    x0, y0, x1, y1 = _box(flat, 2, 2)
    assert set(loops[1]) == {
        tuple(np.round(p, 3)) for p in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    }


def test_outline_region_pad(flat):
    selection = flat.loc[["a", "c"], "Q4"]
    loops = _corners(selection.outline(per="region", pad=3))
    x0, y0, x1, y1 = _box(flat, 1, 2)
    grow = 3 * flat.artist.figure.dpi / 72
    assert tuple(np.round((x0 - grow, y0 - grow), 3)) in loops[0]
    assert tuple(np.round((x1 + grow, y1 + grow), 3)) in loops[0]


def test_outline_region_follows_a_resize(flat):
    layer = flat.loc[["a", "c"], "Q4"].outline(per="region")
    before = _corners(layer)
    flat.artist.figure.set_size_inches(8, 6)
    after = _corners(layer)
    x0, y0, _, _ = _box(flat, 1, 2)
    assert before != after
    assert tuple(np.round((x0, y0), 3)) in after[0]


def test_outline_region_needs_kind_box(flat):
    with pytest.raises(ValueError, match="region"):
        flat.loc[["a", "c"], "Q4"].outline("round", per="region")


def test_outline_round_on_gaps(flat):
    group = flat.loc[["a", "c"], "Q4"].outline("round")
    assert _cells_of(group) == [((1, 2),), ((3, 2),)]


def test_heat_on_where_result(flat):
    group = flat.loc[:, "Q4"].where(lambda d: d["Q4"] > 10).heat()
    assert _cells_of(group) == [((1, 2),), ((3, 2),)]


def test_data_bars_on_where_result(flat):
    group = flat.loc[:, "Q4"].where(lambda d: d["Q4"] > 10).data_bars()
    cells = {p for part in group.layers for p in part.selection.positions}
    assert cells == {(1, 2), (3, 2)}


def test_span_on_gaps_raises(flat):
    with pytest.raises(ValueError, match="gaps"):
        flat.loc[["a", "c"], "Q4"].span()


# verbs with per= whose shapes are a text: one annotation or badge per part
_TEXT_VERBS = {
    "annotate": lambda selection, **kw: selection.annotate("x", **kw),
    "add_badge": lambda selection, **kw: selection.add_badge("new", **kw),
}


@pytest.mark.parametrize("name", list(_TEXT_VERBS))
@pytest.mark.parametrize(
    ("per", "expected"),
    [
        ("block", [((1, 1), (1, 2)), ((3, 1),)]),
        ("cell", [((1, 1),), ((1, 2),), ((3, 1),)]),
        ("box", [((1, 1), (1, 2), (3, 1))]),
    ],
)
def test_text_verb_per(flat, name, per, expected):
    selection = flat.loc[:, ["Q3", "Q4"]].where(
        np.array([[True, True], [False, False], [True, False], [False, False]])
    )
    assert _cells_of(_TEXT_VERBS[name](selection, per=per)) == expected


@pytest.mark.parametrize("name", list(_TEXT_VERBS))
def test_text_verb_default_is_per_block(flat, name):
    layer = _TEXT_VERBS[name](flat.loc[["a", "c"], "Q4"])
    assert _cells_of(layer) == [((1, 2),), ((3, 2),)]
    assert [type(part).__name__ for part in layer.layers] == [
        type(layer.layers[0]).__name__
    ] * 2


@pytest.mark.parametrize("name", list(_TEXT_VERBS))
def test_text_verb_on_a_rectangle_is_one_layer_as_before(flat, name):
    # a rectangle is one block: the same single layer as without per=
    selection = flat.loc[["a", "b"], ["Q3", "Q4"]]
    layer = _TEXT_VERBS[name](selection)
    assert type(layer).__name__ in ("LinkLayer", "TextLayer")
    assert layer.selection.positions == selection.positions
    for per in ("block", "box"):
        again = _TEXT_VERBS[name](selection, per=per)
        assert type(again) is type(layer)
        assert again.selection.positions == selection.positions


@pytest.mark.parametrize("name", list(_TEXT_VERBS))
def test_text_verb_per_cell_puts_each_text_on_its_cell(flat, name):
    group = _TEXT_VERBS[name](flat.loc[["a", "c"], "Q4"], per="cell")
    texts = [part.artist for part in group.layers]
    flat.artist.figure.canvas.draw()
    for text, row in zip(texts, ["a", "c"], strict=True):
        cell = flat.loc[row, "Q4"].get_window_extent()
        x, y = text.get_window_extent().get_points().mean(axis=0)
        if name == "annotate":
            assert cell.x0 < x < cell.x1
            assert cell.y0 < y < cell.y1
        else:  # a badge sits right of its cell, centred on it vertically
            assert x > cell.x1
            assert cell.y0 < y < cell.y1


@pytest.mark.parametrize("name", list(_TEXT_VERBS))
def test_text_verb_unknown_per_raises(flat, name):
    with pytest.raises(ValueError, match="per 'region'"):
        _TEXT_VERBS[name](flat.loc[["a", "c"], "Q4"], per="region")


def test_annotate_per_box_spans_the_gaps(flat):
    layer = flat.loc[["a", "c"], "Q4"].annotate("x", per="box")
    assert layer.selection.positions == ((1, 2), (3, 2))


def test_bracket_on_gaps_spans_the_box(flat):
    # group-only: one bracket over rows a to c, gap b included
    group = flat.loc[["a", "c"], "Q4"].add_bracket(text="g")
    assert len(group.layers) == 2
    flat.artist.figure.canvas.draw()
    line = group.layers[0].artist.get_window_extent()
    top = flat.loc["a", "Q4"].get_window_extent()
    bottom = flat.loc["c", "Q4"].get_window_extent()
    assert line.y1 == pytest.approx(top.y1, abs=1)
    assert line.y0 == pytest.approx(bottom.y0, abs=1)


@pytest.mark.parametrize("name", ["span", "add_bracket"])
def test_group_only_verbs_take_no_per(flat, name):
    with pytest.raises(TypeError, match="per"):
        getattr(flat.loc[["a", "b"], "Q4"], name)(per="cell")


def test_highlight_max_is_where_and_shade(flat):
    selection = flat.loc[:, ["Q3", "Q4"]]
    by_where = selection.where(lambda d: d == d.max()).positions
    group = selection.highlight_max()
    assert {p for part in group.layers for p in part.selection.positions} == set(
        by_where
    )
