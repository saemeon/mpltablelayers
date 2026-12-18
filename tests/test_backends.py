"""Tests for the blume and plottable back ends: drawn bounds of cells and layers."""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import mpltablelayers as mtl
from tests.sizing import equal_columns

matplotlib.use("Agg")


def _extent(artist, fig):
    return artist.get_window_extent(fig.canvas.get_renderer()).extents


@pytest.mark.parametrize("backend", ["matplotlib", "blume"])
def test_fontsize_turns_auto_font_size_off(backend):
    if backend == "blume":
        pytest.importorskip(
            "blume", reason="blume is not installed (uv sync --group doc)"
        )
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    # a long text in a narrow column: auto font size would shrink every cell
    data = pd.DataFrame({"a": [1, 2], "b": ["a long text to fit in a cell", "x"]})
    t = mtl.table(data, ax=ax, bbox=(0, 0, 1, 1), fontsize=11, backend=backend)
    equal_columns(t)  # hand-computed grid of equal columns
    fig.canvas.draw()
    sizes = {cell.get_text().get_fontsize() for cell in t.artist.get_celld().values()}
    plt.close(fig)
    assert sizes == {11}


# blume: what test_layers.py does not cover (it runs every layer on blume too)


@pytest.fixture
def blume_drawn():
    pytest.importorskip("blume", reason="blume is not installed (uv sync --group doc)")
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    data = pd.DataFrame({"a": [1.0, 2.0], "b": [3.0, None]}, index=["x", "y"])
    t = mtl.table(data, ax=ax, bbox=(0, 0, 1, 1), backend="blume")
    equal_columns(t)  # hand-computed grid of equal columns
    fig.canvas.draw()
    yield t, fig, ax
    plt.close(fig)


def test_blume_backend_draws_a_blume_table(blume_drawn):
    from blume.table import Cell, Table

    t, _, ax = blume_drawn
    assert isinstance(t.artist, Table)
    assert isinstance(t.backend.cell(1, 1), Cell)
    assert t.artist in ax.get_children()


def test_blume_cells_fill_the_bbox_before_and_after_resize(blume_drawn):
    t, fig, _ = blume_drawn
    # 3 x 3 drawn cells over 400 x 300 px; cell (1, 2) is the second row, last column
    np.testing.assert_allclose(
        _extent(t.backend.cell(1, 2), fig), (800 / 3, 100, 400, 200)
    )
    fig.set_size_inches(8, 6)
    fig.canvas.draw()
    np.testing.assert_allclose(
        _extent(t.backend.cell(1, 2), fig), (1600 / 3, 200, 800, 400)
    )


def test_blume_text_keeps_its_own_alignment(blume_drawn):
    t, fig, _ = blume_drawn
    cell = t.backend.cell(1, 1)  # 400 / 3 px wide, from x = 400 / 3
    cell.get_text().set_horizontalalignment("left")
    cell.PAD = 0.1
    fig.canvas.draw()
    x, _ = cell.get_text().get_position()
    assert x == pytest.approx(400 / 3 + 0.1 * 400 / 3)


def test_blume_header_style_draws(blume_drawn):
    _, fig, _ = blume_drawn
    ax = fig.add_axes((0, 0, 1, 1))
    data = pd.DataFrame({"a": [1.0], "b": [2.0]}, index=["x"])
    t = mtl.table(data, ax=ax, header=mtl.booktabs, backend="blume")
    fig.canvas.draw()
    assert t.backend.cell(0, 1).visible_edges == ""


def test_table_rejects_unknown_backend():
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="'plottable'"):
        mtl.table(pd.DataFrame({"a": [1]}), ax=ax, backend="plottable")
    plt.close(fig)


# plottable: wrapped, cells placed once in data coordinates


@pytest.fixture
def wrapped():
    plottable = pytest.importorskip(
        "plottable", reason="plottable is not installed (uv sync --group doc)"
    )
    fig, ax = plt.subplots(figsize=(4, 3), dpi=100)
    data = pd.DataFrame(
        {"a": [1.0, 2.0, 5.0], "b": [3.0, None, 4.0]},
        index=pd.Index(["x", "y", "z"], name="k"),
    )
    tab = plottable.Table(data, ax=ax)
    t = mtl.Table.wrap(tab)
    fig.canvas.draw()
    yield t, tab, fig
    plt.close(fig)


