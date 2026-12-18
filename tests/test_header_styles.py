"""Header styles drawn on a table: positions of texts, rules, boxes and lines.

The figure is 4 x 3 in at 100 dpi and the axes fills it, so axes coordinates times
(400, 300) are pixels. The table fills the axes: 4 drawn columns (label, A/x, A/y,
B/z) of 100 px and, without inserted rows, 4 drawn rows (two header levels, two
body rows) of 75 px.
"""

import dataclasses

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import mpltablelayers as mtl

matplotlib.use("Agg")

COLUMNS = pd.MultiIndex.from_tuples([("A", "x"), ("A", "y"), ("B", "z")])
DATA = pd.DataFrame([[1, 2, 3], [4, 5, 6]], index=["r1", "r2"], columns=COLUMNS)


@pytest.fixture
def draw():
    figures = []

    def _draw(style, data=DATA, **kwargs):
        fig = plt.figure(figsize=(4, 3), dpi=100)
        ax = fig.add_axes((0, 0, 1, 1))
        ax.axis("off")
        t = mtl.table(data, ax=ax, header=style, bbox=(0, 0, 1, 1), **kwargs)
        fig.canvas.draw()
        figures.append(fig)
        return t, fig, ax

    yield _draw
    for fig in figures:
        plt.close(fig)


def _by_gid(ax, gid):
    return [a for a in ax.get_children() if a.get_gid() == gid]


def _line_px(line):
    xy = np.column_stack(line.get_data())
    return line.get_transform().transform(xy)


def _ends(line):
    return tuple(float(v) for v in np.round(_line_px(line).ravel(), 6))


def _text_px(text):
    return text.get_transform().transform(text.get_position())


def _cell_texts(t, row):
    return [t.artist[row, c].get_text().get_text() for c in range(t.spec.shape[1])]


def test_spancell_draws_one_text_centred_over_the_span(draw):
    t, _, ax = draw(mtl.plain_header)
    (text,) = _by_gid(ax, "mtl-span-text")
    assert text.get_text() == "A"
    # A covers drawn columns 1-2 (100-300 px) of header row 0 (225-300 px)
    np.testing.assert_allclose(_text_px(text), [200, 262.5])
    assert _cell_texts(t, 0) == ["", "", "", "B"]
    assert _cell_texts(t, 1) == ["", "x", "y", "z"]


def test_left_and_right_span_texts_keep_the_cell_padding(draw):
    _, _, ax = draw(dataclasses.replace(mtl.plain_header, align="left"))
    (text,) = _by_gid(ax, "mtl-span-text")
    np.testing.assert_allclose(_text_px(text), [100 + 0.1 * 100, 262.5])
    _, _, ax = draw(dataclasses.replace(mtl.plain_header, align=["right", "left"]))
    (text,) = _by_gid(ax, "mtl-span-text")
    np.testing.assert_allclose(_text_px(text), [300 - 0.1 * 100, 262.5])


def test_alignment_and_bold_per_level_on_cell_texts(draw):
    style = dataclasses.replace(
        mtl.plain_header, align=["right", "left"], bold_levels=[1]
    )
    t, _, ax = draw(style)
    z = t.artist[1, 3].get_text()
    assert z.get_horizontalalignment() == "left"
    assert z.get_fontweight() == "bold"
    np.testing.assert_allclose(_text_px(z)[0], 300 + 0.1 * 100)
    (text,) = _by_gid(ax, "mtl-span-text")
    assert text.get_fontweight() == "normal"


def test_blank_span_leaves_repeated_labels_empty(draw):
    t, _, ax = draw(dataclasses.replace(mtl.plain_header, span="blank"))
    assert _cell_texts(t, 0) == ["", "A", "", "B"]
    assert _by_gid(ax, "mtl-span-text") == []


def test_header_cells_have_no_edges_and_body_edges_follow_edges(draw):
    t, _, _ = draw(mtl.plain_header)
    assert all(t.artist[0, c].visible_edges == "" for c in range(4))
    assert t.artist[2, 1].visible_edges == ""
    t, _, _ = draw(mtl.plain_header, edges="closed")
    assert t.artist[1, 1].visible_edges == ""
    assert t.artist[2, 1].visible_edges == "BRTL"


