"""Tests for brackets and badges: drawn positions against hand-computed pixels."""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import mpltablelayers as mtl
from tests.sizing import equal_columns

matplotlib.use("Agg")

# Figure 4 x 3 in at 100 dpi; the axes and the table fill the figure: 3 drawn
# columns (label, a, b) and 3 drawn rows (header, x, y), each cell 400 / 3 px
# wide and 100 px high. One point is 100 / 72 px.
W, H = 400, 300
PT = 100 / 72


@pytest.fixture
def drawn():
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.axis("off")
    data = pd.DataFrame({"a": [1.0, 2.0], "b": [3.0, 4.0]}, index=["x", "y"])
    t = mtl.table(data, ax=ax, bbox=(0, 0, 1, 1))
    equal_columns(t)  # hand-computed grid of equal columns
    fig.canvas.draw()
    yield t, fig
    plt.close(fig)


def _resize(fig):
    """Double the figure size and draw: cells double, points stay."""
    fig.set_size_inches(8, 6)
    fig.canvas.draw()


def _extent(artist, fig):
    return artist.get_window_extent(fig.canvas.get_renderer()).extents


def _points(line):
    """Drawn vertices of a line, in pixels."""
    return line.get_transform().transform(line.get_xydata())


# Square brackets


@pytest.mark.parametrize("scale", [1, 2])
def test_bracket_right_of_column_spans_its_rows(drawn, scale):
    t, fig = drawn
    group = mtl.add_bracket(t.loc[:, "b"], "right", pad=3, depth=5)
    if scale == 2:
        _resize(fig)
    # column b ends at x = W; its body rows span y = 0 .. 2/3 H
    w, h = scale * W, scale * H
    expected = (w + 3 * PT, 0, w + 8 * PT, 2 / 3 * h)
    np.testing.assert_allclose(_extent(group.layers[0].artist, fig), expected)


def test_bracket_arms_point_at_the_cells(drawn):
    t, _ = drawn
    group = mtl.add_bracket(t.loc[:, "b"], "right", pad=3, depth=5)
    xy = _points(group.layers[0].artist)
    # first and last points are the arm tips, next to the cells
    np.testing.assert_allclose(xy[[0, -1], 0], W + 3 * PT)
    np.testing.assert_allclose(xy[[0, -1], 1], [0, 2 / 3 * H])


@pytest.mark.parametrize(
    ("side", "expected"),
    [
        # body rows of column a: x = W/3 .. 2W/3, y = 0 .. 2H/3
        ("left", (W / 3 - 8 * PT, 0, W / 3 - 3 * PT, 2 / 3 * H)),
        ("above", (W / 3, 2 / 3 * H + 3 * PT, 2 / 3 * W, 2 / 3 * H + 8 * PT)),
        ("below", (W / 3, -8 * PT, 2 / 3 * W, -3 * PT)),
    ],
)
def test_bracket_on_each_side(drawn, side, expected):
    t, fig = drawn
    group = mtl.add_bracket(t.loc[:, "a"], side, pad=3, depth=5)
    np.testing.assert_allclose(_extent(group.layers[0].artist, fig), expected)


def test_bracket_outside_sits_at_the_table_edge(drawn):
    t, fig = drawn
    # column a starts at W/3; the table, label column included, at 0
    group = mtl.add_bracket(t.loc[:, "a"], "left", outside=True, pad=3, depth=5)
    expected = (-8 * PT, 0, -3 * PT, 2 / 3 * H)
    np.testing.assert_allclose(_extent(group.layers[0].artist, fig), expected)


@pytest.mark.parametrize("scale", [1, 2])
def test_bracket_label_beside_the_spine(drawn, scale):
    t, fig = drawn
    group = mtl.add_bracket(t.loc[:, "b"], "right", "sum", pad=3, depth=5, labelpad=4)
    if scale == 2:
        _resize(fig)
    x0, y0, _, y1 = _extent(group.layers[1].artist, fig)
    assert group.layers[1].artist.get_text() == "sum"
    np.testing.assert_allclose(x0, scale * W + 12 * PT)
    np.testing.assert_allclose((y0 + y1) / 2, scale * H / 3, atol=1)


def test_bracket_without_text_has_no_label(drawn):
    t, _ = drawn
    group = mtl.add_bracket(t.loc[:, "b"], "right")
    assert len(group.layers) == 1


def test_bracket_line_props_and_textprops(drawn):
    t, _ = drawn
    group = mtl.add_bracket(
        t.loc[:, "b"], text="n", color="red", linewidth=2, textprops={"color": "blue"}
    )
    line, label = (layer.artist for layer in group.layers)
    assert line.get_color() == "red"
    assert line.get_linewidth() == 2
    assert label.get_color() == "blue"


def test_bracket_remove_takes_its_artists_off(drawn):
    t, fig = drawn
    group = mtl.add_bracket(t.loc[:, "b"], text="sum")
    artists = list(group.artists)
    group.remove()
    assert all(a.axes is None and a.figure is None for a in artists)
    assert not set(map(id, artists)) & set(map(id, t.artists))


@pytest.mark.parametrize(
    ("kwargs", "match"),
    [({"side": "top"}, "side"), ({"kind": "round"}, "kind")],
)
def test_bracket_rejects_unknown_side_and_kind(drawn, kwargs, match):
    t, _ = drawn
    with pytest.raises(ValueError, match=match):
        mtl.add_bracket(t.loc[:, "b"], **kwargs)