def _plottable_px(tab, fig, row, col):
    """Pixel bounds of plottable's own rectangle of a cell; row -1 is the header."""
    if row == -1:
        cell = tab.col_label_row.cells[col]
    else:
        cell = tab.cells[row, col]
    return _extent(cell.rectangle_patch, fig)


def _resize(fig):
    fig.set_size_inches(8, 5)
    fig.canvas.draw()


def test_wrap_maps_loc_iloc_and_cells_to_plottable_cells(wrapped):
    t, tab, _ = wrapped
    assert t.loc["y", "b"].positions == ((2, 2),)  # header row, then x, y
    assert t.iloc[2, 0].positions == ((3, 1),)
    assert t.backend.cell(0, 1) is tab.col_label_row.cells[1]
    assert t.backend.cell(3, 1) is tab.cells[2, 1]
    assert t.loc["x", "a"].values == [1.0]


def test_wrap_rejects_other_tables():
    with pytest.raises(TypeError, match="plottable.Table"):
        mtl.Table.wrap(object())


def test_plottable_shade_covers_cell_before_and_after_resize(wrapped):
    t, tab, fig = wrapped
    layer = t.loc["y", "b"].shade(facecolor="red")  # plottable cell (1, 2)
    np.testing.assert_allclose(
        _extent(layer.artist, fig), _plottable_px(tab, fig, 1, 2)
    )
    _resize(fig)
    np.testing.assert_allclose(
        _extent(layer.artist, fig), _plottable_px(tab, fig, 1, 2)
    )


def test_plottable_block_has_bottom_left_origin(wrapped):
    t, tab, fig = wrapped
    sel = t.cells[0:2, 0:2]  # header and x, index and a columns
    x0, _, _, _ = _plottable_px(tab, fig, -1, 0)
    _, y0, x1, _ = _plottable_px(tab, fig, 0, 1)
    _, _, _, y1 = _plottable_px(tab, fig, -1, 1)
    corners = sel.transform.transform([(0, 0), (1, 1)])
    np.testing.assert_allclose(corners, [(x0, y0), (x1, y1)])
    assert y1 > y0


def test_plottable_patch_with_pad_and_round_box_follow_resize(wrapped):
    t, tab, fig = wrapped
    pt = 100 / 72
    box = t.loc["z", "a"].outline("box", pad=2)  # plottable cell (2, 1)
    round_box = t.loc["x", "b"].outline("round", pad=1)  # plottable cell (0, 2)
    for _ in range(2):
        x0, y0, x1, y1 = _plottable_px(tab, fig, 2, 1)
        grown = (x0 - 2 * pt, y0 - 2 * pt, x1 + 2 * pt, y1 + 2 * pt)
        np.testing.assert_allclose(_extent(box.artist, fig), grown)
        x0, y0, x1, y1 = _plottable_px(tab, fig, 0, 2)
        grown = (x0 - pt, y0 - pt, x1 + pt, y1 + pt)
        np.testing.assert_allclose(_extent(round_box.artist, fig), grown)
        _resize(fig)


def test_plottable_annotate_points_at_cell(wrapped):
    t, tab, fig = wrapped
    ann = (
        t.loc["x", "a"]
        .annotate("n", (1, 0.5), (10, 0), textcoords="offset points", arrowprops={})
        .artist
    )
    for _ in range(2):
        renderer = fig.canvas.get_renderer()
        _, y0, x1, y1 = _plottable_px(tab, fig, 0, 1)
        xy = ann._get_xy(renderer, ann.xy, ann.xycoords)
        np.testing.assert_allclose(xy, (x1, (y0 + y1) / 2))
        _resize(fig)