def test_booktabs_rules(draw):
    _, _, ax = draw(mtl.booktabs)
    (top,) = _by_gid(ax, "mtl-top-rule")
    (mid,) = _by_gid(ax, "mtl-header-rule")
    (bottom,) = _by_gid(ax, "mtl-bottom-rule")
    np.testing.assert_allclose(_line_px(top), [[0, 300], [400, 300]])
    np.testing.assert_allclose(_line_px(mid), [[0, 150], [400, 150]])
    np.testing.assert_allclose(_line_px(bottom), [[0, 0], [400, 0]])
    (rule,) = _by_gid(ax, "mtl-span-rule")
    # trimmed by 0.5 em of a 10 pt font: 5 pt = 6.94 px at 100 dpi
    trim = 0.5 * 10 / 72 * 100
    ends = rule.get_transform().transform(rule.get_path().vertices)[[0, -1]]
    np.testing.assert_allclose(ends, [[100 + trim, 225], [300 - trim, 225]])


def test_untrimmed_span_rule_runs_the_span_width(draw):
    _, _, ax = draw(dataclasses.replace(mtl.booktabs, trim_span_rules=False))
    (rule,) = _by_gid(ax, "mtl-span-rule")
    np.testing.assert_allclose(_line_px(rule), [[100, 225], [300, 225]])


def test_plain_has_only_the_header_rule(draw):
    _, _, ax = draw(mtl.plain_header)
    gids = {a.get_gid() for a in ax.get_children()} - {None}
    assert gids == {"mtl-span-text", "mtl-header-rule"}


def test_boxed_boxes_every_span(draw):
    _, _, ax = draw(mtl.boxed)
    boxes = _by_gid(ax, "mtl-header-box")
    extents = sorted(
        tuple(np.round(b.get_transform().transform([[0, 0], [1, 1]]).ravel(), 6))
        for b in boxes
    )
    assert extents == [
        (100, 150, 200, 225),
        (100, 225, 300, 300),
        (200, 150, 300, 225),
        (300, 150, 400, 225),
        (300, 225, 400, 300),
    ]


def test_vertical_lines_between_groups_run_through_the_header(draw):
    _, _, ax = draw(mtl.grouped)
    lines = sorted(_ends(v) for v in _by_gid(ax, "mtl-header-vline"))
    assert lines == [(100, 150, 100, 300), (300, 150, 300, 300)]


def test_all_vertical_lines_never_cross_a_span_label(draw):
    style = dataclasses.replace(mtl.plain_header, vertical_lines="all")
    _, _, ax = draw(style)
    lines = sorted(_ends(v) for v in _by_gid(ax, "mtl-header-vline"))
    # level 0: left of A and B, down through level 1; level 1: left of x, y and z
    assert lines == [
        (100, 150, 100, 225),
        (100, 150, 100, 300),
        (200, 150, 200, 225),
        (300, 150, 300, 225),
        (300, 150, 300, 300),
    ]


def test_space_below_inserts_empty_rows_under_the_rule(draw):
    style = dataclasses.replace(mtl.plain_header, space_below=1)
    t, _, ax = draw(style)
    assert [track.region for track in t.spec.drawn_rows] == [
        mtl.Region.HEADER,
        mtl.Region.HEADER,
        mtl.Region.EMPTY,
        mtl.Region.BODY,
        mtl.Region.BODY,
    ]
    # five rows of 60 px: the rule sits under header row 1, at 300 - 2 * 60
    (rule,) = _by_gid(ax, "mtl-header-rule")
    np.testing.assert_allclose(_line_px(rule)[:, 1], [180, 180])


def test_elements_follow_a_resize(draw):
    _, fig, ax = draw(mtl.booktabs)
    fig.set_size_inches(8, 3)
    fig.canvas.draw()
    (mid,) = _by_gid(ax, "mtl-header-rule")
    np.testing.assert_allclose(_line_px(mid), [[0, 150], [800, 150]])
    (text,) = _by_gid(ax, "mtl-span-text")
    np.testing.assert_allclose(_text_px(text), [400, 262.5])


def test_span_text_follows_the_table_font_size(draw):
    t, fig, ax = draw(mtl.plain_header)
    t.artist.set_fontsize(7)
    fig.canvas.draw()
    (text,) = _by_gid(ax, "mtl-span-text")
    assert text.get_fontsize() == 7


def test_period_header_as_a_configuration(draw):
    columns = [*pd.period_range("2024Q4", periods=3, freq="Q"), "Weights"]
    data = pd.DataFrame([[1.0] * 4], index=["CPI"], columns=columns)
    layout = mtl.HeaderLayout.from_columns(
        data.columns,
        expand=mtl.expand_periods(),
        breaks=[mtl.breaks_empty_labels, mtl.breaks_frequency],
    )
    style = mtl.HeaderStyle(span="blank", vertical_lines="all", header_rule=False)
    t, _, ax = draw(style, data=data, header_layout=layout)
    assert _cell_texts(t, 0) == ["", "2024", "2025", "", "Weights"]
    assert _cell_texts(t, 1) == ["", "Q4", "Q1", "Q2", ""]
    # 5 columns of 80 px, 3 rows of 100 px; header rows 100-300 px
    lines = sorted(_ends(v) for v in _by_gid(ax, "mtl-header-vline"))
    assert lines == [
        (80, 100, 80, 200),
        (80, 100, 80, 300),
        (160, 100, 160, 200),
        (160, 100, 160, 300),
        (240, 100, 240, 200),
        (320, 100, 320, 200),
        (320, 100, 320, 300),
    ]


