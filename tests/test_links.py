"""Tests for table-to-chart links: drawn positions against hand-computed bounds."""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import to_rgba
from matplotlib.lines import Line2D
from matplotlib.patches import ConnectionPatch, Rectangle

import mpltablelayers as mtl
from tests.sizing import equal_columns

matplotlib.use("Agg")

# Figure 4 x 3 in at 100 dpi; the axes fills the figure and the table fills the
# axes: 4 drawn columns (label, a, b, c) and 3 drawn rows (header, x, y), each
# cell 100 px wide and 100 px high. One point is 100 / 72 px.
PT = 100 / 72


@pytest.fixture
def drawn():
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.axis("off")
    data = pd.DataFrame(
        {"a": [1.0, 4.0], "b": [3.0, 2.0], "c": [5.0, 6.0]}, index=["x", "y"]
    )
    t = mtl.table(data, ax=ax, bbox=(0, 0, 1, 1))
    equal_columns(t)  # hand-computed grid of equal columns
    fig.canvas.draw()
    yield t, fig
    plt.close(fig)


def _data_px(ax, points):
    ax.figure.canvas.draw()
    return ax.transData.transform(points)


def _path_px(patch):
    patch.figure.canvas.draw()
    return patch.get_transform().transform(patch.get_path().vertices)


def _resize(fig):
    fig.set_size_inches(8, 6)


# add_row_axes


def test_row_axes_maps_x_to_cell_centres_and_edges(drawn):
    t, fig = drawn
    ax = t.loc["x", :].add_row_axes()  # drawn row 1, columns 1-3: x 100..400
    ax.set_ylim(0, 1)
    xs = _data_px(ax, [(-0.5, 0), (0, 0), (0.5, 0), (1, 0), (2, 0), (2.5, 0)])[:, 0]
    np.testing.assert_allclose(xs, [100, 150, 200, 250, 350, 400], atol=1e-6)
    _resize(fig)
    xs = _data_px(ax, [(0, 0), (2, 0)])[:, 0]
    np.testing.assert_allclose(xs, [300, 700], atol=1e-6)


def test_row_axes_y_is_free_over_the_row(drawn):
    t, _ = drawn
    ax = t.loc["x", :].add_row_axes()  # drawn row 1: y 100..200 px
    ax.set_ylim(0, 10)
    ys = _data_px(ax, [(0, 0), (0, 5), (0, 10)])[:, 1]
    np.testing.assert_allclose(ys, [100, 150, 200], atol=1e-6)
    assert ax.get_yscale() == "linear"


def test_row_axes_follows_columns_of_other_widths(drawn):
    t, fig = drawn
    # 160 px is 11.52 em of 10 pt at 100 dpi; the other columns share 240 px
    t.cells[:, 2].set(width=11.52)
    # widths 1:1:2:1 of 400 px: columns at 0, 80, 160, 320, 400
    ax = t.loc["x", :].add_row_axes()
    xs = _data_px(ax, [(-0.5, 0), (0, 0), (0.5, 0), (1, 0), (1.5, 0), (2, 0)])[:, 0]
    np.testing.assert_allclose(xs, [80, 120, 160, 240, 320, 360], atol=1e-6)


def _red_columns(fig):
    """Return the mean x, in pixels, of the pure red pixels of the drawn figure."""
    fig.canvas.draw()
    rgba = np.asarray(fig.canvas.buffer_rgba())
    red = (rgba[..., 0] > 200) & (rgba[..., 1] < 60) & (rgba[..., 2] < 60)
    return np.nonzero(red)[1].mean()


def test_row_axes_follows_columns_of_other_widths_after_resize(drawn):
    t, fig = drawn
    t.cells[:, 2].set(width=11.52)  # 160 px at 100 dpi, also after the resize
    ax = t.loc["x", :].add_row_axes()
    fig.canvas.draw()
    _resize(fig)
    # 800 px: column 2 keeps 160 px, the other three share 640 px; columns at 0,
    # 213.33, 426.67, 586.67, 800
    xs = _data_px(ax, [(-0.5, 0), (0, 0), (0.5, 0), (1, 0), (1.5, 0), (2, 0)])[:, 0]
    expected = [640 / 3, 320, 1280 / 3, 506.6667, 1760 / 3, 2080 / 3]
    np.testing.assert_allclose(xs, expected, atol=1e-3)


