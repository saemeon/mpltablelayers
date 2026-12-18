import dataclasses
import datetime

import pandas as pd
import pytest

from mpltablelayers._select import headers, periods
from mpltablelayers._select.headers import HeaderLayout, breaks, expand

PERIOD_RULES = {
    "expand": expand.auto,
    "breaks": [breaks.empty_labels, breaks.frequency],
}


def spans_of(layout, level):
    return [(s.label, s.start_col, s.end_col) for s in layout.spans if s.level == level]


# --------------------------------------------------------------------------------------
# HeaderLayout.from_columns


def test_flat_columns_give_one_level_without_spans():
    layout = HeaderLayout.from_columns(pd.Index(["A", "A", "B"]))
    assert layout.nlevels == 1
    assert layout.texts == [["A", "A", "B"]]
    assert spans_of(layout, 0) == [("A", 0, 0), ("A", 1, 1), ("B", 2, 2)]


def test_a_list_of_tuples_gives_levels():
    layout = HeaderLayout.from_columns([("2025", "Q1"), ("2025", "Q2"), ("2026", "Q1")])
    assert layout.texts == [["2025", "2025", "2026"], ["Q1", "Q2", "Q1"]]
    assert spans_of(layout, 0) == [("2025", 0, 1), ("2026", 2, 2)]
    assert spans_of(layout, 1) == [("Q1", 0, 0), ("Q2", 1, 1), ("Q1", 2, 2)]


def test_the_lowest_level_never_spans():
    columns = pd.MultiIndex.from_tuples([("A", "x"), ("A", "x"), ("B", "x")])
    layout = HeaderLayout.from_columns(columns)
    assert spans_of(layout, 0) == [("A", 0, 1), ("B", 2, 2)]
    assert spans_of(layout, 1) == [("x", 0, 0), ("x", 1, 1), ("x", 2, 2)]


def test_a_parent_change_breaks_the_span_three_levels():
    columns = pd.MultiIndex.from_tuples(
        [
            ("2025", "Q1", "M1"),
            ("2025", "Q1", "M2"),
            ("2025", "Q2", "M1"),
            ("2026", "Q2", "M1"),
        ]
    )
    layout = HeaderLayout.from_columns(columns)
    assert spans_of(layout, 0) == [("2025", 0, 2), ("2026", 3, 3)]
    # "Q2" at columns 2 and 3 is two cells: the year above changes
    assert spans_of(layout, 1) == [("Q1", 0, 1), ("Q2", 2, 2), ("Q2", 3, 3)]
    assert layout.blanked() == [
        ["2025", "", "", "2026"],
        ["Q1", "", "Q2", "Q2"],
        ["M1", "M2", "M1", "M1"],
    ]


def test_spanning_false_gives_one_span_per_cell():
    columns = pd.MultiIndex.from_tuples([("2025", "Q1"), ("2025", "Q2")])
    layout = HeaderLayout.from_columns(columns, spanning=False)
    assert spans_of(layout, 0) == [("2025", 0, 0), ("2025", 1, 1)]
    assert layout.blanked() == [["2025", "2025"], ["Q1", "Q2"]]


def test_empty_labels_never_span():
    columns = pd.MultiIndex.from_tuples(
        [("", "x"), (None, "y"), ("A", "z"), ("A", "w")]
    )
    layout = HeaderLayout.from_columns(columns)
    assert layout.texts == [["", "", "A", "A"], ["x", "y", "z", "w"]]
    assert spans_of(layout, 0) == [("", 0, 0), ("", 1, 1), ("A", 2, 3)]


def test_the_spans_cover_every_column_once_per_level():
    columns = pd.MultiIndex.from_tuples(
        [("", "a", "x"), ("B", "b", "y"), ("B", "b", "z"), ("C", "", "w")]
    )
    layout = HeaderLayout.from_columns(columns)
    for level in range(3):
        covered = [
            c
            for s in layout.spans
            if s.level == level
            for c in range(s.start_col, s.end_col + 1)
        ]
        assert covered == [0, 1, 2, 3]


