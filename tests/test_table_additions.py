"""Tests for `Table.rows`, `table(formats=)` and `Table.artists`.

Expected drawn positions and texts are written by hand from the drawn grid.
"""

import warnings

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import mpltablelayers as mtl

matplotlib.use("Agg")

NAN = float("nan")

# A title "Goods" above rows 0-1, an empty row ("_", None) above row 2, a title
# "Services" above rows 2-3; ("Services", "Rents") repeats.
INDEX = pd.MultiIndex.from_tuples(
    [
        ("Goods", "Food"),
        ("Goods", "Cars"),
        ("_", None),
        ("Services", "Rents"),
        ("Services", "Rents"),
    ]
)
VALUES = [[1, 2], [4, 5], [NAN, NAN], [7, 8], [10, 11]]

# Drawn rows, by hand: 0 header, 1 title Goods, 2 Food, 3 Cars, 4 empty,
# 5 title Services, 6 Rents, 7 Rents.


@pytest.fixture
def ax():
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.axis("off")
    yield ax
    plt.close(fig)


def _frame():
    return pd.DataFrame(VALUES, index=INDEX, columns=["a", "b"])


def _whole(rows, n_cols):
    return tuple((row, col) for row in rows for col in range(n_cols))


# rows


@pytest.mark.parametrize(
    ("key", "drawn"),
    [
        (("Goods", "Food"), [2]),
        (("Services", "Rents"), [6, 7]),
        ("Goods", [2, 3]),
        ([("Goods", "Cars"), ("Services", "Rents")], [3, 6, 7]),
        (np.array([True, False, False, True]), [2, 7]),
    ],
)
def test_rows_selects_whole_drawn_rows(ax, key, drawn):
    t = mtl.table(_frame(), ax=ax)
    sel = t.rows[key]
    # 1 label column + 2 data columns
    assert sel.positions == _whole(drawn, 3)
    assert sel.table is t


def test_rows_slice_on_a_flat_index(ax):
    data = pd.DataFrame({"a": [1, 2, 3]}, index=["x", "y", "z"])
    t = mtl.table(data, ax=ax, empty_cols=[1])
    # header row 0; rows x, y, z at 1-3; label, a, empty column
    assert t.rows["y":"z"].positions == _whole([2, 3], 3)


@pytest.mark.parametrize(
    "style", [mtl.indented_rows, mtl.title_rows, mtl.label_columns]
)
def test_rows_follows_every_row_style(ax, style):
    t = mtl.table(_frame(), ax=ax, rows=style)
    n_cols = t.spec.shape[1]
    expected = [t.spec.drawn_row(2), t.spec.drawn_row(3)]
    assert t.rows[("Services", "Rents")].positions == _whole(expected, n_cols)
    # label columns are part of the rows
    labels = set(t.labels[("Services", "Rents")].positions)
    assert labels <= set(t.rows[("Services", "Rents")].positions)


def test_rows_label_columns_has_two_label_columns(ax):
    t = mtl.table(_frame(), ax=ax, rows=mtl.label_columns)
    # label columns: no title rows; header, Food, Cars, empty, Rents, Rents
    assert t.rows[("Goods", "Cars")].positions == _whole([2], 4)


def test_rows_unknown_key_raises(ax):
    t = mtl.table(_frame(), ax=ax)
    with pytest.raises(KeyError, match="Nope"):
        _ = t.rows["Nope"]


def test_rows_mask_of_wrong_length_says_why(ax):
    t = mtl.table(_frame(), ax=ax)
    with pytest.raises(IndexError, match="one value per data row"):
        _ = t.rows[[True, False]]


def test_rows_unsorted_label_slice_says_why(ax):
    index = pd.MultiIndex.from_tuples([("b", "x"), ("a", "y"), ("b", "z")])
    data = pd.DataFrame({"v": [1, 2, 3]}, index=index)
    t = mtl.table(data, ax=ax)
    with warnings.catch_warnings():
        warnings.simplefilter("error", pd.errors.PerformanceWarning)
        with pytest.raises(KeyError, match="sorted"):
            _ = t.rows[("a", "y") : ("b", "z")]


