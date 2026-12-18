"""Tests for charts in cells: axes positions against hand-computed cell bounds."""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import mpltablelayers as mtl
from tests.sizing import equal_columns

matplotlib.use("Agg")

# Figure 4 x 3 in at 100 dpi; the axes fills the figure and the table fills the
# axes: 4 drawn columns (label, a, b, trend) and 3 drawn rows (header, x, y), each
# cell 100 px wide and 100 px high. One point is 100 / 72 px.
W, H = 400, 300
PT = 100 / 72


@pytest.fixture
def drawn():
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.axis("off")
    data = pd.DataFrame(
        {"a": [1.0, 4.0], "b": [3.0, None], "trend": [[1, 3, 2], [5, 4, 6]]},
        index=["x", "y"],
    )
    t = mtl.table(data, ax=ax, bbox=(0, 0, 1, 1))
    equal_columns(t)  # hand-computed grid of equal columns
    fig.canvas.draw()
    yield t, fig
    plt.close(fig)


def _cell_px(row, col, w=W, h=H):
    """Hand-computed pixel bounds (x0, y0, x1, y1) of a drawn cell."""
    return col / 4 * w, (2 - row) / 3 * h, (col + 1) / 4 * w, (3 - row) / 3 * h


def _position(ax, fig):
    fig.canvas.draw()
    return ax.get_position().extents * np.tile(fig.bbox.size, 2)


def _resize(fig):
    fig.set_size_inches(8, 6)


# add_axes


def test_add_axes_by_key_covers_cell_and_follows_resize(drawn):
    t, fig = drawn
    ax = t.loc["y", "a"].add_axes()  # drawn (2, 1)
    np.testing.assert_allclose(_position(ax, fig), _cell_px(2, 1), atol=1e-6)
    _resize(fig)
    np.testing.assert_allclose(
        _position(ax, fig), _cell_px(2, 1, 2 * W, 2 * H), atol=1e-6
    )


def test_add_axes_returns_plain_axes_with_transparent_face(drawn):
    t, _ = drawn
    ax = mtl.add_axes(t.loc["x", "a"])
    assert isinstance(ax, matplotlib.axes.Axes)
    assert ax.get_facecolor()[3] == 0


def test_add_axes_over_span_with_pad(drawn):
    t, fig = drawn
    ax = t.loc[["x", "y"], ["a", "b"]].add_axes(pad=(-4, 2))
    # drawn rows 1-2, columns 1-2: x 100..300, y 0..200 px
    expected = (100 + 4 * PT, 0 - 2 * PT, 300 - 4 * PT, 200 + 2 * PT)
    np.testing.assert_allclose(_position(ax, fig), expected, atol=1e-6)


def test_add_axes_by_content(drawn):
    t, fig = drawn
    ax = t.loc[t.data["a"] > 2, "a"].add_axes()  # only y: drawn (2, 1)
    np.testing.assert_allclose(_position(ax, fig), _cell_px(2, 1), atol=1e-6)


def test_add_axes_by_drawn_position_on_header(drawn):
    t, fig = drawn
    ax = t.cells[0, 1:3].add_axes()  # header cells of a and b
    np.testing.assert_allclose(_position(ax, fig), (100, 200, 300, 300), atol=1e-6)


def test_add_axes_follows_cell_size_change(drawn):
    t, fig = drawn
    ax = t.loc["x", "b"].add_axes()  # drawn (1, 2)
    t.cells[1, :].set(height=1.5)
    # the bbox table scales rows to fill: heights 1/3, 1/2, 1/3 of 7/6
    unit = H / (1 / 3 + 1 / 2 + 1 / 3)
    y0, y1 = unit / 3, unit / 3 + unit / 2
    np.testing.assert_allclose(_position(ax, fig), (200, y0, 300, y1), atol=1e-6)


# Table.plot


