"""Tests for footnote marks: drawn bounds of marks and note list against cells."""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import mpltablelayers as mtl

matplotlib.use("Agg")

# Figure 4 x 3 in at 100 dpi; the axes fills the figure, the table fills the upper
# two thirds of it: 3 drawn columns (label, a, b), 3 drawn rows (header, x, y).
PT = 100 / 72
GAP = 1  # points between a cell text and its mark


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


@pytest.fixture(params=BACKENDS)
def drawn(request):
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.axis("off")
    data = pd.DataFrame({"a": [1.0, 2.0], "b": [3.0, 4.0]}, index=["x", "y"])
    t = mtl.table(
        data, ax=ax, bbox=(0, 1 / 3, 1, 2 / 3), backend=request.param, fontsize=10
    )
    fig.canvas.draw()
    yield t, fig, ax
    plt.close(fig)


def _renderer(fig):
    return fig.canvas.get_renderer()


def _cell_text(t, row, col):
    return t.backend.cell(row, col).get_text()


def _extent(artist, fig):
    return artist.get_window_extent(_renderer(fig))


def _assert_after_text(mark, text, fig):
    """The mark starts right of the drawn text, its top level with the text's top."""
    fig.canvas.draw()
    m, x = _extent(mark, fig), _extent(text, fig)
    np.testing.assert_allclose(m.x0, x.x1 + GAP * PT, atol=1e-6)
    np.testing.assert_allclose(m.y1, x.y1, atol=1e-6)


# The mark: after the drawn text


@pytest.mark.parametrize("ha", ["left", "center", "right"])
def test_mark_follows_text_alignment(drawn, ha):
    t, fig, _ = drawn
    text = _cell_text(t, 1, 1)
    text.set_horizontalalignment(ha)
    layer = mtl.add_footnote(t.loc["x", "a"], "Provisional.")
    _assert_after_text(layer.artist, text, fig)


def test_mark_follows_resize(drawn):
    t, fig, _ = drawn
    text = _cell_text(t, 2, 2)
    layer = mtl.add_footnote(t.loc["y", "b"], "Estimate.")
    _assert_after_text(layer.artist, text, fig)
    before = _extent(layer.artist, fig).x0
    fig.set_size_inches(8, 6)
    _assert_after_text(layer.artist, text, fig)
    assert _extent(layer.artist, fig).x0 > 1.5 * before


def test_mark_follows_font_size(drawn):
    t, fig, _ = drawn
    text = _cell_text(t, 1, 2)
    layer = mtl.add_footnote(t.loc["x", "b"], "Estimate.")
    fig.canvas.draw()
    small = _extent(layer.artist, fig).height
    text.set_fontsize(20)
    _assert_after_text(layer.artist, text, fig)
    assert layer.artist.get_fontsize() == pytest.approx(0.7 * 20)
    assert _extent(layer.artist, fig).height > 1.5 * small


def test_given_font_size_is_kept(drawn):
    t, fig, _ = drawn
    layer = mtl.add_footnote(t.loc["x", "b"], "Estimate.", fontsize=5)
    fig.canvas.draw()
    assert layer.artist.get_fontsize() == 5


def test_mark_on_header_and_label_cells(drawn):
    t, fig, _ = drawn
    head = mtl.add_footnote(t.header[0, "b"], "In thousands.")
    label = mtl.add_footnote(t.labels["y"], "Revised.")
    _assert_after_text(head.artist, _cell_text(t, 0, 2), fig)
    _assert_after_text(label.artist, _cell_text(t, 2, 0), fig)


def test_one_mark_per_cell_of_a_selection(drawn):
    t, fig, _ = drawn
    layer = mtl.add_footnote(t.loc[:, "a"], "Estimate.")
    assert len(layer.artists) == 2
    for artist, row in zip(layer.artists, [1, 2], strict=True):
        _assert_after_text(artist, _cell_text(t, row, 1), fig)


# Numbering and the note list


def _marks(*layers):
    return [layer.artist.get_text() for layer in layers]


