"""
Cell styles from a pandas Styler
================================

``read_styler`` reads what a pandas ``Styler`` computes: background and text colours,
bold and italic, alignment, number formats and hidden rows and columns.

It returns a ``StyledTable``: the data without hidden rows, the style of each styled
cell and the formatted texts. The styles are read by today's code and drawn here with
``make_table``. The coming ``Table`` object will take a Styler directly and apply its
styles through selections, so that a Styler and explicit calls compose.
"""

# %%
import warnings

import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

data = pd.DataFrame(
    {
        "Goods": [1.234, 2.5, -0.3, 4.1],
        "Services": [2.0, 3.1, 2.2, -1.0],
        "Energy": [5.5, -2.2, 0.4, 1.0],
    },
    index=["Jan", "Feb", "Mar", "Apr"],
)
styler = (
    data.style.format("{:.1f}")
    .highlight_max(color="#c6efce")
    .map(lambda v: "color: #c00000" if v < 0 else "")
    .set_properties(subset=["Goods"], **{"font-weight": "bold"})
    .set_properties(subset=pd.IndexSlice["Feb", :], **{"font-style": "italic"})
    .map_index(lambda v: "font-weight: bold; background-color: #dbe6f2", axis=1)
    .hide(["Mar"])
)

# %%
# The read styles
# ---------------
# Cells count from 0 in the shown data: "Mar" is hidden, so "Apr" is row 2. The
# header row is row -1.

styled = mtl.read_styler(styler)
print(styled.data, end="\n\n")
for (row, col), style in sorted(styled.cells.items()):
    print((row, col), style)
print("\ntexts:", styled.texts)

# %%
# CSS that a table does not draw
# ------------------------------
# ``read_styler`` warns and lists such CSS in ``left_out``, e.g. a font size or the
# gradient of ``Styler.bar``.

with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    unread = mtl.read_styler(data.style.bar().set_properties(**{"font-size": "8pt"}))
print("left out:", unread.left_out)
print("warning: ", caught[0].message)

# %%
# Drawn with make_table
# ---------------------
# Each ``CellStyle`` becomes a property dictionary of ``make_table``, by the same
# (row, column) positions. A background becomes a shade behind the cell
# (``span_cells``): the cells of ``make_table`` are open at the sides, and
# matplotlib does not fill an open cell.


def properties(style):
    """Return the make_table properties of a cell style."""
    text = {}
    if style.weight:
        text["weight"] = style.weight
    if style.style:
        text["style"] = style.style
    if style.color:
        text["color"] = style.color
    if style.align:
        text["ha"] = style.align
    return {"text_props": text}


shown = styled.data.astype(object)
for (row, col), text in styled.texts.items():
    shown.iloc[row, col] = text

fig, ax = plt.subplots(figsize=(5, 1.8))
ax.axis("off")
_ = mtl.make_table(
    shown,
    ax=ax,
    cell_properties=[(cell, properties(s)) for cell, s in styled.cells.items()],
    span_cells=[
        (cell, 1, 1, {"facecolor": s.background})
        for cell, s in styled.cells.items()
        if s.background
    ],
)

_ = plt.tight_layout()
