"""Tests for data bars and icons: drawn positions against hand-computed pixels."""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import to_rgba

import mpltablelayers as mtl
from mpltablelayers._backend import FILL_ZORDER, TABLE_ZORDER
from tests.sizing import equal_columns

matplotlib.use("Agg")

# Figure 4 x 3 in at 100 dpi; the table fills it: 3 drawn columns (label, a, b)
# and 3 drawn rows (header, x, y), each cell 400 / 3 px wide and 100 px high.
# One point is 100 / 72 px.
W, H = 400, 300
CW, CH = W / 3, H / 3
PT = 100 / 72


def _backend_param(name):
    if name == "matplotlib":
        return pytest.param(name)
    try:
        __import__(name)
    except ImportError:
        mark = pytest.mark.skip(reason=f"{name} is not installed (uv sync --group doc)")
        return pytest.param(name, marks=mark)
    return pytest.param(name)


BACKENDS = [_backend_param("matplotlib"), _backend_param("blume")]


def _draw(data, backend):
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.axis("off")
    t = mtl.table(data, ax=ax, bbox=(0, 0, 1, 1), backend=backend)
    equal_columns(t)  # hand-computed grid of equal columns
    fig.canvas.draw()
    return t, fig


@pytest.fixture(params=BACKENDS)
def drawn(request):
    # values 1, 2 / 3, NaN: the shared scale is 0 to 3
    data = pd.DataFrame({"a": [1.0, 2.0], "b": [3.0, None]}, index=["x", "y"])
    t, fig = _draw(data, request.param)
    yield t, fig
    plt.close(fig)


@pytest.fixture(params=BACKENDS)
def signed(request):
    # values -1, 2 / 0.5, -0.5: the shared scale is -1 to 2, zero at a third
    data = pd.DataFrame({"a": [-1.0, 2.0], "b": [0.5, -0.5]}, index=["x", "y"])
    t, fig = _draw(data, request.param)
    yield t, fig
    plt.close(fig)


def _extent(artist, fig):
    return artist.get_window_extent(fig.canvas.get_renderer()).extents


def _bar_px(row, col, start, stop, pad=2, height=0.6, w=CW, h=CH):
    """Pixel bounds of a bar from `start` to `stop` (fractions of the padded cell)."""
    x0 = col * w + pad * PT
    inner = w - 2 * pad * PT
    y0 = (2 - row) * h + (1 - height) / 2 * h
    return x0 + start * inner, y0, x0 + stop * inner, y0 + height * h


# Data bars


def test_data_bars_share_one_scale_and_skip_nan(drawn):
    t, fig = drawn
    group = mtl.data_bars(t.loc[:, :])
    # 3 values, NaN skipped; no zero line, the scale starts at 0
    assert [layer.selection.positions for layer in group.layers] == [
        ((1, 1),),
        ((1, 2),),
        ((2, 1),),
    ]
    extents = [_extent(layer.artist, fig) for layer in group.layers]
    expected = [
        _bar_px(1, 1, 0, 1 / 3),
        _bar_px(1, 2, 0, 1),
        _bar_px(2, 1, 0, 2 / 3),
    ]
    np.testing.assert_allclose(extents, expected)


def test_data_bars_follow_the_cells_after_resize(drawn):
    t, fig = drawn
    group = mtl.data_bars(t.loc["x", "b"], height=0.5, pad=4)  # value 3, full width
    fig.set_size_inches(8, 6)
    fig.canvas.draw()
    expected = _bar_px(1, 2, 0, 1, pad=4, height=0.5, w=2 * CW, h=2 * CH)
    np.testing.assert_allclose(_extent(group.layers[0].artist, fig), expected)


def test_data_bars_sit_above_the_fill_and_below_the_text(drawn):
    t, _ = drawn
    bar = mtl.data_bars(t.loc[:, "a"]).layers[0].artist
    assert FILL_ZORDER < bar.get_zorder() < TABLE_ZORDER


