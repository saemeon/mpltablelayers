"""Tests for the highlight family: which cells get a patch, worked out by hand."""

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
import pytest
from matplotlib.colors import to_rgba

import mpltablelayers as mtl

matplotlib.use("Agg")

# Data, drawn with one header row (row 0) and one label column (col 0):
#
#        a    b    c
#   x    1    2    5      drawn row 1
#   y    3   NaN   1      drawn row 2
#   z    3    0    4      drawn row 3
#        col1 col2 col3
DATA = pd.DataFrame(
    {"a": [1.0, 3.0, 3.0], "b": [2.0, None, 0.0], "c": [5.0, 1.0, 4.0]},
    index=["x", "y", "z"],
)


@pytest.fixture
def t():
    fig, ax = plt.subplots(figsize=(4, 3))
    ax.axis("off")
    table = mtl.table(DATA, ax=ax, bbox=(0, 0, 1, 1))
    yield table
    plt.close(fig)


def _cells(group):
    cells = [pos for layer in group.layers for pos in layer.selection.positions]
    assert len(cells) == len(set(cells)), "a cell is highlighted twice"
    return set(cells)


# highlight_max / highlight_min


@pytest.mark.parametrize(
    ("axis", "expected"),
    [
        # per column: a has a tie of 3 at y and z; b skips NaN
        (0, {(2, 1), (3, 1), (1, 2), (1, 3)}),
        ("index", {(2, 1), (3, 1), (1, 2), (1, 3)}),
        # per row: x -> c=5, y -> a=3 (NaN skipped), z -> c=4
        (1, {(1, 3), (2, 1), (3, 3)}),
        ("columns", {(1, 3), (2, 1), (3, 3)}),
        # whole selection: 5 at (x, c)
        (None, {(1, 3)}),
    ],
)
def test_highlight_max(t, axis, expected):
    assert _cells(mtl.highlight_max(t.loc[:, :], axis=axis)) == expected


@pytest.mark.parametrize(
    ("axis", "expected"),
    [
        # per column: a -> x=1, b -> z=0, c -> y=1
        (0, {(1, 1), (3, 2), (2, 3)}),
        # per row: x -> a=1, y -> c=1, z -> b=0
        (1, {(1, 1), (2, 3), (3, 2)}),
        (None, {(3, 2)}),
    ],
)
def test_highlight_min(t, axis, expected):
    assert _cells(mtl.highlight_min(t.loc[:, :], axis=axis)) == expected


def test_default_axis_is_per_column(t):
    assert _cells(t.loc[:, :].highlight_max()) == {(2, 1), (3, 1), (1, 2), (1, 3)}


def test_ties_over_the_whole_selection_all_highlight(t):
    # min over columns a and c is 1, at (x, a) and (y, c)
    group = t.loc[:, ["a", "c"]].highlight_min(axis=None)
    assert _cells(group) == {(1, 1), (2, 3)}


def test_compares_within_the_selection_only(t):
    # per row over a and b only: x -> b=2, y -> a=3 (b is NaN), z -> a=3
    group = t.loc[:, ["a", "b"]].highlight_max(axis=1)
    assert _cells(group) == {(1, 2), (2, 1), (3, 1)}


def test_header_and_label_cells_are_skipped(t):
    # every drawn cell: headers and labels have no value and take no part
    group = t.cells[:, :].highlight_max(axis=None)
    assert _cells(group) == {(1, 3)}


def test_all_nan_group_highlights_nothing():
    data = pd.DataFrame({"a": [None, None], "b": [1.0, 2.0]}, index=["x", "y"])
    fig, ax = plt.subplots()
    table = mtl.table(data, ax=ax)
    assert _cells(table.loc[:, :].highlight_max()) == {(2, 2)}
    plt.close(fig)


def test_unknown_axis_raises(t):
    with pytest.raises(ValueError, match="axis"):
        mtl.highlight_max(t.loc[:, :], axis=2)