def test_row_axes_line_is_drawn_on_the_new_centre_after_resize(drawn):
    # the drawn pixels, not only the transform: Line2D caches its transformed path
    t, fig = drawn
    ax = t.loc["x", :].add_row_axes(pad=(-6, 0))
    ax.set_ylim(0, 1)
    ax.plot([1, 1], [0.2, 0.8], color="red", linewidth=3)
    assert abs(_red_columns(fig) - 250) < 1.5
    _resize(fig)
    assert abs(_red_columns(fig) - 500) < 1.5


def test_row_axes_line_follows_a_column_widened_after_the_first_draw(drawn):
    t, fig = drawn
    ax = t.loc["x", :].add_row_axes()
    ax.set_ylim(0, 1)
    ax.plot([1, 1], [0.2, 0.8], color="red", linewidth=3)
    assert abs(_red_columns(fig) - 250) < 1.5
    t.cells[:, 1].set(width=11.52)  # 160 px; the other columns share 240 px
    # widths 1:2:1:1 of 400 px: column "b" from 240 to 320 px
    assert abs(_red_columns(fig) - 280) < 1.5


def test_row_axes_centres_stay_with_pad(drawn):
    t, fig = drawn
    ax = t.loc["x", :].add_row_axes(pad=(-6, 0))
    xs = _data_px(ax, [(0, 0), (1, 0), (2, 0)])[:, 0]
    np.testing.assert_allclose(xs, [150, 250, 350], atol=1e-6)
    # the pad stays 6 pt while the cells double: the map is refitted
    _resize(fig)
    fig.canvas.draw()
    ax.set_ylim(0, 2)  # recomputes the view box from the x limits as well
    xs = _data_px(ax, [(-0.5, 0), (0, 0), (2, 0)])[:, 0]
    np.testing.assert_allclose(xs, [200, 300, 700], atol=1e-6)


def test_row_axes_over_a_gap_puts_the_boundary_in_its_middle(drawn):
    t, _ = drawn
    ax = t.loc["x", ["a", "c"]].add_row_axes()  # columns 1 and 3: 100..200, 300..400
    xs = _data_px(ax, [(0, 0), (0.5, 0), (1, 0)])[:, 0]
    np.testing.assert_allclose(xs, [150, 250, 350], atol=1e-6)


def test_row_axes_extends_linearly_beyond_the_edges(drawn):
    t, _ = drawn
    ax = t.loc["x", :].add_row_axes()
    xs = _data_px(ax, [(-1, 0), (3, 0)])[:, 0]
    np.testing.assert_allclose(xs, [50, 450], atol=1e-6)


def test_row_axes_inverse_maps_back(drawn):
    t, _ = drawn
    ax = t.loc["x", :].add_row_axes()
    ax.set_ylim(0, 1)
    points = [(-0.5, 0), (0.3, 0), (2.2, 0)]
    back = ax.transData.inverted().transform(_data_px(ax, points))
    np.testing.assert_allclose(back[:, 0], [-0.5, 0.3, 2.2], atol=1e-9)


# add_column_axes


def test_column_axes_maps_y_to_row_centres_from_the_top(drawn):
    t, fig = drawn
    ax = t.loc[:, "a"].add_column_axes()  # drawn rows 1-2: y 200..0 px
    ys = _data_px(ax, [(0, -0.5), (0, 0), (0, 0.5), (0, 1), (0, 1.5)])[:, 1]
    np.testing.assert_allclose(ys, [200, 150, 100, 50, 0], atol=1e-6)
    _resize(fig)
    ys = _data_px(ax, [(0, 0), (0, 1)])[:, 1]
    np.testing.assert_allclose(ys, [300, 100], atol=1e-6)


def test_column_axes_bar_fills_its_row(drawn):
    t, _ = drawn
    ax = t.loc[:, "a"].add_column_axes()
    ax.set_xlim(0, 10)
    bars = ax.barh([0, 1], [5, 10], height=1)
    ax.figure.canvas.draw()
    np.testing.assert_allclose(
        bars.patches[1].get_window_extent().extents, (100, 0, 200, 100), atol=1e-6
    )


# add_color_key


def test_color_key_patch_sits_before_the_label_cell(drawn):
    t, fig = drawn
    group = t.labels[:].add_color_key(["red", "blue"])  # label cells (1, 0), (2, 0)
    fig.canvas.draw()
    first = group.layers[0].artist
    assert isinstance(first, Rectangle)
    expected = (-11 * PT, 150 - 4 * PT, -3 * PT, 150 + 4 * PT)
    np.testing.assert_allclose(first.get_window_extent().extents, expected, atol=1e-6)
    _resize(fig)
    fig.canvas.draw()
    expected = (-11 * PT, 300 - 4 * PT, -3 * PT, 300 + 4 * PT)
    np.testing.assert_allclose(first.get_window_extent().extents, expected, atol=1e-6)


