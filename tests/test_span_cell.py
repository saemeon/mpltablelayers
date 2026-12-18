"""Tests for SpanCell and add_table_multispan_cell."""

import matplotlib
import matplotlib.pyplot as plt
import pytest

import mpltablelayers
from mpltablelayers import SpanCell, add_table_multispan_cell

matplotlib.use("Agg")


@pytest.fixture
def table_and_fig():
    fig, ax = plt.subplots()
    table = ax.table(cellText=[["a", "b", "c"]] * 3, loc="center")
    yield table, fig
    plt.close(fig)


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
    yield table
    plt.close(fig)


class TestSpanCell:
    def test_is_cell_subclass(self, table_and_fig):
        table, _ = table_and_fig
        span = add_table_multispan_cell(table, (2, 0), 2, 1)
        assert isinstance(span, SpanCell)

    def test_update_bounds_on_anchor_move(self, table_and_fig):
        # Widening column 0 moves column 1; the span follows at the next layout.
        table, fig = table_and_fig
        span = add_table_multispan_cell(table, (2, 1), 1, 1)
        fig.canvas.draw()
        x_before = span.get_x()
        for row in range(3):
            cell = table.get_celld()[(row, 0)]
            cell.set_width(cell.get_width() + 0.1)
        fig.canvas.draw()
        anchor = table.get_celld()[(2, 1)]
        assert span.get_x() == pytest.approx(anchor.get_x(), abs=1e-12)
        assert span.get_x() != pytest.approx(x_before, abs=1e-6)

    def test_update_bounds_on_anchor_resize(self, table_and_fig):
        table, fig = table_and_fig
        span = add_table_multispan_cell(table, (2, 0), 2, 1)
        fig.canvas.draw()
        for row in range(3):
            cell = table.get_celld()[(row, 1)]
            cell.set_width(cell.get_width() * 2)
        fig.canvas.draw()
        # columns 0 and 1 are 1/3 and 2/3 wide before the table is centred
        assert span.get_width() == pytest.approx(1.0, abs=1e-12)

    def test_facecolor(self, table_and_fig):
        table, _ = table_and_fig
        span = add_table_multispan_cell(table, (2, 0), 2, 1, facecolor="red")
        assert span.get_facecolor() == matplotlib.colors.to_rgba("red")

    def test_default_zorder(self, table_and_fig):
        table, _ = table_and_fig
        span = add_table_multispan_cell(table, (2, 0), 2, 1)
        assert span.get_zorder() == -1

    def test_custom_zorder(self, table_and_fig):
        table, _ = table_and_fig
        span = add_table_multispan_cell(table, (2, 0), 2, 1, zorder=5)
        assert span.get_zorder() == 5

    def test_text(self, table_and_fig):
        table, _ = table_and_fig
        span = add_table_multispan_cell(table, (2, 0), 2, 1, text="hello")
        assert span.get_text().get_text() == "hello"

    def test_multirow_span(self, table_and_fig):
        table, _ = table_and_fig
        span = add_table_multispan_cell(table, (2, 0), 2, 2)
        assert isinstance(span, SpanCell)


def test_add_table_multispan_cell_returns_span_cell(simple_table):
    span = mpltablelayers.add_table_multispan_cell(
        simple_table, y0x0=(1, 0), width=2, height=1, facecolor="#aabbcc"
    )
    assert isinstance(span, mpltablelayers.SpanCell)


def test_span_cell_facecolor(simple_table):
    span = mpltablelayers.add_table_multispan_cell(
        simple_table, y0x0=(1, 0), width=2, height=1, facecolor="red"
    )
    assert span.get_facecolor()[:3] == pytest.approx((1.0, 0.0, 0.0), abs=1e-3)


def test_span_cell_tracks_anchor_position(simple_table):
    # Widening column 0 by 0.1 widens the span over columns 0 and 1 by 0.1.
    span = mpltablelayers.add_table_multispan_cell(
        simple_table, y0x0=(1, 0), width=2, height=1
    )
    width_before = span.get_width()
    for row in range(3):
        cell = simple_table.get_celld()[(row, 0)]
        cell.set_width(cell.get_width() + 0.1)
    simple_table.get_figure().canvas.draw()
    assert span.get_width() == pytest.approx(width_before + 0.1, abs=1e-12)
    anchor = simple_table.get_celld()[(1, 0)]
    assert span.get_x() == pytest.approx(anchor.get_x(), abs=1e-12)


def test_span_cell_width_covers_two_columns(simple_table):
    span = mpltablelayers.add_table_multispan_cell(
        simple_table, y0x0=(1, 0), width=2, height=1
    )
    cell0 = simple_table.get_celld()[(1, 0)]
    cell1 = simple_table.get_celld()[(1, 1)]
    expected_width = cell0.get_width() + cell1.get_width()
    assert span.get_width() == pytest.approx(expected_width, rel=1e-3)
