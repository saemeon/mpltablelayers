"""The table object: a spec, a back end and its artist, with bound selections."""

from __future__ import annotations

import weakref
from collections.abc import Callable, Hashable, Mapping, Sequence
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.artist import Artist
from matplotlib.axes import Axes
from matplotlib.transforms import Bbox, BboxTransformTo, Transform, TransformedBbox

from . import _styled, grid
from ._backend import Backend, BlumeBackend, MatplotlibBackend, PlottableBackend
from ._select import keys
from ._select.headers import BreakRule, HeaderLayout, HeaderSpan, HeaderStyle, boxed
from ._select.headers import breaks as _rules
from ._select.keys import Indexer
from ._select.rows import RowLayout, RowStyle
from ._select.spec import Region, TableSpec
from .styler import is_styler

__all__ = ["Table", "table"]

#: Break rules of a header that `table` expands, if `breaks` is not given.
DEFAULT_BREAKS: tuple[BreakRule, ...] = (_rules.frequency, _rules.empty_labels)


class Table:
    """A drawn table, with selections bound to it.

    Make it with `table`, or wrap a plottable table with `Table.wrap`. Selections
    (`loc`, `iloc`, `cells`, `rows`, `header`, `labels`, `titles`) return a
    `Selection` whose ``transform`` follows the drawn cells.

    Attributes
    ----------
    data : pandas.DataFrame
        Data drawn in the body.
    spec : TableSpec
        Structure of the drawn table.
    backend : Backend
        Back end that drew the table.
    artist : matplotlib.artist.Artist
        The table artist. For a wrapped plottable table, an empty artist in its
        axes; the plottable table is ``backend.table``.
    """

    # set by align_below and align_beside
    _alignment: Callable[[], None]

    def __init__(self, data: pd.DataFrame, spec: TableSpec, backend: Backend) -> None:
        self.data = data
        self.spec = spec
        self.backend = backend
        self.artist = backend.artist
        self._anchors: weakref.WeakValueDictionary[tuple, Bbox] = (
            weakref.WeakValueDictionary()
        )
        self._added: list[Artist] = []
        # span texts by each drawn cell they cover, for Selection.set
        self._span_texts: dict[tuple[int, int], list[Any]] = {}
        # drawn row -> least height set by Selection.set, in base row heights;
        # the back end's sizes hold it, if it has any
        sizes = getattr(backend, "sizes", None)
        self._row_heights: dict[int, float] = {} if sizes is None else sizes.rows
        # the one size record of the table, for an export; None on plottable
        self._sizes = sizes
        self._fontsize_warned = False
        backend.on_layout(self._update_anchors)

    @classmethod
    def wrap(cls, table: Any) -> Table:
        """Wrap a table that plottable drew, for selections and layers.

        Drawn row 0 is the column-label row and drawn column 0 the index column;
        ``loc`` and ``iloc`` select by the keys of ``table.df``. Column groups are
        not part of the grid. Header and row styles do not apply.

        Parameters
        ----------
        table : plottable.Table
            Table to wrap, already drawn.

        Returns
        -------
        Table
            The wrapped table.
        """
        if not hasattr(table, "col_label_row") or not hasattr(table, "df"):
            msg = f"cannot wrap {type(table).__name__}: give a plottable.Table"
            raise TypeError(msg)
        data = table.df
        titles = [str(cell.content) for cell in table.col_label_row.cells[1:]]
        spans = [HeaderSpan(0, label, c, c) for c, label in enumerate(titles)]
        header = HeaderLayout(data.columns, [titles], spans)
        spec = TableSpec.from_frame(data, header=header, label_cols=1)
        wrapped = cls(data, spec, PlottableBackend(table))
        return wrapped

    @property
    def loc(self) -> Indexer:
        """Select body cells by data labels, as ``DataFrame.loc``.

        Keys as ``DataFrame.loc`` takes, for the rows or as ``(rows, columns)``:
        labels, tuples or partial keys of a MultiIndex, slices, lists, boolean
        masks and functions of `data`; in the row position also ``pd.col``
        expressions (pandas 3), e.g. ``t.loc[pd.col("Q4") > 10, "Q4"]``. In the
        row position, ``pd.col`` names a data column or a row-index level; in the
        column position, a column level, e.g. ``t.loc[:, pd.col("half") == "H1"]``.
        A row label also reaches the empty rows with that key, which are not in
        `data`, e.g. ``t.loc["_chart"]``.
        """
        return self._indexer(keys.loc)

    @property
    def iloc(self) -> Indexer:
        """Select body cells by data positions, as ``DataFrame.iloc``.

        Keys as ``DataFrame.iloc`` takes: ints, slices, lists, boolean masks and
        functions of `data` that return one.
        """
        return self._indexer(keys.iloc)

    @property
    def cells(self) -> Indexer:
        """Select cells by drawn positions, header and inserted rows included."""
        return self._indexer(keys.cells)

    @property
    def rows(self) -> Indexer:
        """Select whole drawn rows by data labels, row-label columns included.

        Keys as ``.loc`` takes for the rows: labels, tuples or partial keys of a
        MultiIndex, slices, lists, boolean masks, functions of `data` and
        ``pd.col`` expressions (pandas 3). A label also reaches the empty rows with
        that key, e.g. ``t.rows["_chart"]``; a label of several rows selects all.
        """
        return self._indexer(keys.rows)

    @property
    def titles(self) -> grid.Selection:
        """Select every cell of the title rows, the title texts included.

        Title rows are the rows a row style inserts above each group of rows
        (`RowStyle`). Set their look with `Selection.set`, e.g.
        ``t.titles.set(height=1.4, ha="left", va="top")``. Empty if the table has
        no title rows. Square brackets select title rows by their labels, as
        ``Series.loc`` on the title texts: ``t.titles["Fruit"]``, a list, a mask,
        or a function of the labels, e.g. ``t.titles[lambda s: s.str.startswith("F")]``.
        """
        selection = grid._Titles._of(keys.titles(self.spec), self)
        return selection

    @property
    def artists(self) -> list[Artist]:
        """Artists that styles and layers added, in drawing order.

        Rules, span and title texts of the header and row styles, and the artists
        of every layer and cell axes on the table. Sorted by ``zorder``, in the
        order added within one ``zorder``: matplotlib's drawing order within the
        table's axes. Removed artists are left out. A new list on each access.
        """
        live = [a for a in self._added if a.get_figure(root=False) is not None]
        self._added = live
        ordered = sorted(live, key=lambda a: a.get_zorder())
        return ordered

    def _add_artists(self, artists: Sequence[Artist]) -> None:
        known = {id(a) for a in self._added}
        self._added += [a for a in artists if id(a) not in known]

    def _remove_artists(self, artists: Sequence[Artist]) -> None:
        gone = {id(a) for a in artists}
        self._added = [a for a in self._added if id(a) not in gone]

    @property
    def header(self) -> Indexer:
        """Select header cells by level and data column labels.

        Keys as ``(levels, columns)``. Levels are ints or, if the header has one
        row per column level, level names, e.g. ``t.header["year", :]``. The
        columns as the column position of ``.loc`` takes them, a function of
        `data` included; a ``pd.col`` expression names a column level, e.g.
        ``t.header[:, pd.col("year") == "2026"]``.
        """
        return self._indexer(keys.header)

    @property
    def labels(self) -> Indexer:
        """Select the row-label cells of rows given by data labels.

        Keys as ``.loc`` takes for the rows, or ``(rows, level)`` for the label
        cells of one row level, by int or name, e.g. ``t.labels[:, "shop"]``. A
        row label also reaches the empty rows with that key, e.g.
        ``t.labels["_chart"]``.
        """
        return self._indexer(keys.labels)

    def _indexer(self, select: Callable[..., Any]) -> Indexer:
        # selections bound to this table; functions and pd.col keys see its data
        indexer = Indexer(self.spec, select, data=self.data, wrap=self._bind)
        return indexer

    def _bind(self, cells: Any) -> grid.Selection:
        return grid.Selection._of(cells, self)

    def _anchor(self, positions: Sequence[tuple[int, int]]) -> Bbox:
        # one live bbox per set of cells, shared while any transform holds it
        key = tuple(sorted(positions))
        bbox = self._anchors.get(key)
        if bbox is None:
            bbox = Bbox.unit()
            self._anchors[key] = bbox
            self._place(key, bbox)
        return bbox

    def _transform(self, positions: Sequence[tuple[int, int]]) -> Transform:
        bbox = self._anchor(positions)
        display = TransformedBbox(bbox, self.backend.get_transform())
        return BboxTransformTo(display)

    def _layout(self, renderer) -> None:
        self.backend.layout(renderer)

    def _update_anchors(self) -> None:
        for key, bbox in list(self._anchors.items()):
            self._place(key, bbox)

    def _place(self, key: tuple, bbox: Bbox) -> None:
        union = Bbox.union([self.backend.bounds(row, col) for row, col in key])
        if (union.get_points() != bbox.get_points()).any():
            bbox.set_points(union.get_points())

    def add_note(self, *args: Any, **kwargs: Any) -> Any:
        """Write a note below or above the table; see `mpltablelayers.add_note`."""
        from . import layers

        return layers.add_note(self, *args, **kwargs)

    def plot_column(self, *args: Any, **kwargs: Any) -> Any:
        """Draw a chart in each cell of a column; see `mpltablelayers.plot_column`."""
        from . import cellaxes

        return cellaxes.plot_column(self, *args, **kwargs)

    def plot(self, *args: Any, **kwargs: Any) -> Any:
        """Draw a chart in each cell of a column; short for `Table.plot_column`."""
        return self.plot_column(*args, **kwargs)

    def align_below(self, *args: Any, **kwargs: Any) -> None:
        """Place the table below an axes; see `mpltablelayers.align_below`."""
        from . import align

        align.align_below(self, *args, **kwargs)

    def align_beside(self, *args: Any, **kwargs: Any) -> None:
        """Place the table beside an axes; see `mpltablelayers.align_beside`."""
        from . import align

        align.align_beside(self, *args, **kwargs)