def test_break_keys_break_all_upper_levels():
    columns = pd.MultiIndex.from_tuples(
        [("2025", "Q1"), ("2025", "Q2"), ("2025", "Q3")]
    )
    layout = HeaderLayout.from_columns(columns, break_keys=[("2025", "Q2")])
    assert spans_of(layout, 0) == [("2025", 0, 0), ("2025", 1, 2)]
    assert layout.blanked()[0] == ["2025", "2025", ""]


def test_break_keys_may_be_the_original_or_the_drawn_keys():
    columns = pd.period_range("2025Q1", periods=3, freq="Q")
    by_period = HeaderLayout.from_columns(
        columns, expand=expand.periods(), break_keys=[columns[2]]
    )
    by_text = HeaderLayout.from_columns(
        columns, expand=expand.periods(), break_keys=[("2025", "Q3")]
    )
    assert (
        spans_of(by_period, 0)
        == spans_of(by_text, 0)
        == [("2025", 0, 1), ("2025", 2, 2)]
    )


def test_an_unknown_break_key_raises():
    columns = pd.MultiIndex.from_tuples([("A", "x"), ("A", "y")])
    with pytest.raises(KeyError, match="is not a column"):
        HeaderLayout.from_columns(columns, break_keys=[("A", "q")])


def test_an_expander_that_changes_the_length_raises():
    with pytest.raises(ValueError, match="returned 1 columns for 2"):
        HeaderLayout.from_columns(
            pd.Index(["a", "b"]), expand=lambda c: pd.Index(["a"])
        )


def test_a_break_rule_alone_and_in_a_list_give_the_same():
    columns = pd.MultiIndex.from_tuples([("A", "x"), ("A", "y"), ("A", "z")])
    alone = HeaderLayout.from_columns(columns, breaks=lambda c: [2])
    listed = HeaderLayout.from_columns(columns, breaks=[lambda c: [2]])
    assert spans_of(alone, 0) == spans_of(listed, 0) == [("A", 0, 1), ("A", 2, 2)]


# --------------------------------------------------------------------------------------
# cases of period tables


QUARTERS = pd.period_range("2026Q1", periods=3, freq="Q")


def test_periods_year_above_quarters():
    layout = HeaderLayout.from_columns(QUARTERS, **PERIOD_RULES)
    assert layout.texts == [["2026", "2026", "2026"], ["Q1", "Q2", "Q3"]]
    assert spans_of(layout, 0) == [("2026", 0, 2)]


def test_periods_a_year_column_next_to_quarters_starts_its_own_cell():
    columns = pd.Index(
        [*QUARTERS[1:], pd.Period("2026", freq="Y"), pd.Period("2027-01", freq="M")]
    )
    layout = HeaderLayout.from_columns(columns, **PERIOD_RULES)
    assert layout.texts == [["2026", "2026", "2026", "2027"], ["Q2", "Q3", "", "Jan"]]
    assert layout.blanked() == [["2026", "", "2026", "2027"], ["Q2", "Q3", "", "Jan"]]


def test_periods_one_year_above_quarters_then_months_is_two_cells():
    columns = pd.MultiIndex.from_tuples(
        [("2025", "Q2"), ("2025", "Q3"), ("2025", "Jan"), ("2025", "Feb")]
    )
    assert breaks.frequency(columns) == [2]
    layout = HeaderLayout.from_columns(columns, **PERIOD_RULES)
    assert spans_of(layout, 0) == [("2025", 0, 1), ("2025", 2, 3)]
    without = HeaderLayout.from_columns(columns)
    assert spans_of(without, 0) == [("2025", 0, 3)]