def test_marks_numbered_in_reading_order(drawn):
    t, _, _ = drawn
    lower = mtl.add_footnote(t.loc["y", "a"], "Lower.")
    upper = mtl.add_footnote(t.loc["x", "b"], "Upper.")
    head = mtl.add_footnote(t.header[0, "b"], "Head.")
    assert _marks(head, upper, lower) == ["1", "2", "3"]
    assert head.notes.get_text() == "1 Head.\n2 Upper.\n3 Lower."


def test_same_text_reuses_mark(drawn):
    t, _, _ = drawn
    first = mtl.add_footnote(t.loc["x", "a"], "Estimate.")
    other = mtl.add_footnote(t.loc["x", "b"], "Other.")
    again = mtl.add_footnote(t.loc["y", "b"], "Estimate.")
    assert _marks(first, other, again) == ["1", "2", "1"]
    assert first.notes.get_text() == "1 Estimate.\n2 Other."
    assert first.notes is again.notes


def test_remove_renumbers(drawn):
    t, _, _ = drawn
    first = mtl.add_footnote(t.loc["x", "a"], "First.")
    second = mtl.add_footnote(t.loc["y", "a"], "Second.")
    first.remove()
    assert _marks(second) == ["1"]
    assert second.notes.get_text() == "1 Second."
    second.remove()
    assert second.notes.get_figure(root=False) is None


@pytest.mark.parametrize(
    ("marks", "expected"),
    [
        ("letters", ["a", "b"]),
        ("symbols", ["*", "†"]),
        (["A", "B"], ["A", "B"]),
    ],
)
def test_mark_styles(drawn, marks, expected):
    t, _, _ = drawn
    first = mtl.add_footnote(t.loc["x", "a"], "First.", marks=marks)
    second = mtl.add_footnote(t.loc["y", "a"], "Second.")
    assert _marks(first, second) == expected


def test_marks_repeat_when_used_up(drawn):
    t, _, _ = drawn
    sel = [t.loc["x", "a"], t.loc["x", "b"], t.loc["y", "a"]]
    layers = [
        mtl.add_footnote(s, f"N{i}.", marks=["*", "†"]) for i, s in enumerate(sel)
    ]
    assert _marks(*layers) == ["*", "†", "**"]


def test_unknown_mark_style_raises(drawn):
    t, _, _ = drawn
    with pytest.raises(ValueError, match="marks"):
        mtl.add_footnote(t.loc["x", "a"], "N.", marks="roman")


def test_notes_below_table(drawn):
    t, fig, _ = drawn
    layer = mtl.add_footnote(t.loc["x", "a"], "Estimate.")
    fig.canvas.draw()
    box = t.cells[:, :].get_window_extent()
    notes = _extent(layer.notes, fig)
    np.testing.assert_allclose(notes.x0, box.x0, atol=1)
    np.testing.assert_allclose(notes.y1, box.y0 - 4 * PT, atol=1e-6)


def _gap_points(upper, lower, fig):
    """Space from the bottom of `upper` to the top of `lower`, in points."""
    fig.canvas.draw()
    return (_extent(upper, fig).y0 - _extent(lower, fig).y1) / PT


def test_notes_below_an_earlier_note(drawn):
    t, fig, _ = drawn
    note = t.add_note("Source: made up.")
    layer = mtl.add_footnote(t.loc["x", "a"], "Estimate.")
    assert _gap_points(note.artist, layer.notes, fig) == pytest.approx(4)
    fig.set_size_inches(8, 6)
    assert _gap_points(note.artist, layer.notes, fig) == pytest.approx(4)


# Notes below the table stack in the order they were added


def test_two_notes_below_do_not_overlap(drawn):
    t, fig, _ = drawn
    first = t.add_note("Source: made up.")
    second = t.add_note("Note: rounded.", pad=6, loc="right")
    assert _gap_points(first.artist, second.artist, fig) == pytest.approx(6)
    fig.set_size_inches(8, 6)
    assert _gap_points(first.artist, second.artist, fig) == pytest.approx(6)
    # the first note keeps its place under the table
    box = t.cells[:, :].get_window_extent()
    top = _extent(first.artist, fig).y1
    np.testing.assert_allclose(top, box.y0 - 4 * PT, atol=1e-6)