def test_color_key_right_side_inside_with_negative_pad(drawn):
    t, fig = drawn
    group = t.labels[["y"]].add_color_key(["red"], side="right", pad=-12, size=6)
    fig.canvas.draw()
    # centre 12 - 3 = 9 pt inside the right edge (100 px) of cell (2, 0)
    expected = (100 - 12 * PT, 50 - 3 * PT, 100 - 6 * PT, 50 + 3 * PT)
    np.testing.assert_allclose(
        group.artist.get_window_extent().extents, expected, atol=1e-6
    )


def test_color_key_line_is_drawn_on_the_cell_after_resize(drawn):
    t, fig = drawn
    t.labels[["x"]].add_color_key(["red"], kind="line", side="right", pad=-12)
    t.artist.set_visible(False)  # only the swatch is red; hide the cell edges too
    # centre 12 - 4 = 8 pt inside the right edge of cell (1, 0)
    assert abs(_red_columns(fig) - (100 - 8 * PT)) < 1.5
    _resize(fig)
    assert abs(_red_columns(fig) - (200 - 8 * PT)) < 1.5


def test_color_key_takes_colours_and_kinds_of_chart_artists(drawn):
    t, _ = drawn
    chart = t.artist.axes.figure.add_axes((0.5, 0, 0.5, 0.5))
    (line,) = chart.plot([0, 1], color="#c0504d", linestyle="--", linewidth=2)
    bars = chart.bar([0, 1], [1, 2], color=["#4a7ab5", "0.75"])
    lines = t.labels[:].add_color_key([line, bars.patches[0]])
    swatch_line, swatch_patch = (layer.artist for layer in lines.layers)
    assert isinstance(swatch_line, Line2D)
    assert to_rgba(swatch_line.get_color()) == to_rgba("#c0504d")
    assert swatch_line.get_linestyle() == "--"
    assert swatch_line.get_linewidth() == 2
    assert isinstance(swatch_patch, Rectangle)
    assert to_rgba(swatch_patch.get_facecolor()) == to_rgba("#4a7ab5")
    dots = chart.scatter([0], [0], color="green")
    marker = t.labels[["x"]].add_color_key([dots], kind="marker").artist
    assert marker.get_marker() == "o"
    assert to_rgba(marker.get_color()) == to_rgba("green")


def test_color_key_needs_one_item_per_cell(drawn):
    t, _ = drawn
    with pytest.raises(ValueError, match="2 cells"):
        t.labels[:].add_color_key(["red"])
    with pytest.raises(TypeError, match="not one string"):
        t.labels[:].add_color_key("red")


def test_color_key_removes_with_its_group(drawn):
    t, _ = drawn
    group = t.labels[:].add_color_key(["red", "blue"])
    ax = t.artist.axes
    assert all(a in ax.get_children() for a in group.artists)
    group.remove()
    assert not group.artists


# add_connection


def test_add_connection_runs_from_cell_to_data_point_and_follows_resize(drawn):
    t, fig = drawn
    chart = fig.add_axes((0.5, 0, 0.5, 0.5))  # x 200..400, y 0..150 px
    chart.set(xlim=(0, 10), ylim=(0, 10))
    layer = t.loc["x", "a"].add_connection(
        (5, 5), chart
    )  # from (200, 150) to (300, 75)
    assert isinstance(layer.artist, ConnectionPatch)
    vertices = _path_px(layer.artist)
    np.testing.assert_allclose(
        [vertices[0], vertices[-1]], [(200, 150), (300, 75)], atol=1e-6
    )
    _resize(fig)
    vertices = _path_px(layer.artist)
    np.testing.assert_allclose(
        [vertices[0], vertices[-1]], [(400, 300), (600, 150)], atol=1e-6
    )
    chart.set_xlim(0, 5)  # the end point moves with the limits
    vertices = _path_px(layer.artist)
    np.testing.assert_allclose(vertices[-1], (800, 150), atol=1e-6)


