"""Row layout from a row index; expected layouts worked out by hand."""

import dataclasses

import numpy as np
import pandas as pd
import pytest

from mpltablelayers._select import rows

SHOWCASE = [
    ("CPI total", None),
    ("Domestic goods and services", None),
    ("Domestic goods and services", "Goods"),
    ("Domestic goods and services", "Services"),
    ("Imported goods and services", ""),
    ("Core inflation", "Trimmed mean"),
    ("Core inflation", "Weighted median"),
]


def frame(keys, values=None) -> pd.DataFrame:
    """Return a one-column frame on the keys; values 1, 2, ... by default."""
    if values is None:
        values = [float(v) for v in range(1, len(keys) + 1)]
    return pd.DataFrame({"2025": values}, index=pd.MultiIndex.from_tuples(keys))


def layout_of(keys, values=None) -> tuple:
    layout = rows.RowLayout.from_frame(frame(keys, values))
    return (
        layout.labels,
        layout.levels,
        layout.parents,
        layout.title_rows,
        layout.empty_rows,
    )


def test_the_levels_nest_as_the_header_does():
    assert layout_of(SHOWCASE) == (
        [
            "CPI total",
            "Domestic goods and services",
            "Goods",
            "Services",
            "Imported goods and services",
            "Trimmed mean",
            "Weighted median",
        ],
        [0, 0, 1, 1, 0, 0, 0],
        [False, True, False, False, False, False, False],
        [(5, "Core inflation")],
        [],
    )


def test_none_from_from_tuples_is_nan_and_counts_as_a_filler():
    index = pd.MultiIndex.from_tuples(SHOWCASE)
    assert np.isnan(index[0][1])  # pandas stores None as NaN
    padded = pd.MultiIndex.from_tuples([("A",), ("A", "b")])  # pandas pads with NaN
    df = pd.DataFrame({"x": [1, 2]}, index=padded)
    layout = rows.RowLayout.from_frame(df)
    assert (layout.labels, layout.levels, layout.parents) == (
        ["A", "b"],
        [0, 1],
        [True, False],
    )


def test_a_title_stands_above_the_first_of_its_rows():
    assert layout_of([("Prices", "a"), ("Prices", "b"), ("Wages", "c")]) == (
        ["a", "b", "c"],
        [0, 0, 0],
        [False, False, False],
        [(0, "Prices"), (2, "Wages")],
        [],
    )


def test_a_title_comes_again_after_a_row_of_another_group():
    _, _, _, titles, _ = layout_of([("P", "a"), ("X", None), ("P", "b")])
    assert titles == [(0, "P"), (2, "P")]


def test_a_flat_index_is_drawn_as_given():
    df = pd.DataFrame({"x": [1, 2]}, index=pd.Index(["a", "    b"]))
    layout = rows.RowLayout.from_frame(df)
    assert (layout.labels, layout.levels, layout.parents, layout.title_rows) == (
        ["a", "    b"],
        [0, 0],
        [False, False],
        [],
    )


def test_keys_may_repeat_and_a_parent_is_the_nearest_row_above():
    keys = [
        ("Level", None),
        ("Goods", None),
        ("Goods", "Food"),
        ("Change", None),
        ("Goods", None),
        ("Goods", "Food"),
    ]
    assert layout_of(keys) == (
        ["Level", "Goods", "Food", "Change", "Goods", "Food"],
        [0, 0, 1, 0, 0, 1],
        [False, True, False, False, True, False],
        [],
        [],
    )


def test_a_repeated_parent_without_rows_below_is_no_parent():
    keys = [("Goods", None), ("Goods", "Food"), ("Goods", None)]
    _, _, parents, _, _ = layout_of(keys)
    assert parents == [True, False, False]


def test_a_label_starting_with_an_underscore_is_not_drawn():
    keys = [
        ("_a", "Goods", None),
        ("_a", "Goods", "Food"),
        ("_b", "Goods", None),
        ("Core", "Trimmed mean", None),
    ]
    assert layout_of(keys) == (
        ["Goods", "Food", "Goods", "Trimmed mean"],
        [0, 1, 0, 0],
        [True, False, False, False],
        [(3, "Core")],
        [],
    )


EMPTY = [("CPI", None), ("Goods", None), ("_", None), ("Oil", None)]