def test_note_after_footnotes_goes_below_the_list(drawn):
    t, fig, _ = drawn
    layer = mtl.add_footnote(t.loc["x", "a"], "Estimate.")
    note = t.add_note("Source: made up.")
    assert _gap_points(layer.notes, note.artist, fig) == pytest.approx(4)
    mtl.add_footnote(t.loc["y", "a"], "Second note.")
    assert _gap_points(layer.notes, note.artist, fig) == pytest.approx(4)


def test_removed_footnotes_free_their_place(drawn):
    t, fig, _ = drawn
    layer = mtl.add_footnote(t.loc["x", "a"], "Estimate.")
    note = t.add_note("Source: made up.")
    layer.remove()
    fig.canvas.draw()
    box = t.cells[:, :].get_window_extent()
    top = _extent(note.artist, fig).y1
    np.testing.assert_allclose(top, box.y0 - 4 * PT, atol=1e-6)


def test_note_above_does_not_stack_below(drawn):
    t, fig, _ = drawn
    t.add_note("Title.", side="above")
    below = t.add_note("Source: made up.")
    fig.canvas.draw()
    box = t.cells[:, :].get_window_extent()
    top = _extent(below.artist, fig).y1
    np.testing.assert_allclose(top, box.y0 - 4 * PT, atol=1e-6)


def test_tables_keep_their_own_numbers(drawn):
    t, _, ax = drawn
    other = mtl.table(pd.DataFrame({"c": [1]}), ax=ax, bbox=(0, 0, 1, 0.2))
    mtl.add_footnote(t.loc["x", "a"], "First.")
    layer = mtl.add_footnote(other.loc[0, "c"], "Other.")
    assert _marks(layer) == ["1"]


def test_selection_delegates(drawn):
    t, _, _ = drawn
    layer = t.loc["x", "a"].add_footnote("Estimate.")
    assert _marks(layer) == ["1"]
    assert layer.artist in t.artists


def test_plottable_marks_follow_text():
    plottable = pytest.importorskip("plottable", reason="uv sync --group doc")
    fig, ax = plt.subplots(figsize=(4, 3), dpi=100)
    data = pd.DataFrame(
        {"a": [1, 2], "b": [3, 4]}, index=pd.Index(["x", "y"], name="k")
    )
    t = mtl.Table.wrap(plottable.Table(data, ax=ax))
    body = mtl.add_footnote(t.loc["x", "a"], "Body.")
    head = mtl.add_footnote(t.header[0, "b"], "Head.")
    assert _marks(head, body) == ["1", "2"]
    _assert_after_text(body.artist, t.backend.cell(1, 1).text, fig)
    _assert_after_text(head.artist, t.backend.cell(0, 2).text, fig)
    plt.close(fig)


def _ink(fig, rgb):
    """Pixel bounds (x0, y0, x1, y1) of the drawn pixels close to `rgb`, y up."""
    fig.canvas.draw()
    buffer = np.asarray(fig.canvas.buffer_rgba())[:, :, :3].astype(int)
    rows, cols = np.nonzero((np.abs(buffer - rgb) < 60).all(axis=2))
    assert rows.size, f"no pixel of colour {rgb} drawn"
    height = buffer.shape[0]
    return cols.min(), height - 1 - rows.max(), cols.max() + 1, height - rows.min()


def test_drawn_pixels_follow_resize(drawn):
    # Extents come from the same transforms the renderer uses; this checks the
    # rendered buffer, so a stale cached transform would show here.
    t, fig, _ = drawn
    note = t.add_note("Source: made up.")
    layer = mtl.add_footnote(t.loc["x", "b"], "Estimate.", color="red")
    layer.notes.set_color("blue")
    fig.canvas.draw()
    fig.set_size_inches(8, 6)
    fig.canvas.draw()
    # positions from the cells and the source note, not from the marked artists;
    # glyph ink starts up to a few pixels inside a text's extent
    text = _extent(_cell_text(t, 1, 2), fig)
    x0, _, _, y1 = _ink(fig, (255, 0, 0))
    assert text.x1 + GAP * PT - 1 <= x0 <= text.x1 + GAP * PT + 3
    assert text.y1 - 6 <= y1 <= text.y1 + 1
    _, _, _, y1 = _ink(fig, (0, 0, 255))
    top = _extent(note.artist, fig).y0 - 4 * PT
    assert top - 8 <= y1 <= top + 1
