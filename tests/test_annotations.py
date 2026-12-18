"""Tests for CellEllipse and add_table_cell_annotation."""

import matplotlib
import matplotlib.pyplot as plt
import pytest
from matplotlib.patches import Ellipse

import mpltablelayers

matplotlib.use("Agg")


@pytest.fixture
def simple_table():
    fig, ax = plt.subplots()
    ax.axis("off")
    table = ax.table(
        cellText=[["a", "b"], ["c", "d"]],
        colLabels=["X", "Y"],
        loc="center",
    )
    table.scale(1, 1.5)
    fig.canvas.draw()
    yield table, ax, fig
    plt.close(fig)


def test_add_table_cell_annotation_returns_cell_ellipse(simple_table):
    table, ax, fig = simple_table
    ann = mpltablelayers.add_table_cell_annotation(table, y0x0=(1, 0))
    assert isinstance(ann, mpltablelayers.CellEllipse)


def test_cell_ellipse_is_ellipse_subclass(simple_table):
    table, ax, fig = simple_table
    ann = mpltablelayers.add_table_cell_annotation(table, y0x0=(1, 0))
    assert isinstance(ann, Ellipse)


def test_cell_ellipse_edgecolor(simple_table):
    table, ax, fig = simple_table
    ann = mpltablelayers.add_table_cell_annotation(table, y0x0=(1, 0), edgecolor="blue")
    assert ann.get_edgecolor()[:3] == pytest.approx((0.0, 0.0, 1.0), abs=1e-3)


def test_cell_ellipse_circle_equal_axes(simple_table):
    table, ax, fig = simple_table
    ann = mpltablelayers.add_table_cell_annotation(table, y0x0=(1, 0), circle=True)
    assert ann.get_width() == pytest.approx(ann.get_height(), rel=1e-6)


def test_cell_ellipse_bounds_set_on_construction(simple_table):
    # Regression: the bounds stayed at the placeholder (0, 0), 1 x 1 until the
    # table moved a cell. Two columns share the axes width, so cell (1, 0)
    # spans x in [0, 0.5]: centre x = 0.25, width = 0.5 + 2 * 0.1 padding.
    table, ax, fig = simple_table
    ann = mpltablelayers.add_table_cell_annotation(table, y0x0=(1, 0))
    cell = table.get_celld()[(1, 0)]
    cx, cy = ann.get_center()
    assert cx == pytest.approx(0.25, abs=1e-9)
    assert cy == pytest.approx(cell.get_y() + cell.get_height() / 2, abs=1e-9)
    assert ann.get_width() == pytest.approx(0.7, abs=1e-9)
    assert ann.get_height() == pytest.approx(cell.get_height() + 0.2, abs=1e-9)


def test_cell_ellipse_tracks_anchor(simple_table):
    # The region is one cell, so moving it by 0.1 moves both edges by 0.1:
    # centre x goes from 0.25 to 0.35.
    table, ax, fig = simple_table
    ann = mpltablelayers.add_table_cell_annotation(table, y0x0=(1, 0))
    anchor = table.get_celld()[(1, 0)]
    anchor.set_x(anchor.get_x() + 0.1)
    cx_after, _ = ann.get_center()
    assert cx_after == pytest.approx(0.35, abs=1e-9)