def test_periods_weights_next_to_periods_stands_on_the_year_line():
    columns = pd.Index(["Weights", *QUARTERS[:2]])
    layout = HeaderLayout.from_columns(columns, **PERIOD_RULES)
    assert layout.texts == [["Weights", "2026", "2026"], ["", "Q1", "Q2"]]
    assert layout.blanked() == [["Weights", "2026", ""], ["", "Q1", "Q2"]]
    assert list(layout.columns) == [("Weights", ""), ("2026", "Q1"), ("2026", "Q2")]


def test_periods_empty_labels_break_the_levels_below():
    columns = pd.MultiIndex.from_tuples(
        [("", "A", "x"), ("", "A", "y"), ("B", "C", "z")]
    )
    assert breaks.empty_labels(columns) == [1]
    assert spans_of(HeaderLayout.from_columns(columns), 1)[0] == ("A", 0, 1)
    layout = HeaderLayout.from_columns(columns, **PERIOD_RULES)
    assert spans_of(layout, 1) == [("A", 0, 0), ("A", 1, 1), ("C", 2, 2)]


def test_periods_text_columns_stay_flat():
    layout = HeaderLayout.from_columns(QUARTERS.astype(str), **PERIOD_RULES)
    assert layout.texts == [["2026Q1", "2026Q2", "2026Q3"]]


# --------------------------------------------------------------------------------------
# expanders


def test_periods_formats_each_frequency():
    columns = pd.Index(
        [
            pd.Period("2025", freq="Y"),
            pd.Period("2025Q4", freq="Q"),
            pd.Period("2025-03", freq="M"),
            pd.Period("2025-01-06", freq="W"),  # Monday 6 Jan 2025: ISO week 2
            pd.Period("2025-01-07", freq="D"),
        ]
    )
    assert list(expand.periods()(columns)) == [
        ("2025", ""),
        ("2025", "Q4"),
        ("2025", "Mar"),
        ("2025", "W02"),
        ("2025", "07 Jan"),
    ]


def test_periods_week_at_the_year_end_takes_the_iso_year():
    # the week of Monday 30 Dec 2024 is ISO week 1 of 2025
    shown = expand.periods()(pd.Index([pd.Period("2024-12-30", freq="W")]))
    assert list(shown) == [("2025", "W01")]


def test_periods_fmt_updates_one_frequency():
    shown = expand.periods(fmt={"M": ("%y", "%B")})(
        pd.period_range("2025-01", periods=2, freq="M")
    )
    assert list(shown) == [("25", "January"), ("25", "February")]


def test_periods_leaves_years_only_a_multiindex_and_text_as_they_are():
    years = pd.period_range("2024", periods=2, freq="Y")
    multi = pd.MultiIndex.from_tuples([("a", "b")])
    text = pd.Index(["a", "b"])
    for columns in (years, multi, text):
        assert expand.periods()(columns) is columns


def test_datetimes_default_levels_year_and_month():
    columns = pd.Index(
        [pd.Timestamp("2025-11-30"), pd.Timestamp("2025-12-31"), "Total"]
    )
    assert list(expand.datetimes()(columns)) == [
        ("2025", "Nov"),
        ("2025", "Dec"),
        ("Total", ""),
    ]


def test_datetimes_chosen_levels_and_python_dates():
    columns = pd.Index([datetime.date(2025, 2, 3), datetime.datetime(2025, 8, 9)])
    shown = expand.datetimes(levels=("year", "quarter", "day"), fmt={"day": "%d.%m."})(
        columns
    )
    assert list(shown) == [("2025", "Q1", "03.02."), ("2025", "Q3", "09.08.")]


def test_datetimes_one_level_gives_a_flat_index():
    shown = expand.datetimes(levels=("year",))(
        pd.DatetimeIndex(["2024-05-01", "2025-05-01"])
    )
    assert not isinstance(shown, pd.MultiIndex)
    assert list(shown) == ["2024", "2025"]


