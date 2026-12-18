"""Tests for the layout core: the Table object, Selection.transform and back fills."""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.patches import ConnectionPatch, Rectangle
from matplotlib.table import Table as MplTable

import mpltablelayers as mtl
from tests.sizing import equal_columns

matplotlib.use("Agg")

# Figure 4 x 3 in at 100 dpi; the axes fills the figure, so axes coordinates
# times (400, 300) are pixels.
W, H = 400, 300


@pytest.fixture
def drawn():
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.axis("off")
    data = pd.DataFrame({"a": [1, 2], "b": [3.5, None]}, index=["x", "y"])
    # bbox fills the axes: 3 drawn columns (label, a, b) of width 1/3 and
    # 3 drawn rows (header, x, y) of height 1/3
    t = mtl.table(data, ax=ax, bbox=(0, 0, 1, 1))
    equal_columns(t)  # hand-computed grid of equal columns
    fig.canvas.draw()
    yield t, fig, ax
    plt.close(fig)


def _cell_px(row, col, w=W, h=H):
    """Hand-computed pixel bounds of a drawn cell of the 3 x 3 table."""
    x0, x1 = col / 3 * w, (col + 1) / 3 * w
    y0, y1 = (2 - row) / 3 * h, (3 - row) / 3 * h
    return x0, y0, x1, y1


def test_table_returns_table_with_matplotlib_artist(drawn):
    t, _, _ = drawn
    assert isinstance(t, mtl.Table)
    assert isinstance(t.artist, MplTable)
    assert t.spec.shape == (3, 3)


def test_texts_from_data_header_and_labels(drawn):
    t, _, _ = drawn
    texts = [[t.artist[r, c].get_text().get_text() for c in range(3)] for r in range(3)]
    assert texts == [["", "a", "b"], ["x", "1", "3.5"], ["y", "2", ""]]


def test_transform_maps_unit_square_to_cell(drawn):
    t, _, _ = drawn
    sel = t.loc["y", "b"]  # drawn (2, 2)
    corners = sel.transform.transform([[0, 0], [1, 1]])
    x0, y0, x1, y1 = _cell_px(2, 2)
    np.testing.assert_allclose(corners, [[x0, y0], [x1, y1]], atol=1e-9)


def test_transform_of_block_is_bounding_box(drawn):
    t, _, _ = drawn
    sel = t.cells[0:2, 1:3]  # rows 0-1, cols 1-2
    corners = sel.transform.transform([[0, 0], [1, 1]])
    np.testing.assert_allclose(corners, [[W / 3, H / 3], [W, H]], atol=1e-9)


def test_header_and_labels_selections(drawn):
    t, _, _ = drawn
    assert t.header[0, "a"].positions == ((0, 1),)
    assert t.labels["y"].positions == ((2, 0),)
    corners = t.labels["y"].transform.transform([[0, 0], [1, 1]])
    x0, y0, x1, y1 = _cell_px(2, 0)
    np.testing.assert_allclose(corners, [[x0, y0], [x1, y1]], atol=1e-9)


def test_window_extent_and_call(drawn):
    t, fig, _ = drawn
    sel = t.iloc[0, 0]  # drawn (1, 1)
    renderer = fig.canvas.get_renderer()
    expected = _cell_px(1, 1)
    np.testing.assert_allclose(sel.get_window_extent(renderer).extents, expected)
    np.testing.assert_allclose(sel(renderer).extents, expected)


def test_window_extent_lays_out_an_undrawn_table():
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    t = mtl.table(pd.DataFrame({"a": [1]}), ax=ax, bbox=(0, 0, 1, 1))
    equal_columns(t)  # hand-computed grid of equal columns
    # 2 x 2 drawn cells; body cell (1, 1) is the bottom-right quarter
    extent = t.iloc[0, 0].get_window_extent(fig.canvas.get_renderer())
    np.testing.assert_allclose(extent.extents, (W / 2, 0, W, H / 2))
    plt.close(fig)


def test_transform_follows_figure_resize(drawn):
    t, fig, _ = drawn
    sel = t.loc["x", "a"]  # drawn (1, 1)
    transform = sel.transform  # made before the resize
    fig.set_size_inches(8, 6)
    fig.canvas.draw()
    corners = transform.transform([[0, 0], [1, 1]])
    x0, y0, x1, y1 = _cell_px(1, 1, 2 * W, 2 * H)
    np.testing.assert_allclose(corners, [[x0, y0], [x1, y1]], atol=1e-9)


def test_transform_follows_cell_sizes():
    # The table is placed by loc, not bbox, so a wider column moves the cells.
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    t = mtl.table(pd.DataFrame({"a": [1], "b": [2]}), ax=ax, loc="center")
    sel = t.loc[0, "b"]  # drawn (1, 2)
    fig.canvas.draw()
    before = sel.transform.transform([[0, 0], [1, 1]])
    # label column 2/3 of 400 px: 266.67 px is 19.2 em of 10 pt at 100 dpi
    t.cells[:, 0].set(width=19.2)
    fig.canvas.draw()
    after = sel.transform.transform([[0, 0], [1, 1]])
    # columns a and b share the last third: b spans [5/6, 1] in axes units
    np.testing.assert_allclose(after[:, 0], [W * 5 / 6, W])
    np.testing.assert_allclose(after[:, 1], before[:, 1])
    plt.close(fig)


