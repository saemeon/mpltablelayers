"""Multi-level table headers: levels, spans and breaks from columns, and header styles.

The pure part: pandas and stdlib only. The styles are values; the back end draws them.
"""

from __future__ import annotations

import datetime
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

import pandas as pd

from mpltablelayers import periods

__all__ = [
    "BreakRule",
    "Expander",
    "HeaderLayout",
    "HeaderSpan",
    "HeaderStyle",
    "booktabs",
    "boxed",
    "breaks",
    "expand",
    "grouped",
    "plain",
]

#: A function that turns columns into the columns as drawn, e.g. flat into levels.
Expander = Callable[[pd.Index], pd.Index]
#: A function that returns the columns, from 0, where upper-level spans break.
BreakRule = Callable[[pd.Index], Iterable[int]]
#: A text format: a strftime format or a function of the value.
Format = str | Callable[[Any], str]


@dataclass
class HeaderSpan:
    """A run of adjacent header cells on one level that is drawn as one cell.

    Parameters
    ----------
    level : int
        Header level, from 0 at the top.
    label : str
        Text of the span.
    start_col : int
        First column, inclusive.
    end_col : int
        Last column, inclusive.
    """

    level: int
    label: str
    start_col: int
    end_col: int

    @property
    def width(self) -> int:
        """Number of columns the span covers."""
        return self.end_col - self.start_col + 1


@dataclass(frozen=True)
class HeaderLayout:
    """Header levels and spans of a table, as drawn.

    Build it with `HeaderLayout.from_columns`.

    Parameters
    ----------
    columns : pandas.Index
        Columns as drawn: the result of the expander. Its order is the order of the
        data columns.
    texts : list of list of str
        Text of each header cell, levels × columns, top level first. An empty label
        is "". A label that a span repeats is kept in each cell.
    spans : list of HeaderSpan
        Spans, ordered by level, then by column. On each level the spans cover every
        column exactly once; a cell that does not span is a span of width 1.
    """

    columns: pd.Index
    texts: list[list[str]]
    spans: list[HeaderSpan] = field(default_factory=list)

    @property
    def nlevels(self) -> int:
        """Number of header levels."""
        return len(self.texts)

    @classmethod
    def from_columns(
        cls,
        columns: pd.Index | Sequence[Any],
        *,
        expand: Expander | None = None,
        breaks: BreakRule | Sequence[BreakRule] | None = None,
        spanning: bool = True,
        break_keys: Iterable[Any] | None = None,
    ) -> HeaderLayout:
        """Return the header layout of columns.

        On each level but the lowest, adjacent equal labels form one span. A span
        breaks where a label on a level above changes, where a break rule or a break
        key says so, and at an empty label: an empty label never spans. The lowest
        level never spans.

        Parameters
        ----------
        columns : pandas.Index or sequence
            Column keys of the table; a MultiIndex gives one header level per level.
        expand : callable, optional
            Function that turns the columns into the columns as drawn, e.g.
            `expand.periods()`. If None, the columns are drawn as they are.
        breaks : callable or sequence of callables, optional
            Break rules, e.g. `breaks.frequency`. Each is called with the columns as
            drawn and returns the columns, from 0, where all upper-level spans break
            to the left of the column.
        spanning : bool
            If False, no cell spans.
        break_keys : iterable, optional
            Column keys where all upper-level spans break to the left of the column.
            A key is a key of `columns` or of the columns as drawn.

        Raises
        ------
        ValueError
            If the expander changes the number of columns.
        KeyError
            If a break key is not a column.
        """
        keys = columns if isinstance(columns, pd.Index) else pd.Index(list(columns))
        shown = keys if expand is None else expand(keys)
        if not isinstance(shown, pd.Index):
            shown = pd.Index(list(shown))
        if len(shown) != len(keys):
            msg = f"the expander returned {len(shown)} columns for {len(keys)}"
            raise ValueError(msg)

        nlevels = shown.nlevels
        values = [
            [_normal(v) for v in shown.get_level_values(level)]
            for level in range(nlevels)
        ]
        texts = [[str(v) for v in row] for row in values]

        cuts = _rule_breaks(shown, breaks) | _key_breaks(keys, shown, break_keys)
        spans = []
        for level in range(nlevels):
            spannable = spanning and level < nlevels - 1
            start = 0
            for j in range(1, len(shown) + 1):
                ends = (
                    j == len(shown) or not spannable or _breaks(values, level, j, cuts)
                )
                if ends:
                    label = texts[level][start]
                    spans.append(HeaderSpan(level, label, start, j - 1))
                    start = j
        result = cls(columns=shown, texts=texts, spans=spans)
        return result

    def blanked(self) -> list[list[str]]:
        """Return the texts with each span's label in its first cell only.

        This is the header of span kind "blank": repeated labels are left empty.
        """
        result = [list(row) for row in self.texts]
        for span in self.spans:
            for col in range(span.start_col + 1, span.end_col + 1):
                result[span.level][col] = ""
        return result