# Curly braces


@pytest.mark.parametrize("scale", [1, 2])
def test_brace_spans_rows_and_tip_is_outermost(drawn, scale):
    t, fig = drawn
    group = mtl.add_bracket(t.loc[:, "b"], "right", kind="curly", pad=3, depth=6)
    if scale == 2:
        _resize(fig)
    w, h = scale * W, scale * H
    line = group.layers[0].artist
    np.testing.assert_allclose(
        _extent(line, fig), (w + 3 * PT, 0, w + 9 * PT, 2 / 3 * h), atol=1e-6
    )
    xy = _points(line)
    tip = xy[np.argmax(xy[:, 0])]
    np.testing.assert_allclose(tip[1], h / 3)


@pytest.mark.parametrize("scale", [1, 2])
def test_brace_curls_keep_their_size_in_points(drawn, scale):
    t, fig = drawn
    group = mtl.add_bracket(t.loc[:, "b"], "right", kind="curly", pad=3, depth=6)
    if scale == 2:
        _resize(fig)
    xy = _points(group.layers[0].artist)
    # the end curl is a quarter circle of radius depth / 2: it reaches the middle
    # line (pad + depth / 2 out) after 3 points along the side, at any size
    middle = np.isclose(xy[:, 0], scale * W + 6 * PT)
    first = xy[middle][0]
    np.testing.assert_allclose(first[1], 3 * PT)


# Badges


@pytest.mark.parametrize("scale", [1, 2])
def test_badge_box_starts_offset_points_right_of_the_cell(drawn, scale):
    t, fig = drawn
    layer = mtl.add_badge(t.loc["x", "a"], "new", offset=2)  # drawn (1, 1)
    if scale == 2:
        _resize(fig)
    fig.canvas.draw()
    box = layer.artist.get_bbox_patch()
    x0, y0, _, y1 = _extent(box, fig)
    np.testing.assert_allclose(x0, scale * 2 / 3 * W + 2 * PT, atol=0.5)
    np.testing.assert_allclose((y0 + y1) / 2, scale * H / 2, atol=1)


def test_badge_above_and_inside(drawn):
    t, fig = drawn
    above = mtl.add_badge(t.loc["x", "a"], "a", side="above", offset=1)
    inside = mtl.add_badge(t.loc["x", "a"], "i", side="left", offset=-2)
    fig.canvas.draw()
    _, y0, _, _ = _extent(above.artist.get_bbox_patch(), fig)
    np.testing.assert_allclose(y0, 2 / 3 * H + 1 * PT, atol=0.5)
    x0, _, _, _ = _extent(inside.artist.get_bbox_patch(), fig)
    np.testing.assert_allclose(x0, W / 3 + 2 * PT, atol=0.5)


def test_badge_takes_a_box_of_its_own(drawn):
    t, _ = drawn
    layer = mtl.add_badge(t.loc["x", "a"], "rev.", bbox={"facecolor": "red"})
    assert layer.artist.get_bbox_patch().get_facecolor()[:3] == (1, 0, 0)


def test_selection_delegates(drawn):
    t, _ = drawn
    assert isinstance(t.loc[:, "b"].add_bracket("right"), mtl.LayerGroup)
    assert isinstance(t.loc["x", "a"].add_badge("new"), mtl.TextLayer)


def _ink(fig, rgb):
    """Pixel bounds (x0, y0, x1, y1, y up) of the drawn pixels of one colour."""
    fig.canvas.draw()
    image = np.asarray(fig.canvas.buffer_rgba())[..., :3].astype(int)
    rows, cols = np.nonzero((np.abs(image - rgb) < 40).all(axis=-1))
    height = image.shape[0]
    return cols.min(), height - 1 - rows.max(), cols.max(), height - 1 - rows.min()


@pytest.mark.parametrize("kind", ["square", "curly"])
def test_drawn_bracket_follows_a_resize(drawn, kind):
    # the rendered pixels, not the transform: a cached path would stay behind
    t, fig = drawn
    t.loc[:, "b"].add_bracket("left", kind=kind, color="red", pad=3, depth=6, zorder=5)
    fig.canvas.draw()
    _resize(fig)
    x0, y0, x1, y1 = _ink(fig, (255, 0, 0))
    # column b starts at 2/3 of the 800 px width; body rows span 0 .. 400 px
    assert abs(x0 - (2 / 3 * 2 * W - 9 * PT)) <= 3
    assert abs(x1 - (2 / 3 * 2 * W - 3 * PT)) <= 3
    assert y0 <= 3
    assert abs(y1 - 2 / 3 * 2 * H) <= 3


def test_drawn_brace_keeps_its_depth_in_points_after_a_resize(drawn):
    t, fig = drawn
    t.loc[:, "b"].add_bracket(
        "left", kind="curly", color="red", linewidth=3, pad=3, depth=12, zorder=5
    )
    widths = []
    for _ in range(2):
        x0, _, x1, _ = _ink(fig, (255, 0, 0))
        widths.append(x1 - x0)
        _resize(fig)
    # 12 pt deep plus a 3 pt line, at 100 dpi, while the cells double
    np.testing.assert_allclose(widths, 15 * PT, atol=2)