def test_plot_calls_fn_per_body_cell_with_values_and_kwargs(drawn):
    t, fig = drawn
    seen = []

    def fn(ax, value, **kw):
        seen.append((value, kw))

    axes = t.plot("a", fn, color="red")
    assert seen == [(1.0, {"color": "red"}), (4.0, {"color": "red"})]
    np.testing.assert_allclose(_position(axes[0], fig), _cell_px(1, 1), atol=1e-6)
    np.testing.assert_allclose(_position(axes[1], fig), _cell_px(2, 1), atol=1e-6)


def test_plot_on_multiindex_rows():
    index = pd.MultiIndex.from_tuples([("x", "y"), ("x", "z")])
    fig, ax = plt.subplots()
    t = mtl.table(pd.DataFrame({"a": [1.0, 2.0]}, index=index), ax=ax)
    seen = []
    axes = t.plot("a", lambda ax, value: seen.append(value))
    plt.close(fig)
    assert (len(axes), seen) == (2, [1.0, 2.0])


def test_plot_skips_missing_values(drawn):
    t, _ = drawn
    axes = t.plot("b", mtl.cell_bar)
    assert len(axes) == 1


def test_plot_shares_scale_by_default(drawn):
    t, fig = drawn
    axes = t.plot("a", mtl.cell_bar)
    fig.canvas.draw()
    # bars of 1 and 4 from zero: both axes on 0..4 plus the 5 % margin above
    for ax in axes:
        np.testing.assert_allclose(ax.get_xlim(), (0, 4.2))


def test_plot_own_scale_without_sharing(drawn):
    t, fig = drawn
    axes = t.plot("a", mtl.cell_bar, sharex=False)
    fig.canvas.draw()
    np.testing.assert_allclose(axes[0].get_xlim(), (0, 1.05))


def test_plot_sparkline_shared_y(drawn):
    t, fig = drawn
    axes = t.plot("trend", mtl.cell_sparkline)
    fig.canvas.draw()
    # values 1..6, 5 % margin of the range 5 on both sides
    for ax in axes:
        np.testing.assert_allclose(ax.get_ylim(), (0.75, 6.25))


def test_plot_blanks_covered_texts_unless_asked(drawn):
    t, _ = drawn
    t.plot("trend", mtl.cell_sparkline)
    assert t.backend.cell(1, 3).get_text().get_text() == ""
    t.plot("a", mtl.cell_dot, keep_text=True)
    assert t.backend.cell(1, 1).get_text().get_text() == "1.0"


# plot functions


def test_plot_column_is_the_function_form(drawn):
    t, fig = drawn
    axes = mtl.plot_column(t, "a", mtl.cell_bar)
    np.testing.assert_allclose(_position(axes[1], fig), _cell_px(2, 1), atol=1e-6)


def test_cell_range_draws_line_and_mark():
    fig, ax = plt.subplots()
    mtl.cell_range(ax, (2, 5, 4))
    line, mark = ax.lines
    np.testing.assert_allclose(line.get_xdata(), (2, 5))
    np.testing.assert_allclose(mark.get_xdata(), (4,))
    plt.close(fig)


def test_cell_range_rejects_wrong_length():
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="low, high"):
        mtl.cell_range(ax, (1,))
    plt.close(fig)


def test_cell_sparkline_end_dot_on_last_value():
    fig, ax = plt.subplots()
    mtl.cell_sparkline(ax, [3, 1, 2])
    line, dot = ax.lines
    np.testing.assert_allclose(dot.get_xydata(), [[2, 2]])
    assert not ax.axison
    plt.close(fig)


def test_cell_winloss_bars_by_sign_and_no_bar_for_a_draw():
    fig, ax = plt.subplots()
    # wins at x = 0 and 3, a loss at x = 1, a draw (no bar) at x = 2
    mtl.cell_winloss(ax, [3, -1, 0, 1], color="blue", loss_color="red")
    bars = ax.patches
    assert [b.get_x() + b.get_width() / 2 for b in bars] == [0, 1, 3]
    assert [b.get_height() for b in bars] == [1, -1, 1]
    colors = [matplotlib.colors.to_hex(b.get_facecolor()) for b in bars]
    assert colors == ["#0000ff", "#ff0000", "#0000ff"]
    assert ax.get_xlim() == (-0.5, 3.5)
    plt.close(fig)