def _normal(value: Any) -> Any:
    """Return "" for an empty label, else the label."""
    return "" if periods.is_filler(value) else value


def _breaks(values: list[list[Any]], level: int, j: int, cuts: set[int]) -> bool:
    """Return whether the span on `level` breaks between columns j - 1 and j."""
    if j in cuts:
        return True
    if values[level][j] == "" or values[level][j - 1] == "":
        return True
    result = any(values[k][j] != values[k][j - 1] for k in range(level + 1))
    return result


def _rule_breaks(
    shown: pd.Index, rules: BreakRule | Sequence[BreakRule] | None
) -> set[int]:
    """Return the columns where the break rules break the spans."""
    if rules is None:
        return set()
    listed = list(rules) if isinstance(rules, Sequence) else [rules]
    result = {int(c) for rule in listed for c in rule(shown)}
    return result


def _key_breaks(
    keys: pd.Index, shown: pd.Index, break_keys: Iterable[Any] | None
) -> set[int]:
    """Return the columns of the break keys."""
    result: set[int] = set()
    for key in [] if break_keys is None else list(break_keys):
        found = [
            j for j in range(len(keys)) if _same(keys[j], key) or _same(shown[j], key)
        ]
        if not found:
            msg = f"break key {key!r} is not a column"
            raise KeyError(msg)
        result.update(found)
    return result


def _same(a: Any, b: Any) -> bool:
    """Return whether two column keys are equal, without errors between types."""
    if isinstance(a, tuple) != isinstance(b, tuple):
        return False
    try:
        return bool(a == b)
    except (TypeError, ValueError):
        return False


# --------------------------------------------------------------------------------------
# expanders


def _format(value: Any, fmt: Format) -> str:
    """Return the text of a period or a timestamp in a format."""
    result = value.strftime(fmt) if isinstance(fmt, str) else fmt(value)
    return result


def _iso_week(period: pd.Period) -> str:
    return f"W{period.start_time.isocalendar()[1]:02d}"


def _iso_year(period: pd.Period) -> str:
    return str(period.start_time.isocalendar()[0])


#: Default texts of a period per frequency: (upper level, lower level).
PERIOD_FORMATS: dict[str, tuple[Format, Format]] = {
    "Y": ("%Y", ""),
    "Q": ("%Y", "Q%q"),
    "M": ("%Y", "%b"),
    "W": (_iso_year, _iso_week),
    "D": ("%Y", "%d %b"),
}

#: Default texts of a timestamp per calendar level.
DATETIME_FORMATS: dict[str, Format] = {
    "year": "%Y",
    "quarter": lambda t: f"Q{t.quarter}",
    "month": "%b",
    "day": "%d",
}


def _with_text_above(label: Any, nlevels: int) -> tuple[str, ...]:
    """Return a label that is not expanded: its text on the top level."""
    text = "" if periods.is_filler(label) else str(label)
    return (text,) + ("",) * (nlevels - 1)


def _to_index(rows: list[tuple[str, ...]]) -> pd.Index:
    """Return an Index of one level or a MultiIndex of several."""
    if rows and len(rows[0]) == 1:
        return pd.Index([r[0] for r in rows])
    return pd.MultiIndex.from_tuples(rows)


def _is_datetime(value: Any) -> bool:
    return isinstance(value, pd.Timestamp | datetime.date) and value is not pd.NaT