def table(
    data: pd.DataFrame | Any,
    ax: Axes | None = None,
    *,
    header: HeaderStyle | None = None,
    header_layout: HeaderLayout | None = None,
    breaks: BreakRule | Sequence[BreakRule] | None = None,
    rows: RowStyle | None = None,
    empty_cols: Sequence[int] = (),
    formats: Mapping[Hashable, str | Callable[[Any], str]] | None = None,
    label_width: float | None = None,
    backend: str = "matplotlib",
    **kwargs,
) -> Table:
    """Draw a DataFrame or a pandas Styler as a table.

    The column labels give the header rows (one per level) and the row labels give
    the label column. Without styles, both are plain cell texts. A Styler gives the
    cell styles and texts that `read_styler` reads: fills, font weight and style, text
    colour, alignment, formatted texts and hidden rows and columns.

    Parameters
    ----------
    data : pandas.DataFrame or pandas.io.formats.style.Styler
        Data to draw, or a Styler of it, e.g. ``df.style.format("{:.1f}")``.
        pandas needs jinja2 for ``df.style``: install ``mpltablelayers[styler]``.
    ax : matplotlib.axes.Axes, optional
        Axes to draw in. If None, the current axes.
    header : HeaderStyle, optional
        How the header is drawn, e.g. `booktabs`. With a style, cells have no
        edges unless ``edges`` is given. If None, plain header cells; a header of
        several levels is drawn as `boxed`, with the cell edges of the back end,
        so that an upper label spans its columns.
    header_layout : HeaderLayout, optional
        Header levels and spans. If None, from the columns; with a header style,
        expanded by `expand_auto` and broken by `breaks`.
    breaks : callable or sequence of callables, optional
        Break rules of the header spans, as in `HeaderLayout.from_columns`; an empty
        sequence for none. If None, `breaks_frequency` and `breaks_empty_labels`
        with a header style, so that "2025" above quarters stops at a column of the
        year itself; no rules without a header style. Not with `header_layout`.
    rows : RowStyle, optional
        How the row labels are drawn, e.g. `indented_rows`. If None, plain label
        cells.
    empty_cols : sequence of int
        Data column positions with an empty column to their left; ``len(columns)``
        adds one after the last column. A position given twice adds two columns.
        Empty columns do not shift ``loc`` and ``iloc``; they shift ``cells``.
    formats : mapping, optional
        Display text of the body cells by data column label: a format string, as
        ``"{:.1f}"``, or a callable that returns the text of a value. An empty
        string draws no text, e.g. under the charts of `Table.plot`. Missing values
        stay empty. For the columns it names, `formats` wins over the formats of a
        Styler.
    label_width : float, optional
        Width of each row-label column, in em of the table's font size, as
        ``t.cells[:, 0].set(width=...)`` sets it. If None, the label columns fit
        their texts at each draw.
    backend : {"matplotlib", "blume"}
        Table class that draws: matplotlib's or blume's (a fork of it with its own
        auto font size and text padding; needs the blume package).
    **kwargs
        Forwarded to the back end: ``loc``, ``bbox``, ``edges``, ``cellLoc``,
        ``fontsize`` (which turns the auto font size off) and any keyword of
        `matplotlib.table.Table`.

    Returns
    -------
    Table
        The drawn table.

    Warns
    -----
    UserWarning
        If a Styler sets CSS that the table does not draw, once per property.

    Raises
    ------
    ValueError
        If both `breaks` and `header_layout` are given.

    Notes
    -----
    Sizes are laid out at each draw, in em of the table's font size (``fontsize``,
    else 10 pt). A row is 1.2 em high, or the multiple of that set with
    ``set(height=...)``; a row with a text of several lines grows to fit it. The
    row-label columns fit their texts, a column with ``set(width=...)`` keeps its
    width, and the other columns share the rest of the axes width. Without
    ``bbox``, the table keeps these sizes when the figure or the axes changes
    size, placed by ``loc``; with ``bbox``, the rows stretch to fill the box.
    """
    # _styles imports this module, so it is imported here
    from . import _styles

    if breaks is not None and header_layout is not None:
        msg = "give breaks or header_layout, not both: the layout holds its breaks"
        raise ValueError(msg)
    if breaks is None and header is not None:
        breaks = DEFAULT_BREAKS
    styled = _styled.read(data) if is_styler(data) else None
    if styled is not None:
        data = styled.data
    if ax is None:
        ax = plt.gca()
    if header is not None:
        kwargs.setdefault("edges", "open")
    elif _n_levels(data, header_layout) > 1:
        # boxed spans keep the look of plain cells and draw each upper label once
        header = boxed
    parts = _styles.prepare(
        data, header, header_layout, rows, empty_cols=empty_cols, breaks=breaks
    )
    formatted = _format(parts.spec, parts.body, parts.texts, formats or {})
    backends = {"matplotlib": MatplotlibBackend, "blume": BlumeBackend}
    if backend not in backends:
        raise ValueError(f"backend {backend!r}: use 'matplotlib' or 'blume'")
    drawer = backends[backend]()
    drawer.build(parts.spec, parts.texts, ax, **kwargs)
    drawn = Table(parts.body, parts.spec, drawer)
    drawn._add_artists(_styles.draw(drawn, parts))
    if label_width is not None and parts.spec.n_label_cols:
        drawn.cells[:, 0 : parts.spec.n_label_cols].set(width=label_width)
    if styled is not None:
        _styled.apply(drawn, styled, skip_cols=formatted)
    return drawn