def test_data_bars_with_negative_values_start_at_a_zero_line(signed):
    t, fig = signed
    group = mtl.data_bars(t.loc[:, :], color="blue", negative_color="red")
    bars = [layer.artist for layer in group.layers if layer in group.bars]
    zero = 1 / 3
    expected = [
        _bar_px(1, 1, 0, zero),  # -1
        _bar_px(1, 2, zero, zero + 0.5 / 3),  # 0.5
        _bar_px(2, 1, zero, 1),  # 2
        _bar_px(2, 2, zero - 0.5 / 3, zero),  # -0.5
    ]
    np.testing.assert_allclose([_extent(b, fig) for b in bars], expected)
    colors = [to_rgba(b.get_facecolor()) for b in bars]
    assert colors == [to_rgba(c) for c in ("red", "blue", "blue", "red")]
    # one zero line per cell, through the zero of the scale, the cell's full height
    lines = group.zero_lines
    assert len(lines) == 4
    for layer in lines:
        row, col = layer.selection.positions[0]
        x = _bar_px(row, col, zero, zero)[0]
        y0, y1 = (2 - row) * CH, (3 - row) * CH
        np.testing.assert_allclose(_extent(layer.artist, fig), (x, y0, x, y1))


def test_data_bars_without_zero_line(signed):
    t, _ = signed
    group = mtl.data_bars(t.loc[:, :], zero_line=False)
    assert group.zero_lines == []
    assert len(group.layers) == 4


def test_data_bars_with_fixed_limits_clip_to_the_cell(drawn):
    t, fig = drawn
    group = mtl.data_bars(t.loc["x", :], vmin=0, vmax=2)  # 1 and 3
    extents = [_extent(layer.artist, fig) for layer in group.layers]
    np.testing.assert_allclose(extents, [_bar_px(1, 1, 0, 0.5), _bar_px(1, 2, 0, 1)])


def test_data_bars_reject_a_selection_without_numbers(drawn):
    t, _ = drawn
    with pytest.raises(ValueError, match="no numeric value"):
        mtl.data_bars(t.header[:])


# Icons


def test_add_icons_picks_glyph_and_colour_by_threshold(drawn):
    t, fig = drawn
    group = mtl.icons(
        t.loc[:, :], [1.5, 3], ["L", "M", "H"], colors=["red", "grey", "blue"]
    )
    texts = [layer.artist for layer in group.layers]
    # 1 < 1.5: L; 2 in [1.5, 3): M; 3 >= 3: H; NaN: nothing
    assert [a.get_text() for a in texts] == ["L", "H", "M"]
    assert [a.get_color() for a in texts] == ["red", "blue", "grey"]
    # left of the cell, 3 points in, centred in the row
    x0, y0, _, y1 = _extent(texts[0], fig)
    assert x0 == pytest.approx(CW + 3 * PT)
    assert (y0 + y1) / 2 == pytest.approx(1.5 * CH, abs=1.5)


def test_add_icons_on_the_right(drawn):
    t, fig = drawn
    icon = mtl.icons(t.loc["x", "a"], [0], ["o", "+"], loc="right").layers[0]
    assert _extent(icon.artist, fig)[2] == pytest.approx(2 * CW - 3 * PT)


def test_add_icons_needs_one_icon_more_than_thresholds(drawn):
    t, _ = drawn
    with pytest.raises(ValueError, match="one icon more"):
        mtl.icons(t.loc[:, :], [1, 2], ["a", "b"])


def test_delta_arrows_by_sign_and_none_at_zero():
    data = pd.DataFrame({"d": [1.5, -0.2, 0.0, None]}, index=list("wxyz"))
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    t = mtl.table(data, ax=ax, bbox=(0, 0, 1, 1))
    equal_columns(t)  # hand-computed grid of equal columns
    group = mtl.delta_arrows(t.loc[:, "d"], colors=("blue", "red"))
    arrows = [layer.artist for layer in group.layers]
    assert [a.get_text() for a in arrows] == ["▲", "▼"]
    assert [a.get_color() for a in arrows] == ["blue", "red"]
    assert [layer.selection.positions for layer in group.layers] == [
        ((1, 1),),
        ((2, 1),),
    ]
    plt.close(fig)


@pytest.mark.parametrize(
    ("method", "args"),
    [("data_bars", ()), ("icons", ([2], ["a", "b"])), ("delta_arrows", ())],
)
def test_selection_methods_delegate(drawn, method, args):
    t, _ = drawn
    sel = t.loc[:, "a"]
    group = getattr(sel, method)(*args)
    assert isinstance(group, mtl.LayerGroup)
    assert group.selection is sel