def test_cell_bullet_ranges_bar_and_target():
    fig, ax = plt.subplots()
    mtl.cell_bullet(ax, 70, target=80, ranges=(50, 75, 100))
    *bands, bar = ax.patches
    # bands 0-50, 50-75, 75-100, from dark to light grey
    assert [(b.get_x(), b.get_width()) for b in bands] == [(0, 50), (50, 25), (75, 25)]
    greys = [b.get_facecolor()[0] for b in bands]
    assert greys == sorted(greys)
    assert (bar.get_x(), bar.get_width()) == (0, 70)
    (mark,) = ax.lines
    np.testing.assert_allclose(mark.get_xdata(), (80, 80))
    plt.close(fig)


def test_cell_bullet_pair_gives_own_target_and_no_ranges():
    fig, ax = plt.subplots()
    mtl.cell_bullet(ax, (42, 60), target=10)
    (bar,) = ax.patches
    assert bar.get_width() == 42
    np.testing.assert_allclose(ax.lines[0].get_xdata(), (60, 60))
    plt.close(fig)


def test_cell_bullet_rejects_wrong_length():
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="value, target"):
        mtl.cell_bullet(ax, (1, 2, 3))
    plt.close(fig)


def test_plot_column_with_bullet_pairs():
    fig, ax = plt.subplots()
    data = pd.DataFrame({"Goal": [(3.0, 4.0), (5.0, 4.0)]}, index=["x", "y"])
    t = mtl.table(data, ax=ax)
    axes = t.plot("Goal", mtl.cell_bullet)
    assert [a.patches[0].get_width() for a in axes] == [3, 5]
    plt.close(fig)


# axis_off: cell axes have no axis lines, ticks, tick labels or grid by default

# a house style that draws every axis part in pure red
RED_AXES = {
    "axes.edgecolor": "red",
    "axes.grid": True,
    "grid.color": "red",
    "xtick.color": "red",
    "ytick.color": "red",
    "xtick.labelcolor": "red",
    "ytick.labelcolor": "red",
}
CELL_AXES = ["add_axes", "add_row_axes", "add_column_axes"]


def _red_pixels(fig):
    fig.canvas.draw()
    rgba = np.asarray(fig.canvas.buffer_rgba())
    return int(
        ((rgba[..., 0] == 255) & (rgba[..., 1] == 0) & (rgba[..., 2] == 0)).sum()
    )


@pytest.mark.parametrize("name", CELL_AXES)
def test_cell_axes_have_the_axis_off_by_default(drawn, name):
    t, _ = drawn
    sel = t.cells[1:, 1:3]
    assert not getattr(sel, name)().axison
    assert not getattr(mtl, name)(sel).axison
    assert getattr(sel, name)(axis_off=False).axison


@pytest.mark.parametrize("name", CELL_AXES)
def test_cell_axes_draw_no_ticks_or_grid_in_the_cells(name):
    # rendered pixels: a house style in rcParams must not put axis parts in a cell
    with matplotlib.rc_context(RED_AXES):
        fig = plt.figure(figsize=(4, 3), dpi=100)
        ax = fig.add_axes((0.2, 0.2, 0.6, 0.6))
        ax.axis("off")
        data = pd.DataFrame({"a": [1.0, 4.0], "b": [3.0, 2.0]}, index=["x", "y"])
        t = mtl.table(data, ax=ax, bbox=(0, 0, 1, 1))
        equal_columns(t)  # hand-computed grid of equal columns
        sel = t.cells[1:, 1:]
        cell_ax = getattr(sel, name)()
        assert _red_pixels(fig) == 0
        cell_ax.remove()
        getattr(sel, name)(axis_off=False)
        assert _red_pixels(fig) > 0
    plt.close(fig)