def test_datetimes_unknown_level_raises():
    with pytest.raises(ValueError, match="unknown calendar levels"):
        expand.datetimes(levels=("year", "hour"))


def test_intervals_as_labels_and_with_a_group_above():
    bins = pd.interval_range(start=10, end=30, freq=10)  # (10, 20], (20, 30]
    columns = pd.Index([*bins, "All"])
    assert list(expand.intervals()(columns)) == ["10–20", "20–30", "All"]
    decade = expand.intervals(
        fmt="{left}-{right} ({closed})", group=lambda iv: f"{iv.left // 20 * 20}s"
    )
    assert list(decade(columns)) == [
        ("0s", "10-20 (right)"),
        ("20s", "20-30 (right)"),
        ("All", ""),
    ]


def test_split_text_labels_into_levels():
    columns = pd.Index(["Prices | Goods", "Prices | Services", "Total"])
    shown = expand.split("|")(columns)
    assert list(shown) == [("Prices", "Goods"), ("Prices", "Services"), ("Total", "")]
    layout = HeaderLayout.from_columns(columns, expand=expand.split("|"))
    assert spans_of(layout, 0) == [("Prices", 0, 1), ("Total", 2, 2)]


def test_split_without_the_separator_leaves_the_columns():
    columns = pd.Index(["a", "b"])
    assert expand.split("|")(columns) is columns


def test_auto_picks_by_type():
    assert list(expand.auto(pd.Index([pd.Period("2025Q1", freq="Q")]))) == [
        ("2025", "Q1")
    ]
    assert list(expand.auto(pd.DatetimeIndex(["2025-01-31"]))) == [("2025", "Jan")]
    assert list(expand.auto(pd.interval_range(0, 1, periods=1))) == ["0–1"]
    text = pd.Index(["a | b"])
    assert expand.auto(text) is text


# --------------------------------------------------------------------------------------
# periods.parse


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        (pd.Period("2025Q1", freq="Q"), pd.Period("2025Q1", freq="Q")),
        ("2025", pd.Period("2025", freq="Y")),
        (("2025", ""), pd.Period("2025", freq="Y")),
        (("2025", None), pd.Period("2025", freq="Y")),
        (("2025", "Q3"), pd.Period("2025Q3", freq="Q")),
        (("2025", "Jan"), pd.Period("2025-01", freq="M")),
        (("2025", "september"), pd.Period("2025-09", freq="M")),
        (("Weights", ""), None),
        (("2025", "Q5"), None),
        (("Prices", "2025", "Q1"), None),
        ("2025Q1", None),
    ],
)
def test_parse(label, expected):
    assert periods.parse(label) == expected


def test_frequency_letters():
    assert periods.frequency(pd.Period("2025", freq="Y")) == "Y"
    assert periods.frequency(pd.Period("2025Q1", freq="Q")) == "Q"
    assert periods.frequency(pd.Period("2025-01-06", freq="W")) == "W"


# --------------------------------------------------------------------------------------
# HeaderStyle


def test_presets_differ_in_their_rules():
    assert headers.plain.header_rule and not headers.plain.top_rule
    assert headers.booktabs.top_rule and headers.booktabs.bottom_rule
    assert (
        headers.booktabs.trim_span_rules and headers.booktabs.vertical_lines == "none"
    )
    assert headers.boxed.box_spans
    assert headers.grouped.vertical_lines == "groups"


def test_a_custom_style_from_a_preset():
    custom = dataclasses.replace(
        headers.booktabs, bold_levels=[0], align=("center", "right")
    )
    assert custom.top_rule
    assert custom.bold_levels == [0]
    assert [custom.align_of(level) for level in range(3)] == [
        "center",
        "right",
        "right",
    ]
    assert headers.booktabs.bold_levels == ()


def test_presets_are_frozen():
    with pytest.raises(dataclasses.FrozenInstanceError):
        headers.plain.header_rule = False  # type: ignore[misc]