def _n_levels(data: pd.DataFrame, header_layout: HeaderLayout | None) -> int:
    if header_layout is not None:
        return len(header_layout.texts)
    return data.columns.nlevels


def _format(
    spec: TableSpec,
    body: pd.DataFrame,
    texts: list[list[str]],
    formats: Mapping[Hashable, str | Callable[[Any], str]],
) -> set[int]:
    """Set the texts of the formatted body cells; return their data columns."""
    cols: set[int] = set()
    for label, fmt in formats.items():
        fn = fmt.format if isinstance(fmt, str) else fmt
        for c in keys._label_positions(spec.columns, label, "column"):
            for r in range(len(body)):
                value = body.iat[r, c]
                text = "" if _is_missing(value) else str(fn(value))
                texts[spec.drawn_row(r)][spec.drawn_col(c)] = text
            cols.add(c)
    return cols


def _texts(
    spec: TableSpec, body: pd.DataFrame, header: HeaderLayout, rows: RowLayout
) -> list[list[str]]:
    titles = iter(text for _, text in sorted(rows.title_rows, key=lambda t: t[0]))
    texts = []
    for row_track in spec.drawn_rows:
        line = []
        title = next(titles) if row_track.region is Region.TITLE else ""
        for col_track in spec.drawn_cols:
            line.append(_text(row_track, col_track, body, header, rows, title))
        texts.append(line)
    return texts


def _text(row_track, col_track, body, header, rows, title: str) -> str:
    row, col = row_track.region, col_track.region
    if col is Region.EMPTY:
        return ""
    if row is Region.HEADER:
        return header.texts[row_track.pos][col_track.pos] if col is Region.BODY else ""
    if row is Region.TITLE:
        return title if col is Region.LABEL and col_track.pos == 0 else ""
    if row is Region.BODY:
        if col is Region.LABEL:
            return rows.labels[row_track.pos] if col_track.pos == 0 else ""
        value = body.iat[row_track.pos, col_track.pos]
        return "" if _is_missing(value) else str(value)
    return ""


def _is_missing(value: Any) -> bool:
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False