# formats


def _body_texts(t, col):
    return [t.backend.cell(*p).get_text().get_text() for p in t.loc[:, col].positions]


def test_formats_string_and_callable(ax):
    data = pd.DataFrame({"a": [1.25, 2.0], "b": [3, -4], "c": [0.5, 1]})
    t = mtl.table(data, ax=ax, formats={"a": "{:.1f}", "b": lambda v: f"<{v}>"})
    assert _body_texts(t, "a") == ["1.2", "2.0"]
    assert _body_texts(t, "b") == ["<3>", "<-4>"]
    # a column without a format keeps str(value)
    assert _body_texts(t, "c") == ["0.5", "1.0"]


def test_formats_skip_missing_values(ax):
    calls = []
    data = pd.DataFrame({"a": [1.0, None]})
    t = mtl.table(data, ax=ax, formats={"a": lambda v: calls.append(v) or "x"})
    assert _body_texts(t, "a") == ["x", ""]
    assert calls == [1.0]


def test_formats_empty_string_draws_nothing_on_a_list_column(ax):
    data = pd.DataFrame({"trend": [[1, 3, 2], [5, 4, 6]]})
    t = mtl.table(data, ax=ax, formats={"trend": ""})
    assert _body_texts(t, "trend") == ["", ""]


def test_formats_with_row_and_header_styles(ax):
    t = mtl.table(
        _frame(),
        ax=ax,
        header=mtl.booktabs,
        rows=mtl.title_rows,
        formats={"b": "{:.0f}%"},
    )
    assert _body_texts(t, "b") == ["2%", "5%", "8%", "11%"]


def test_formats_win_over_a_styler(ax):
    data = pd.DataFrame({"a": [1.25, 2.0], "b": [3.0, 4.0]})
    styler = data.style.format("{:.2f}")
    t = mtl.table(styler, ax=ax, formats={"a": "{:.0f}"})
    assert _body_texts(t, "a") == ["1", "2"]
    assert _body_texts(t, "b") == ["3.00", "4.00"]


def test_formats_unknown_column_raises(ax):
    data = pd.DataFrame({"a": [1.0]})
    with pytest.raises(KeyError, match="nope"):
        mtl.table(data, ax=ax, formats={"nope": "{}"})


# artists


def test_artists_of_styles_and_layers_in_drawing_order(ax):
    t = mtl.table(_frame(), ax=ax, header=mtl.booktabs, rows=mtl.title_rows)
    styles = t.artists
    # booktabs: top, header and bottom rule; title rows: two title texts
    gids = sorted(a.get_gid() for a in styles)
    assert gids == sorted(
        ["mtl-top-rule", "mtl-header-rule", "mtl-bottom-rule"] + ["mtl-title-text"] * 2
    )
    shaded = t.rows["Goods"].shade("0.9")
    note = t.add_note("Source: made up.")
    artists = t.artists
    assert shaded.artist in artists
    assert note.artist in artists
    zorders = [a.get_zorder() for a in artists]
    assert zorders == sorted(zorders)
    # the shade (patch, zorder 1) draws below the rules and the title texts
    assert artists.index(shaded.artist) < min(artists.index(a) for a in styles)


def test_artists_is_a_copy(ax):
    t = mtl.table(_frame(), ax=ax)
    t.rows["Goods"].shade()
    t.artists.clear()
    assert len(t.artists) == 1


def test_artists_drop_removed_layers(ax):
    t = mtl.table(_frame(), ax=ax)
    group = t.loc[:, "a"].heat()
    note = t.add_note("x")
    assert len(t.artists) == 4 + 1
    group.remove()
    assert t.artists == [note.artist]
    note.artist.remove()
    assert t.artists == []


def test_artists_hold_cell_axes(ax):
    data = pd.DataFrame({"a": [1.0, 2.0]})
    t = mtl.table(data, ax=ax)
    axes = t.plot("a", mtl.cell_bar)
    assert all(a in t.artists for a in axes)