def test_plottable_heat_and_note(wrapped):
    t, tab, fig = wrapped
    group = t.loc[:, "a"].heat(cmap="viridis")
    assert len(group.layers) == 3
    np.testing.assert_allclose(
        _extent(group.layers[2].artist, fig), _plottable_px(tab, fig, 2, 1)
    )
    note = t.add_note("Source: test.", pad=0).artist
    x0, _, _, _ = _plottable_px(tab, fig, 2, 0)
    _, y0, _, _ = _plottable_px(tab, fig, 2, 2)
    anchor = note.get_transform().transform(note.get_position())
    np.testing.assert_allclose(anchor, (x0, y0))


def test_plottable_span_fails_with_a_clear_error(wrapped):
    t, _, _ = wrapped
    with pytest.raises(TypeError, match="use shade"):
        t.loc["x", :].span("s")


def test_plottable_bracket_and_brace_follow_the_cells_after_resize(wrapped):
    t, tab, fig = wrapped
    pt = 100 / 72
    square = t.loc[:, "b"].add_bracket("right", "b", pad=3, depth=5)
    curly = t.loc[:, "a"].add_bracket("left", kind="curly", pad=2, depth=6)
    for _ in range(2):
        # column b: plottable cells (0..2, 2); column a: (0..2, 1)
        _, y0, x1, _ = _plottable_px(tab, fig, 2, 2)
        _, _, _, y1 = _plottable_px(tab, fig, 0, 2)
        np.testing.assert_allclose(
            _extent(square.layers[0].artist, fig),
            (x1 + 3 * pt, y0, x1 + 8 * pt, y1),
        )
        label = square.layers[1].artist
        anchor = label.get_transform().transform(label.get_position())
        np.testing.assert_allclose(anchor, (x1 + 11 * pt, (y0 + y1) / 2))
        x0, y0, _, _ = _plottable_px(tab, fig, 2, 1)
        _, _, _, y1 = _plottable_px(tab, fig, 0, 1)
        np.testing.assert_allclose(
            _extent(curly.layers[0].artist, fig),
            (x0 - 8 * pt, y0, x0 - 2 * pt, y1),
        )
        _resize(fig)


def test_plottable_bracket_outside_sits_at_the_table_edge(wrapped):
    t, tab, fig = wrapped
    pt = 100 / 72
    group = t.loc[:, "a"].add_bracket("right", outside=True, pad=3, depth=5)
    _, _, x1, _ = _plottable_px(tab, fig, 0, 2)  # last column b
    x0, _, xr, _ = _extent(group.layers[0].artist, fig)
    np.testing.assert_allclose((x0, xr), (x1 + 3 * pt, x1 + 8 * pt))


def test_plottable_badge_sits_offset_points_beside_the_cell(wrapped):
    t, tab, fig = wrapped
    pt = 100 / 72
    layer = t.loc["x", "a"].add_badge("new", offset=2)  # plottable cell (0, 1)
    for _ in range(2):
        fig.canvas.draw()
        _, y0, x1, y1 = _plottable_px(tab, fig, 0, 1)
        bx0, by0, _, by1 = _extent(layer.artist.get_bbox_patch(), fig)
        np.testing.assert_allclose(bx0, x1 + 2 * pt, atol=0.5)
        np.testing.assert_allclose((by0 + by1) / 2, (y0 + y1) / 2, atol=1)
        _resize(fig)


def test_plottable_drawn_bracket_follows_a_resize(wrapped):
    # rendered pixels, not the transform: a cached line path would stay behind
    t, tab, fig = wrapped
    pt = 100 / 72
    t.loc[:, "b"].add_bracket("right", color="red", pad=3, depth=6, zorder=5)
    fig.canvas.draw()
    _resize(fig)
    image = np.asarray(fig.canvas.buffer_rgba())[..., :3].astype(int)
    rows, cols = np.nonzero((np.abs(image - (255, 0, 0)) < 40).all(axis=-1))
    _, _, x1, _ = _plottable_px(tab, fig, 0, 2)
    assert abs(cols.min() - (x1 + 3 * pt)) <= 3
    assert abs(cols.max() - (x1 + 9 * pt)) <= 3