def test_a_row_without_label_and_values_is_an_empty_row():
    layout = rows.RowLayout.from_frame(frame(EMPTY, [1.0, 2.0, None, 3.0]))
    assert layout.empty_rows == [2]  # above "Oil", the third row of the data
    assert layout.labels == ["CPI", "Goods", "Oil"]
    assert list(layout.data["2025"]) == [1.0, 2.0, 3.0]
    assert list(layout.data.index.get_level_values(0)) == ["CPI", "Goods", "Oil"]


def test_an_empty_row_at_the_end_is_kept_below_the_last_row():
    # position 3 = len(data): an empty row after the last data row, e.g. a chart row
    keys = [EMPTY[0], EMPTY[1], EMPTY[3], EMPTY[2]]
    layout = rows.RowLayout.from_frame(frame(keys, [1.0, 2.0, 3.0, None]))
    assert (layout.labels, layout.empty_rows) == (["CPI", "Goods", "Oil"], [3])
    assert list(layout.data["2025"]) == [1.0, 2.0, 3.0]


def test_a_flat_index_keeps_an_empty_row_at_the_end():
    data = pd.DataFrame({"v": [1.0, 2.0, None, None]}, index=["a", "b", "", ""])
    layout = rows.RowLayout.from_frame(data)
    assert (layout.labels, layout.empty_rows) == (["a", "b"], [2, 2])


def test_empty_rows_at_the_start_and_in_a_row():
    keys = [("_", None), ("A", None), ("_1", ""), ("_2", None), ("B", None)]
    values = [None, 1.0, "", np.nan, 2.0]
    assert layout_of(keys, values) == (
        ["A", "B"],
        [0, 0],
        [False, False],
        [],
        [0, 1, 1],
    )


def test_a_row_with_a_drawn_label_or_a_value_is_no_empty_row():
    keys = [("A", None), ("B", None)]
    _, _, _, _, empty = layout_of(keys, [None, 1.0])
    assert empty == []
    with pytest.raises(ValueError, match="no label"):
        layout_of([("_", None), ("A", None)], [1.0, 2.0])


def test_a_flat_index_has_empty_rows_too():
    df = pd.DataFrame({"x": [1.0, None, 2.0]}, index=pd.Index(["a", "", "b"]))
    layout = rows.RowLayout.from_frame(df)
    assert (layout.labels, layout.empty_rows) == (["a", "b"], [1])


def test_pd_na_is_a_filler_of_an_empty_row():
    keys = [("A", None), ("_", None), ("B", None)]
    df = pd.DataFrame(
        {"x": pd.array([1, None, 2], dtype="Int64"), "y": ["p", pd.NA, "q"]},
        index=pd.MultiIndex.from_tuples(keys),
    )
    layout = rows.RowLayout.from_frame(df)
    assert (layout.labels, layout.empty_rows) == (["A", "B"], [1])
    assert list(layout.data["x"]) == [1, 2]


def test_a_frame_of_empty_rows_only_is_refused():
    # repeated "" labels without values are empty rows, so no row would be left
    df = pd.DataFrame("", index=["", "", ""], columns=["a", "b"])
    with pytest.raises(ValueError, match="every row is an empty row"):
        rows.RowLayout.from_frame(df)


@pytest.mark.parametrize(
    ("keys", "message"),
    [
        ([(None, "x")], "before a label"),
        ([("A", None, "b")], "before a label"),
        ([("A", "_b")], 'starting with "_" comes only before'),
        ([("A", "b"), ("A", None)], "must stand above"),
        ([("A", "b", "c")], "only the first level can be a title"),
    ],
)
def test_the_layout_refuses_keys_it_cannot_draw(keys, message):
    with pytest.raises(ValueError, match=message):
        layout_of(keys)


def test_an_empty_outer_label_names_the_key_to_write():
    # a plain row above the first title has its label first, fillers after
    keys = [("", "Row 1"), ("Title", None), ("Title", "a")]
    with pytest.raises(ValueError, match=r"write \('Row 1', None\)"):
        layout_of(keys)


def test_the_presets_are_row_styles():
    assert rows.indent == rows.RowStyle()
    assert (rows.indent.mode, rows.indent.indent) == ("indent", 1.0)
    assert (rows.titles.mode, rows.titles.title_props) == (
        "titles",
        {"fontweight": "bold"},
    )
    assert (rows.columns.mode, rows.columns.indent) == ("columns", 0.0)
    custom = dataclasses.replace(rows.titles, indent=2.0, parent_bold=True)
    assert (custom.mode, custom.indent, custom.parent_bold) == ("titles", 2.0, True)
