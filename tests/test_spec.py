"""Tests for TableSpec: drawn rows and columns, computed by hand.

The example table (tests/layouts.py), drawn:

    row  region         col 0   col 1        col 2        col 3   col 4
    0    header 0       label   2025         ""           empty   2026
    1    header 1       label   Q1           Q2           empty   Q1
    2    title (row 0)  "Top"
    3    body 0  "A"            1            2                    3
    4    body 1  "B"            4            5                    6
    5    empty (row 2)
    6    title (row 2)  "Mid"
    7    body 2  "B"            7            8                    9
    8    body 3  "C"            10           11                   12

Columns: 0 label, 1 data 0, 2 data 1, 3 empty (before data 2), 4 data 2.
"""

import pandas as pd
import pytest

from mpltablelayers._select.spec import Region, TableSpec, Track
from tests.layouts import HeaderLayout, RowLayout, example_frame, example_layouts


@pytest.fixture
def spec():
    header, rows = example_layouts()
    return TableSpec.from_frame(
        example_frame(), header=header, rows=rows, empty_cols=[2]
    )


def test_drawn_rows(spec):
    expected = (
        Track(Region.HEADER, 0),
        Track(Region.HEADER, 1),
        Track(Region.TITLE, 0),
        Track(Region.BODY, 0),
        Track(Region.BODY, 1),
        Track(Region.EMPTY, 2),
        Track(Region.TITLE, 2),
        Track(Region.BODY, 2),
        Track(Region.BODY, 3),
    )
    assert spec.drawn_rows == expected


def test_drawn_cols(spec):
    expected = (
        Track(Region.LABEL, 0),
        Track(Region.BODY, 0),
        Track(Region.BODY, 1),
        Track(Region.EMPTY, 2),
        Track(Region.BODY, 2),
    )
    assert spec.drawn_cols == expected


def test_shape_and_counts(spec):
    assert spec.shape == (9, 5)
    assert spec.n_header == 2
    assert spec.n_label_cols == 1


def test_data_to_drawn(spec):
    assert [spec.drawn_row(r) for r in range(4)] == [3, 4, 7, 8]
    assert [spec.drawn_col(c) for c in range(3)] == [1, 2, 4]
    assert spec.drawn_row(-1) == 8
    assert spec.header_row(1) == 1
    assert spec.label_col(0) == 0


def test_data_position_out_of_range(spec):
    with pytest.raises(IndexError, match="data row 4"):
        spec.drawn_row(4)
    with pytest.raises(IndexError, match="header level 2"):
        spec.header_row(2)


def test_inserted_rows(spec):
    assert spec.title_rows() == [2, 6]
    assert spec.empty_rows() == [5]


def test_drawn_to_data(spec):
    assert spec.region(5, 3) == (Track(Region.EMPTY, 2), Track(Region.EMPTY, 2))
    assert spec.region(1, 4) == (Track(Region.HEADER, 1), Track(Region.BODY, 2))
    assert spec.data_key(7, 4) == ("B", ("2026", "Q1"))
    assert spec.data_key(3, 2) == ("A", ("2025", "Q2"))
    assert spec.data_key(0, 1) is None
    assert spec.data_key(7, 0) is None
    assert spec.data_key(7, 3) is None


def test_plain_spec_has_body_only():
    spec = TableSpec(index=pd.Index(["a", "b"]), columns=pd.Index(["x"]))
    assert spec.shape == (2, 1)
    assert spec.drawn_row(1) == 1
    assert spec.drawn_col(0) == 0


def test_trailing_and_repeated_inserts():
    # an empty row after the last row; two empty columns before column 0,
    # one after the last
    rows = RowLayout(labels=["a", "b"], levels=[0, 0], empty_rows=[2])
    spec = TableSpec(
        index=pd.Index(["a", "b"]),
        columns=pd.Index(["x", "y"]),
        rows=rows,
        empty_cols=(0, 0, 2),
    )
    assert spec.drawn_rows == (
        Track(Region.BODY, 0),
        Track(Region.BODY, 1),
        Track(Region.EMPTY, 2),
    )
    assert spec.drawn_cols == (
        Track(Region.LABEL, 0),
        Track(Region.EMPTY, 0),
        Track(Region.EMPTY, 0),
        Track(Region.BODY, 0),
        Track(Region.BODY, 1),
        Track(Region.EMPTY, 2),
    )


def test_label_cols_override():
    rows = RowLayout(labels=["a"], levels=[0])
    spec = TableSpec(
        index=pd.Index(["a"]), columns=pd.Index(["x"]), rows=rows, label_cols=2
    )
    assert spec.drawn_cols[:2] == (Track(Region.LABEL, 0), Track(Region.LABEL, 1))
    assert spec.drawn_col(0) == 2


def test_header_texts_must_match_columns():
    header = HeaderLayout(texts=[["x", "y"]])
    with pytest.raises(ValueError, match="2 texts for 3 data columns"):
        TableSpec(
            index=pd.Index(["a"]), columns=pd.Index(["x", "y", "z"]), header=header
        )


@pytest.mark.parametrize(
    ("title_rows", "empty_rows", "match"),
    [
        ([(2, "t")], [], "title row 2"),
        ([], [3], "empty row 3"),
        ([], [-1], "empty row -1"),
    ],
)
def test_inserted_row_out_of_range(title_rows, empty_rows, match):
    rows = RowLayout(
        labels=["a", "b"], levels=[0, 0], title_rows=title_rows, empty_rows=empty_rows
    )
    with pytest.raises(ValueError, match=match):
        TableSpec(index=pd.Index(["a", "b"]), columns=pd.Index(["x"]), rows=rows)


def test_inserted_row_needs_position():
    rows = RowLayout(labels=["a"], levels=[0], empty_rows=["a"])
    with pytest.raises(TypeError, match="empty row 'a'"):
        TableSpec(index=pd.Index(["a"]), columns=pd.Index(["x"]), rows=rows)


def test_spec_is_frozen(spec):
    with pytest.raises(AttributeError):
        spec.empty_cols = (0,)
