"""Align a table to the x or the y axis of an axes.

The table is placed again each time matplotlib lays it out, so it follows figure
resizing and changes of the axis limits.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.axes import Axes

from . import _backend
from ._spec import Region

if TYPE_CHECKING:
    from matplotlib.table import Cell
    from matplotlib.table import Table as MplTable

    from ._table import Table

__all__ = ["align_below", "align_beside"]

# (x0, y0, x1, y1) in display coordinates, per drawn row or column
_Span = tuple[float, float]


def align_below(
    t: Table,
    ax: Axes,
    col_edges: Sequence[Any] | None = None,
    *,
    pad: float = 4,
) -> None:
    """Place a table below the x axis of an axes, with its columns on data values.

    Each data column spans two neighbouring column edges in data units of the x
    axis, so a column sits under its bar, month or category. Row heights and the
    widths of the label columns stay as they are when this function is called, in
    inches. The table is placed again at each layout: it follows figure resizing
    and changes of the x limits.

    Parameters
    ----------
    t : Table
        Table to place, made by `table`. It may be drawn in `ax` or in another axes
        of the same figure.
    ax : matplotlib.axes.Axes
        Axes whose x axis the columns follow.
    col_edges : sequence, optional
        Column edges in data units of the x axis, one more than the number of data
        columns: numbers, dates or category names. If None, the edges are -0.5,
        0.5, ..., n - 0.5, so data column ``i`` is centred on ``x = i``, as the bars
        of ``ax.bar`` on categories.
    pad : float
        Space between the x axis and the top of the table, in points. The x axis
        ends at the bottom spine or, if lower, at its tick labels and axis label.

    Notes
    -----
    Label columns sit to the left of the first edge. A column sized by
    ``t.artist.auto_set_column_width`` keeps the width of its texts. Empty columns
    (``empty_cols`` of `table`) get no width. Columns are not clipped: a column
    outside the x limits is drawn outside the axes, and ``tight_layout`` makes room
    for it. The table sits below the tick labels and the label of the x axis, as
    they are at each draw; to put it right under the spine, hide them, e.g.
    ``ax.tick_params(labelbottom=False)``.
    """
    spec = t.spec
    n_cols = len(spec.columns)
    rows_in, cols_in = _sizes_in_inches(t)

    def place() -> tuple[list[_Span], list[_Span]]:
        if col_edges is None:
            edges = np.arange(n_cols + 1) - 0.5
        else:
            edges = _to_float(ax.xaxis, col_edges)
            if len(edges) != n_cols + 1:
                msg = (
                    f"col_edges holds {len(edges)} edges; the table has {n_cols} "
                    f"data columns, so give {n_cols + 1}"
                )
                raise ValueError(msg)
        dpi = _backend.get_figure(ax).dpi
        xs = ax.get_xaxis_transform().transform(np.column_stack([edges, edges * 0]))
        x_px = xs[:, 0]
        top = _outer_edge(ax, "bottom") - pad * dpi / 72
        rows = _stack_down(top, [h * dpi for h in rows_in])
        cols = _cols_on_edges(spec, x_px, [w * dpi for w in cols_in])
        return rows, cols

    _attach(t, place, cols_in)


def align_beside(
    t: Table,
    ax: Axes,
    row_centers: Sequence[Any] | None = None,
    *,
    side: str = "left",
    pad: float = 4,
) -> None:
    """Place a table beside the y axis of an axes, each body row next to its bar.

    Each data row is centred on its row centre in data units of the y axis, e.g.
    the bar positions of ``ax.barh``. Row heights and column widths stay as they
    are when this function is called, in inches. The table is placed again at each
    layout: it follows figure resizing and changes of the y limits.

    Parameters
    ----------
    t : Table
        Table to place, made by `table`. It may be drawn in `ax` or in another axes
        of the same figure.
    ax : matplotlib.axes.Axes
        Axes whose y axis the rows follow.
    row_centers : sequence, optional
        Centre of each data row in data units of the y axis: numbers, dates or
        category names. If None, 0, 1, ..., n - 1, as the bars of ``ax.barh`` on
        categories.
    side : {"left", "right"}
        Side of the axes the table sits on.
    pad : float
        Space between the y axis and the table, in points. The y axis ends at the
        spine on `side` or, if further out, at its tick labels and axis label on
        that side.

    Notes
    -----
    Columns sit side by side from the axes edge outward. A column sized by
    ``t.artist.auto_set_column_width`` keeps the width of its texts. Header rows sit
    above the topmost data row. Title and empty rows sit above the
    data row they stand before; rows after the last data row sit below it. Rows do
    not avoid each other: with row centres closer than the row height, rows
    overlap. The table sits beyond the tick labels and the label of the y axis, as
    they are at each draw; to put it right next to the spine, hide them, e.g.
    ``ax.tick_params(labelleft=False)``.
    """
    if side not in ("left", "right"):
        msg = f"side must be 'left' or 'right', not {side!r}"
        raise ValueError(msg)
    spec = t.spec
    n_rows = len(spec.index)
    if n_rows == 0:
        raise ValueError("the table has no data row to align")
    rows_in, cols_in = _sizes_in_inches(t)

    def place() -> tuple[list[_Span], list[_Span]]:
        if row_centers is None:
            centers = np.arange(n_rows, dtype=float)
        else:
            centers = _to_float(ax.yaxis, row_centers)
            if len(centers) != n_rows:
                msg = (
                    f"row_centers holds {len(centers)} centres; the table has "
                    f"{n_rows} data rows"
                )
                raise ValueError(msg)
        dpi = _backend.get_figure(ax).dpi
        ys = ax.get_yaxis_transform().transform(np.column_stack([centers * 0, centers]))
        y_px = ys[:, 1]
        widths = [w * dpi for w in cols_in]
        if side == "left":
            right = _outer_edge(ax, "left") - pad * dpi / 72
            cols = _stack_right(right - sum(widths), widths)
        else:
            cols = _stack_right(_outer_edge(ax, "right") + pad * dpi / 72, widths)
        rows = _rows_on_centers(spec, y_px, [h * dpi for h in rows_in])
        return rows, cols

    _attach(t, place, cols_in)


def _attach(
    t: Table,
    place: Callable[[], tuple[list[_Span], list[_Span]]],
    cols_in: list[float],
) -> None:
    def hook() -> None:
        # a later align_* call on the same table replaces this one
        if getattr(t, "_alignment", None) is not hook:
            return
        _refresh_auto_widths(t, cols_in)
        rows, cols = place()
        _set_cells(t, rows, cols)
        # this hook runs after the table's own anchor update, so redo it
        t._update_anchors()

    t._alignment = hook
    t.backend.on_layout(hook)
    t.artist.stale = True


def _outer_edge(ax: Axes, side: str) -> float:
    # the axes edge on `side`, moved out past the axis' tick labels and label
    if side == "bottom":
        edge, tight = ax.bbox.y0, ax.xaxis.get_tightbbox()
        return edge if tight is None else min(edge, tight.y0)
    edge, tight = ax.bbox.x0, ax.yaxis.get_tightbbox()
    if side == "left":
        return edge if tight is None else min(edge, tight.x0)
    edge = ax.bbox.x1
    return edge if tight is None else max(edge, tight.x1)


def _celld(t: Table) -> dict[tuple[int, int], Cell]:
    # a table made by `table` is matplotlib's or blume's, which has the same cells
    table = cast("MplTable", t.artist)
    return table.get_celld()


def _to_float(axis: Any, values: Sequence[Any]) -> np.ndarray:
    converted = axis.convert_units(list(values))
    return np.asarray(converted, dtype=float)


def _refresh_auto_widths(t: Table, cols_in: list[float]) -> None:
    # matplotlib has just sized the columns of auto_set_column_width to their texts
    auto = getattr(t.artist, "_autoColumns", ())
    if not auto:
        return
    transform = t.backend.get_transform()
    dpi = _backend.get_figure(t.artist).dpi
    origin = transform.transform((0.0, 0.0))
    for (row, col), cell in _celld(t).items():
        if col in auto and 0 <= col < len(cols_in) and row == 0:
            width = transform.transform((cell.get_width(), 0.0)) - origin
            cols_in[col] = width[0] / dpi


def _sizes_in_inches(t: Table) -> tuple[list[float], list[float]]:
    # each drawn row's height and each drawn column's width, read from the cells
    n_rows, n_cols = t.spec.shape
    heights = [0.0] * n_rows
    widths = [0.0] * n_cols
    for (row, col), cell in _celld(t).items():
        if 0 <= row < n_rows and 0 <= col < n_cols:
            heights[row] = max(heights[row], cell.get_height())
            widths[col] = max(widths[col], cell.get_width())
    transform = t.backend.get_transform()
    dpi = _backend.get_figure(t.artist).dpi
    origin = transform.transform((0.0, 0.0))
    rows_in = [(transform.transform((0.0, h)) - origin)[1] / dpi for h in heights]
    cols_in = [(transform.transform((w, 0.0)) - origin)[0] / dpi for w in widths]
    return rows_in, cols_in


def _stack_down(top: float, heights: Sequence[float]) -> list[_Span]:
    # drawn rows from the top; each span is (bottom, top) in pixels
    spans = []
    for h in heights:
        spans.append((top - h, top))
        top -= h
    return spans


def _stack_right(left: float, widths: Sequence[float]) -> list[_Span]:
    spans = []
    for w in widths:
        spans.append((left, left + w))
        left += w
    return spans


def _cols_on_edges(spec, x_px: np.ndarray, widths: Sequence[float]) -> list[_Span]:
    tracks = spec.drawn_cols
    spans: list[_Span] = [(0.0, 0.0)] * len(tracks)
    left = x_px[0]
    labels = [i for i, t in enumerate(tracks) if t.region is Region.LABEL]
    for i in reversed(labels):
        spans[i] = (left - widths[i], left)
        left -= widths[i]
    n = len(x_px) - 1
    for i, track in enumerate(tracks):
        if track.region is Region.BODY:
            spans[i] = (x_px[track.pos], x_px[track.pos + 1])
        elif track.region is Region.EMPTY:
            x = x_px[min(track.pos, n)]
            spans[i] = (x, x)
    return spans


def _rows_on_centers(spec, y_px: np.ndarray, heights: Sequence[float]) -> list[_Span]:
    tracks = spec.drawn_rows
    spans: list[_Span | None] = [None] * len(tracks)
    for i, track in enumerate(tracks):
        if track.region is Region.BODY:
            y, h = y_px[track.pos], heights[i]
            spans[i] = (y - h / 2, y + h / 2)
    body = [i for i, t in enumerate(tracks) if t.region is Region.BODY]
    # title and empty rows: stacked upward on the next body row, or downward
    # below the last one when no body row follows
    after: int | None = None
    for i in reversed(range(len(tracks))):
        if tracks[i].region is Region.BODY:
            after = i
        elif tracks[i].region is not Region.HEADER and after is not None:
            below = spans[i + 1]
            assert below is not None  # placed: a body row or a row placed on one
            spans[i] = (below[1], below[1] + heights[i])
    last = body[-1]
    for i in range(last + 1, len(tracks)):
        above = spans[i - 1]
        assert above is not None  # placed: the last body row or a row below it
        spans[i] = (above[0] - heights[i], above[0])
    # header rows: stacked upward on the highest row placed so far
    top = max(span[1] for span in spans if span is not None)
    for i in reversed(range(len(tracks))):
        if tracks[i].region is Region.HEADER:
            spans[i] = (top, top + heights[i])
            top += heights[i]
    # every drawn row is placed now: body rows, the rows next to them, header rows
    return cast("list[_Span]", spans)


def _set_cells(t: Table, rows: Sequence[_Span], cols: Sequence[_Span]) -> None:
    to_table = t.backend.get_transform().inverted()
    n_rows, n_cols = len(rows), len(cols)
    for (row, col), cell in _celld(t).items():
        if not (0 <= row < n_rows and 0 <= col < n_cols):
            continue
        (x0, x1), (y0, y1) = cols[col], rows[row]
        (tx0, ty0), (tx1, ty1) = to_table.transform([(x0, y0), (x1, y1)])
        cell.set_x(tx0)
        cell.set_y(ty0)
        cell.set_width(tx1 - tx0)
        cell.set_height(ty1 - ty0)