def test_annotate_points_at_cell_before_and_after_resize(drawn):
    t, fig, ax = drawn
    sel = t.loc["y", "a"]  # drawn (2, 1)
    ann = ax.annotate("note", xy=(0.5, 1), xycoords=sel.transform)
    ann_call = ax.annotate("note", xy=(0.5, 1), xycoords=sel)
    renderer = fig.canvas.get_renderer()
    x0, _, x1, y1 = _cell_px(2, 1)
    for a in (ann, ann_call):
        np.testing.assert_allclose(
            a._get_xy(renderer, a.xy, a.xycoords), ((x0 + x1) / 2, y1)
        )
    fig.set_size_inches(8, 6)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    x0, _, x1, y1 = _cell_px(2, 1, 2 * W, 2 * H)
    for a in (ann, ann_call):
        a.update_positions(renderer)
        np.testing.assert_allclose(
            a._get_xy(renderer, a.xy, a.xycoords), ((x0 + x1) / 2, y1)
        )


def test_connection_patch_points_at_cell(drawn):
    t, fig, ax = drawn
    sel = t.loc["x", "b"]  # drawn (1, 2)
    patch = ConnectionPatch(
        xyA=(0, 0), coordsA=sel.transform, xyB=(0.5, 0.5), coordsB=ax.transAxes
    )
    ax.add_artist(patch)
    x0, y0, _, _ = _cell_px(1, 2)
    np.testing.assert_allclose(patch._get_xy(patch.xy1, patch.coords1), (x0, y0))
    fig.set_size_inches(8, 6)
    fig.canvas.draw()
    x0, y0, _, _ = _cell_px(1, 2, 2 * W, 2 * H)
    np.testing.assert_allclose(patch._get_xy(patch.xy1, patch.coords1), (x0, y0))


def test_equal_selections_share_one_live_bbox(drawn):
    t, _, _ = drawn
    assert (
        t.loc["x", "a"].transform._boxout._bbox is t.iloc[0, 0].transform._boxout._bbox
    )


def test_unbound_selection_has_no_transform():
    spec = mtl.TableSpec.from_frame(pd.DataFrame({"a": [1]}))
    sel = mtl.Selection(spec, ((0, 0),))
    with pytest.raises(ValueError, match="not bound"):
        _ = sel.transform


def test_values(drawn):
    t, _, _ = drawn
    assert t.loc["x", :].values == [1, 3.5]
    header_and_body = t.cells[0:2, 2].values
    assert header_and_body == [None, 3.5]


def test_back_fill_between_cell_fill_and_text(drawn):
    t, fig, ax = drawn
    cell = t.artist[1, 1]  # "1", drawn (1, 1)
    cell.set_facecolor("red")
    # A patch on the selection without a zorder (1) sits above the back fills
    # (0.5) and below the table's edges and texts (2.5).
    sel = t.loc["x", "a"]
    patch = Rectangle((0, 0), 1, 1, transform=sel.transform, facecolor="blue")
    ax.add_patch(patch)
    fills = [a for a in ax.get_children() if type(a).__name__ == "_CellFills"]
    assert len(fills) == 1
    assert fills[0].get_zorder() < patch.get_zorder() < t.artist.get_zorder()
    fig.canvas.draw()
    pixels = np.asarray(fig.canvas.buffer_rgba())
    x0, y0, x1, y1 = _cell_px(1, 1)
    # a pixel near the corner of the cell: no text there, inside the edge
    px = pixels[H - int(y1) + 4, int(x0) + 4]
    assert tuple(px[:3]) == (0, 0, 255)  # the blue patch covers the red fill
    # the text is drawn on top of the patch: dark pixels inside the text's box
    tx0, ty0, tx1, ty1 = cell.get_text().get_window_extent().extents
    glyphs = pixels[H - int(ty1) : H - int(ty0), int(tx0) : int(tx1)]
    assert (glyphs[..., :3].sum(axis=-1) < 200).any()


def test_back_fill_without_layer_shows_cell_colour(drawn):
    t, fig, _ = drawn
    t.artist[1, 1].set_facecolor("red")
    # the cell keeps its colour as set; the back end draws it
    assert t.artist[1, 1].get_facecolor()[:3] == (1.0, 0.0, 0.0)
    fig.canvas.draw()
    pixels = np.asarray(fig.canvas.buffer_rgba())
    x0, _, _, y1 = _cell_px(1, 1)
    assert tuple(pixels[H - int(y1) + 4, int(x0) + 4][:3]) == (255, 0, 0)


def test_back_fill_without_visible_edges():
    # The fill no longer needs a closed edge path (devdocs/memory.md gotcha).
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    t = mtl.table(pd.DataFrame({"a": [1]}), ax=ax, bbox=(0, 0, 1, 1), edges="open")
    equal_columns(t)  # hand-computed grid of equal columns
    t.artist[1, 1].set_facecolor("red")
    fig.canvas.draw()
    pixels = np.asarray(fig.canvas.buffer_rgba())
    assert tuple(pixels[H // 2 + 4, W // 2 + 4][:3]) == (255, 0, 0)
    plt.close(fig)


def test_private_matplotlib_table_api():
    # The layout core relies on these; a matplotlib release that renames them
    # breaks the layout hook.
    assert callable(MplTable._update_positions)
    assert callable(MplTable._offset)
    assert isinstance(Rectangle((0, 0), 1, 1)._facecolor, tuple)