class expand:  # noqa: N801
    """Built-in expanders: turn flat columns of one type into header levels.

    Each expander leaves a MultiIndex as it is and leaves columns without its type
    as they are.
    """

    @staticmethod
    def periods(fmt: dict[str, tuple[Format, Format]] | None = None) -> Expander:
        """Return an expander of `pandas.Period` columns: the year above.

        Quarters, months, weeks and days get the year above (("2025", "Q1"),
        ("2025", "Jan")); a year stays one level (("2025", "")); another label keeps
        its text on the upper level (("Weights", "")). Columns without a period
        shorter than a year stay as they are.

        Parameters
        ----------
        fmt : dict, optional
            Texts per frequency letter ("Y", "Q", "M", "W", "D"): a pair (upper
            level, lower level) of strftime formats or functions of the period. It
            updates the defaults in `PERIOD_FORMATS`.
        """
        formats = {**PERIOD_FORMATS, **(fmt or {})}

        def levels(columns: pd.Index) -> pd.Index:
            if isinstance(columns, pd.MultiIndex):
                return columns

            def row(c: Any) -> tuple[str, str] | None:
                if not isinstance(c, pd.Period):
                    return None
                upper, lower = formats.get(periods.frequency(c), (str, ""))
                return (_format(c, upper), _format(c, lower) if lower else "")

            rows = [row(c) for c in columns]
            if not any(r is not None and r[1] for r in rows):
                return columns
            result = pd.MultiIndex.from_tuples(
                [
                    r if r is not None else _with_text_above(c, 2)
                    for r, c in zip(rows, columns)
                ]
            )
            return result

        return levels

    @staticmethod
    def datetimes(
        levels: Sequence[str] = ("year", "month"),
        fmt: dict[str, Format] | None = None,
    ) -> Expander:
        """Return an expander of timestamp columns: one level per calendar level.

        Another label keeps its text on the top level. Columns without a timestamp
        stay as they are.

        Parameters
        ----------
        levels : sequence of {"year", "quarter", "month", "day"}
            Calendar levels, top level first.
        fmt : dict, optional
            Texts per calendar level: a strftime format or a function of the
            timestamp. It updates the defaults in `DATETIME_FORMATS`.
        """
        formats = {**DATETIME_FORMATS, **(fmt or {})}
        unknown = [level for level in levels if level not in formats]
        if unknown:
            msg = f"unknown calendar levels {unknown}; known: {list(formats)}"
            raise ValueError(msg)

        def expander(columns: pd.Index) -> pd.Index:
            if isinstance(columns, pd.MultiIndex) or not any(
                _is_datetime(c) for c in columns
            ):
                return columns
            rows = [
                tuple(_format(pd.Timestamp(c), formats[level]) for level in levels)
                if _is_datetime(c)
                else _with_text_above(c, len(levels))
                for c in columns
            ]
            return _to_index(rows)

        return expander

    @staticmethod
    def intervals(
        fmt: str = "{left}–{right}",
        group: Callable[[pd.Interval], str] | None = None,
    ) -> Expander:
        """Return an expander of `pandas.Interval` columns (bins).

        Each interval becomes one label; with `group`, a level above it. Another
        label keeps its text on the top level. Columns without an interval stay as
        they are.

        Parameters
        ----------
        fmt : str
            Format of the label, with the fields `left`, `right` and `closed`,
            e.g. "{left:g}–{right:g}".
        group : callable, optional
            Function of the interval that returns the label of the level above,
            e.g. its decade.
        """

        def expander(columns: pd.Index) -> pd.Index:
            if isinstance(columns, pd.MultiIndex) or not any(
                isinstance(c, pd.Interval) for c in columns
            ):
                return columns
            nlevels = 1 if group is None else 2

            def row(c: Any) -> tuple[str, ...]:
                if not isinstance(c, pd.Interval):
                    return _with_text_above(c, nlevels)
                label = fmt.format(left=c.left, right=c.right, closed=c.closed)
                return (label,) if group is None else (group(c), label)

            return _to_index([row(c) for c in columns])

        return expander

    @staticmethod
    def split(sep: str) -> Expander:
        """Return an expander that splits text labels into levels at a separator.

        "Prices | Goods" with `sep="|"` gives ("Prices", "Goods"); the parts are
        stripped. A label with fewer parts is filled with "" below. Columns where
        no label has the separator stay as they are.

        Parameters
        ----------
        sep : str
            Separator between the levels of a label.
        """

        def expander(columns: pd.Index) -> pd.Index:
            if isinstance(columns, pd.MultiIndex):
                return columns
            parts = [
                [p.strip() for p in c.split(sep)] if isinstance(c, str) else [c]
                for c in columns
            ]
            nlevels = max((len(p) for p in parts), default=1)
            if nlevels == 1:
                return columns
            rows = [
                tuple("" if periods.is_filler(v) else str(v) for v in p)
                + ("",) * (nlevels - len(p))
                for p in parts
            ]
            return pd.MultiIndex.from_tuples(rows)

        return expander

    @staticmethod
    def auto(columns: pd.Index) -> pd.Index:
        """Expand columns with the built-in expander that fits their type.

        Periods, timestamps or intervals, checked in this order, with the default
        formats. A MultiIndex and other columns stay as they are.

        Parameters
        ----------
        columns : pandas.Index
            Column keys of the table.
        """
        if isinstance(columns, pd.MultiIndex):
            return columns
        if any(isinstance(c, pd.Period) for c in columns):
            return expand.periods()(columns)
        if any(_is_datetime(c) for c in columns):
            return expand.datetimes()(columns)
        if any(isinstance(c, pd.Interval) for c in columns):
            return expand.intervals()(columns)
        return columns


