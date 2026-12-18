"""Stand-ins for HeaderLayout and RowLayout, with only the fields the spec reads.

The real classes come from `_select/headers.py` and `_select/rows.py`; these
stand-ins keep the placement tests independent of them.
"""

from dataclasses import dataclass, field

import pandas as pd


@dataclass
class HeaderSpan:
    level: int
    label: str
    start_col: int
    end_col: int


@dataclass
class HeaderLayout:
    texts: list[list[str]]
    spans: list[HeaderSpan] = field(default_factory=list)


@dataclass
class RowLayout:
    labels: list[str]
    levels: list[int]
    title_rows: list[tuple[int, str]] = field(default_factory=list)
    empty_rows: list[int] = field(default_factory=list)


def example_frame() -> pd.DataFrame:
    """Return the 4 x 3 frame of the hand-built table; row key "B" repeats."""
    columns = pd.MultiIndex.from_tuples(
        [("2025", "Q1"), ("2025", "Q2"), ("2026", "Q1")]
    )
    frame = pd.DataFrame(
        [[1, 2, 3], [4, 5, 6], [7, 8, 9], [10, 11, 12]],
        index=["A", "B", "B", "C"],
        columns=columns,
    )
    return frame


def example_layouts() -> tuple[HeaderLayout, RowLayout]:
    """Return 2 header levels, a title above rows 0 and 2, an empty row above row 2."""
    header = HeaderLayout(
        texts=[["2025", "", "2026"], ["Q1", "Q2", "Q1"]],
        spans=[HeaderSpan(0, "2025", 0, 1), HeaderSpan(0, "2026", 2, 2)],
    )
    rows = RowLayout(
        labels=["A", "B", "B", "C"],
        levels=[0, 0, 0, 0],
        title_rows=[(2, "Mid"), (0, "Top")],
        empty_rows=[2],
    )
    return header, rows