def test_header_style_without_row_style_keeps_title_in_label_cell(draw):
    index = pd.MultiIndex.from_tuples([("T", "a"), ("T", "b")])
    data = pd.DataFrame({"v": [1, 2]}, index=index)
    t, _, _ = draw(mtl.plain_header, data=data)
    assert _cell_texts(t, 1) == ["T", ""]
    assert _cell_texts(t, 2) == ["a", "1"]


def test_without_style_flat_cells_are_plain(draw):
    data = DATA.set_axis(["x", "y", "z"], axis=1)
    t, _, ax = draw(None, data=data)
    assert _cell_texts(t, 0) == ["", "x", "y", "z"]
    assert _cell_texts(t, 1) == ["r1", "1", "2", "3"]
    assert t.artist[0, 1].visible_edges == "BRTL"
    assert {a.get_gid() for a in ax.get_children()} == {None}


def test_without_style_levels_are_boxed_spans(draw):
    t, _, ax = draw(None)
    # "A" spans its two columns once; "B" is one column wide, a cell text
    assert _cell_texts(t, 0) == ["", "", "", "B"]
    assert _cell_texts(t, 1) == ["", "x", "y", "z"]
    assert [a.get_text() for a in _by_gid(ax, "mtl-span-text")] == ["A"]
    # body cells keep the back end's edges
    assert t.artist[2, 1].visible_edges == "BRTL"


# --------------------------------------------------------------------------------------
# default break rules of mtl.table

# quarters, then the year itself: "2025" over Q3 and Q4 must not cover the year
YEAR_AFTER_QUARTERS = pd.DataFrame(
    [[1.0, 2.0, 3.0, 4.0, 5.0]],
    index=["Sales"],
    columns=[
        *pd.period_range("2025Q3", periods=2, freq="Q"),
        pd.Period("2025", freq="Y"),
        *pd.period_range("2026Q1", periods=2, freq="Q"),
    ],
)


def _top_spans(t):
    spans = t.spec.header.spans
    result = [(s.label, s.start_col, s.end_col) for s in spans if s.level == 0]
    return result


def test_table_breaks_by_default_with_a_header_style(draw):
    t, _, _ = draw(mtl.booktabs, data=YEAR_AFTER_QUARTERS)
    assert _top_spans(t) == [
        ("2025", 0, 1),
        ("2025", 2, 2),
        ("2026", 3, 4),
    ]


def test_table_breaks_by_default_for_a_styler(draw):
    styler = YEAR_AFTER_QUARTERS.style.format("{:.1f}")
    t, _, _ = draw(mtl.booktabs, data=styler)
    assert _top_spans(t) == [
        ("2025", 0, 1),
        ("2025", 2, 2),
        ("2026", 3, 4),
    ]


def test_table_breaks_empty_list_turns_the_rules_off(draw):
    t, _, _ = draw(mtl.booktabs, data=YEAR_AFTER_QUARTERS, breaks=[])
    assert _top_spans(t) == [("2025", 0, 2), ("2026", 3, 4)]


def test_table_breaks_takes_own_rules(draw):
    t, _, _ = draw(mtl.booktabs, data=YEAR_AFTER_QUARTERS, breaks=lambda c: [1])
    assert _top_spans(t) == [("2025", 0, 0), ("2025", 1, 2), ("2026", 3, 4)]


def test_table_breaks_with_a_header_layout_raises(draw):
    layout = mtl.HeaderLayout.from_columns(YEAR_AFTER_QUARTERS.columns)
    with pytest.raises(ValueError, match="breaks"):
        draw(
            mtl.booktabs,
            data=YEAR_AFTER_QUARTERS,
            header_layout=layout,
            breaks=[],
        )


def test_table_without_header_style_keeps_multiindex_spans(draw):
    # no header style: no expansion and no default break rules
    columns = pd.MultiIndex.from_tuples(
        [("X", "", "a"), ("X", "", "b"), ("Y", "c", "d")]
    )
    data = pd.DataFrame([[1, 2, 3]], index=["r"], columns=columns)
    t, _, _ = draw(None, data=data)
    assert _top_spans(t) == [("X", 0, 1), ("Y", 2, 2)]