# --------------------------------------------------------------------------------------
# break rules


class breaks:  # noqa: N801
    """Built-in break rules: where upper-level spans break, on top of the parents."""

    @staticmethod
    def empty_labels(columns: pd.Index) -> list[int]:
        """Return the columns where an upper label is empty, as in the column before.

        An empty upper label then breaks the spans of all upper levels, not only its
        own: two columns below an empty label are two groups.

        Parameters
        ----------
        columns : pandas.Index
            Columns as drawn; a flat index has no upper levels and gives no breaks.
        """
        if not isinstance(columns, pd.MultiIndex):
            return []
        keys = list(columns)
        upper = range(columns.nlevels - 1)
        result = [
            c
            for c in range(1, len(keys))
            if any(
                periods.is_filler(keys[c][k]) and periods.is_filler(keys[c - 1][k])
                for k in upper
            )
        ]
        return result

    @staticmethod
    def frequency(columns: pd.Index) -> list[int]:
        """Return the columns where the period frequency changes.

        "2025" above quarters and "2025" above months are two cells. The periods are
        read with `periods.parse`, so the texts must be years, quarters ("Q1") or
        months ("Jan").

        Parameters
        ----------
        columns : pandas.Index
            Columns as drawn.
        """
        letters = [
            None if (p := periods.parse(c)) is None else periods.frequency(p)
            for c in columns
        ]
        result = [
            c
            for c in range(1, len(letters))
            if None not in (letters[c - 1], letters[c]) and letters[c - 1] != letters[c]
        ]
        return result


# --------------------------------------------------------------------------------------
# styles


@dataclass(frozen=True)
class HeaderStyle:
    """How a header is drawn.

    Parameters
    ----------
    span : {"spancell", "blank"}
        How a span is drawn: "spancell" draws one cell over its columns; "blank"
        keeps one cell per column and leaves repeated labels empty.
    top_rule : bool
        If True, a line above the header.
    header_rule : bool
        If True, a line below the header.
    bottom_rule : bool
        If True, a line below the table body.
    span_rules : bool
        If True, a line below each span wider than one column.
    trim_span_rules : bool
        If True, the span lines stop short of the span's ends, as booktabs'
        `cmidrule`, so that the lines of adjacent spans stay apart.
    box_spans : bool
        If True, a box around each header cell.
    vertical_lines : {"none", "groups", "all", "labels"}
        Vertical lines in the header: none; between the top-level groups; left of
        every span, down to the lowest level; or left of each header cell with a
        label, that cell only (no line left of a blank repeat or through an empty
        cell). A line left of the first drawn column is never drawn.
    rule_width : float
        Line width of the rules and lines, in points.
    align : str or sequence of str
        Horizontal alignment of the header texts ("left", "center", "right"); one
        for all levels, or one per level, top level first.
    bold_levels : sequence of int
        Levels with bold texts, from 0 at the top.
    pad : float, optional
        Padding of the header texts, as a fraction of the cell width. If None, the
        back end's padding.
    space_below : int
        Empty rows between the header and the body.

    Notes
    -----
    Row height, vertical alignment and cell edges are not style settings: set
    them with `Selection.set` on the header cells, e.g.
    ``t.header[:].set(height=1.4, va="bottom")`` or
    ``t.cells[:, :].set(linewidth=0.5)``.
    """

    span: Literal["spancell", "blank"] = "spancell"
    top_rule: bool = False
    header_rule: bool = True
    bottom_rule: bool = False
    span_rules: bool = False
    trim_span_rules: bool = False
    box_spans: bool = False
    vertical_lines: Literal["none", "groups", "all", "labels"] = "none"
    rule_width: float = 0.8
    align: str | Sequence[str] = "center"
    bold_levels: Sequence[int] = ()
    pad: float | None = None
    space_below: int = 0

    def align_of(self, level: int) -> str:
        """Return the alignment of a header level.

        Parameters
        ----------
        level : int
            Header level, from 0 at the top. A level below the last given alignment
            takes the last one.
        """
        if isinstance(self.align, str):
            return self.align
        result = self.align[min(level, len(self.align) - 1)]
        return result


#: One line below the header.
plain = HeaderStyle()

#: Top, middle and bottom rules; trimmed span rules; no vertical lines.
booktabs = HeaderStyle(
    top_rule=True,
    header_rule=True,
    bottom_rule=True,
    span_rules=True,
    trim_span_rules=True,
)

#: Every header cell in a box.
boxed = HeaderStyle(box_spans=True, vertical_lines="all")

#: Vertical lines between the top-level groups; a line below the header.
grouped = HeaderStyle(vertical_lines="groups", header_rule=True)