# highlight_between


@pytest.mark.parametrize(
    ("inclusive", "expected"),
    [
        # 1 <= v <= 3: all of a, (x, b)=2, (y, c)=1
        ("both", {(1, 1), (2, 1), (3, 1), (1, 2), (2, 3)}),
        # 1 < v < 3: only (x, b)=2
        ("neither", {(1, 2)}),
        # 1 <= v < 3: (x, a)=1, (x, b)=2, (y, c)=1
        ("left", {(1, 1), (1, 2), (2, 3)}),
        # 1 < v <= 3: (y, a)=3, (z, a)=3, (x, b)=2
        ("right", {(2, 1), (3, 1), (1, 2)}),
    ],
)
def test_highlight_between_inclusive(t, inclusive, expected):
    group = t.loc[:, :].highlight_between(left=1, right=3, inclusive=inclusive)
    assert _cells(group) == expected


def test_highlight_between_open_ends(t):
    # no left end: v <= 1 -> (x, a)=1, (z, b)=0, (y, c)=1; NaN never
    assert _cells(t.loc[:, :].highlight_between(right=1)) == {(1, 1), (3, 2), (2, 3)}
    # no right end: v >= 4 -> (x, c)=5, (z, c)=4
    assert _cells(t.loc[:, :].highlight_between(left=4)) == {(1, 3), (3, 3)}


def test_highlight_between_one_end_per_column(t):
    # a in [3, 3] -> y, z; b in [0, 1] -> z; c in [4, 5] -> x, z
    group = t.loc[:, :].highlight_between(left=[3, 0, 4], right=[3, 1, 5], axis=0)
    assert _cells(group) == {(2, 1), (3, 1), (3, 2), (1, 3), (3, 3)}


def test_highlight_between_one_end_per_row(t):
    # x in [2, 5] -> b, c; y in [1, 1] -> c; z in [0, 0] -> b
    group = t.loc[:, :].highlight_between(left=[2, 1, 0], right=[5, 1, 0], axis=1)
    assert _cells(group) == {(1, 2), (1, 3), (2, 3), (3, 2)}


def test_highlight_between_ends_must_match_the_groups(t):
    with pytest.raises(ValueError, match="3 columns"):
        t.loc[:, :].highlight_between(left=[1, 2], axis=0)
    with pytest.raises(ValueError, match="axis"):
        t.loc[:, :].highlight_between(left=[1, 2, 3], axis=None)


def test_highlight_between_unknown_inclusive_raises(t):
    with pytest.raises(ValueError, match="inclusive"):
        t.loc[:, :].highlight_between(left=1, inclusive="all")


# highlight_null


def test_highlight_null(t):
    assert _cells(mtl.highlight_null(t.loc[:, :])) == {(2, 2)}


def test_highlight_null_skips_header_and_label_cells(t):
    # headers and labels have no data value, but are not missing data
    assert _cells(t.cells[:, :].highlight_null()) == {(2, 2)}


# Patch properties


def test_default_draws_a_shade(t):
    group = t.loc[:, :].highlight_max(axis=None, facecolor="#ff0000")
    (patch,) = group.artists
    assert patch.get_facecolor() == to_rgba("#ff0000")
    assert patch.get_linewidth() == 0


def test_props_give_an_outline(t):
    group = t.loc[:, :].highlight_min(axis=None, edgecolor="#c0504d", fill=False)
    (patch,) = group.artists
    assert not patch.get_fill()
    assert patch.get_edgecolor() == to_rgba("#c0504d")
    assert patch.get_linewidth() > 0


def test_returns_one_patch_layer_per_cell(t):
    group = t.loc[:, :].highlight_max()
    assert isinstance(group, mtl.LayerGroup)
    assert all(isinstance(layer, mtl.PatchLayer) for layer in group.layers)
    assert len(group.layers) == 4