@pytest.fixture
def two_tables():
    # Figure 8 x 3 in at 100 dpi: two tables side by side, each 400 x 300 px with
    # cells of 100 x 100 px; the right table starts at x = 400
    fig = plt.figure(figsize=(8, 3), dpi=100)
    data = pd.DataFrame(
        {"a": [1.0, 4.0], "b": [3.0, 2.0], "c": [5.0, 6.0]}, index=["x", "y"]
    )
    tables = []
    for left in (0, 0.5):
        ax = fig.add_axes((left, 0, 0.5, 1))
        ax.axis("off")
        t = mtl.table(data, ax=ax, bbox=(0, 0, 1, 1))
        equal_columns(t)
        tables.append(t)
    fig.canvas.draw()
    yield tables[0], tables[1], fig
    plt.close(fig)


def test_add_connection_to_a_cell_of_another_table_follows_resize(two_tables):
    left, right, fig = two_tables
    # from the right middle of left "x", "c" (400, 150) to the left middle of
    # right "y", "a" (500, 50)
    left.loc["x", "c"].add_connection(right.loc["y", "a"], color="red", linewidth=3)
    assert _red_box(fig) == pytest.approx((400, 50, 500, 150), abs=3)
    _resize_wide(fig)  # 1600 x 600 px: every length doubles
    assert _red_box(fig) == pytest.approx((800, 100, 1000, 300), abs=3)


def test_add_connection_to_a_point_of_another_selection(two_tables):
    left, right, fig = two_tables
    # to the top middle of right "x", :: (650, 200); from (400, 150)
    layer = left.loc["x", "c"].add_connection(
        right.loc["x", :], to_xy=(0.5, 1), color="red", linewidth=3
    )
    vertices = _path_px(layer.artist)
    np.testing.assert_allclose(
        [vertices[0], vertices[-1]], [(400, 150), (650, 200)], atol=1e-6
    )
    assert _red_box(fig) == pytest.approx((400, 150, 650, 200), abs=3)


def test_add_connection_needs_axes_only_for_a_data_point(two_tables):
    left, right, fig = two_tables
    with pytest.raises(TypeError, match="axes"):
        left.loc["x", "c"].add_connection((0, 0))
    with pytest.raises(TypeError, match="axes"):
        left.loc["x", "c"].add_connection(right.loc["x", "a"], fig.axes[1])


def _resize_wide(fig):
    fig.set_size_inches(16, 6)


# a chart row: an empty row at the end of the data, under the table


@pytest.fixture(params=[("_", None), ""], ids=["marker-key", "flat-empty-label"])
def chart_row(request):
    # 4 drawn rows (header, x, y, chart row); the chart row twice as high: 5 units
    # of 60 px, so the chart row spans y 0..120 px, row "y" 120..180 px
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.axis("off")
    if request.param == "":
        index = pd.Index(["x", "y", ""])
    else:
        index = pd.MultiIndex.from_tuples([("x", None), ("y", None), request.param])
    data = pd.DataFrame(
        {"a": [1.0, 4.0, None], "b": [3.0, 2.0, None], "c": [5.0, 6.0, None]},
        index=index,
    )
    t = mtl.table(data, ax=ax, bbox=(0, 0, 1, 1))
    equal_columns(t)  # hand-computed grid of equal columns
    yield t, fig
    plt.close(fig)


def test_an_empty_last_row_is_drawn_and_selectable(chart_row):
    t, fig = chart_row
    assert t.spec.shape == (4, 4)
    assert len(t.data) == 2
    t.cells[-1, :].set(height=2)
    fig.canvas.draw()
    extent = t.cells[-1, 1:].get_window_extent()
    np.testing.assert_allclose(extent.bounds, (100, 0, 300, 120), atol=1e-6)


def test_chart_row_axes_covers_the_empty_last_row_after_resize(chart_row):
    t, fig = chart_row
    t.cells[-1, :].set(height=2)
    ax = t.cells[-1, 1:].add_row_axes()
    ax.set_ylim(0, 1)
    ax.add_patch(Rectangle((-0.5, 0), 3, 1, color="red"))
    assert _red_box(fig) == pytest.approx((100, 0, 400, 120), abs=1)
    _resize(fig)  # 800 x 600 px: every length doubles
    ax.set_ylim(0, 1)
    assert _red_box(fig) == pytest.approx((200, 0, 800, 240), abs=1)


def _red_box(fig):
    """Return (x0, y0, x1, y1) of the pure red pixels, y up from the bottom."""
    fig.canvas.draw()
    rgba = np.asarray(fig.canvas.buffer_rgba())
    red = (rgba[..., 0] > 200) & (rgba[..., 1] < 60) & (rgba[..., 2] < 60)
    rows, cols = np.nonzero(red)
    height = rgba.shape[0]
    return (cols.min(), height - 1 - rows.max(), cols.max() + 1, height - rows.min())
