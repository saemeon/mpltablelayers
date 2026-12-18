"""
Draw a pandas Styler
====================

``mtl.table`` takes a pandas ``Styler`` and draws what ``read_styler`` reads.

Background colours become the cell fills, and bold, italic, text colour and alignment
become the text properties of each cell. The table draws the Styler's formatted texts,
and leaves out the hidden rows and columns. The data stays the Styler's data, so
``t.loc[...].values`` gives the numbers, not the texts. ``read_styler`` returns what
the table reads from the Styler.
"""

# %%
import warnings

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Rectangle

import mpltablelayers as mtl

# Monthly sales of a bakery chain, in thousands, and the change on last month in %.
sales = pd.DataFrame(
    {
        "North": [12.4, 8.1, 15.3, 6.2, 3.9, 45.9],
        "Centre": [18.0, 11.6, 21.4, 9.5, 5.1, 65.6],
        "Harbour": [9.7, 6.9, 12.8, 7.7, 2.4, 39.5],
        "Change": [3.2, -1.4, 5.8, -0.6, 1.1, 2.5],
        "Code": [101, 102, 103, 104, 105, 0],
    },
    index=["Bread", "Cakes", "Coffee", "Rolls", "Tea", "Total"],
)
shops = ["North", "Centre", "Harbour"]

# %%
# One Styler, drawn
# -----------------
# Format the numbers, highlight the best product of each shop, colour falls red,
# make the total bold and italic on grey, centre the change, and hide the "Tea" row
# and the "Code" column. The header cells and the row labels take their styles
# from ``map_index``.

styler = (
    sales.style.format("{:.1f}", subset=shops)
    .format("{:+.1f}%", subset=["Change"])
    .highlight_max(color="#c6efce", subset=pd.IndexSlice[sales.index[:-1], shops])
    .map(lambda v: "color: #c00000" if v < 0 else "", subset=["Change"])
    .set_properties(
        subset=pd.IndexSlice["Total", :],
        **{
            "font-weight": "bold",
            "font-style": "italic",
            "background-color": "#ebebeb",
        },
    )
    .set_properties(subset=["Change"], **{"text-align": "center"})
    .map_index(lambda v: "font-weight: bold; background-color: #e3eef8", axis=1)
    .map_index(lambda v: "text-align: left" + ("; font-weight: bold" * (v == "Total")))
    .hide(["Tea"])
    .hide(["Code"], axis="columns")
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(styler, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)

print("values of the North column:", [float(v) for v in t.loc[:, "North"].values])

_ = plt.tight_layout()

# %%
# Layers on a styled table
# ------------------------
# The styled cells are plain table cells: a selection's ``transform`` places any
# matplotlib artist on them. Here a rectangle outlines the "Coffee" row. A layer
# without a ``zorder`` sits above the fills and below the texts and cell edges, so
# the outline gets ``zorder=3`` to draw over the edges.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(styler, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
coffee = t.loc["Coffee", :]
outline = Rectangle(
    (0, 0), 1, 1, transform=coffee.transform, fill=False, lw=2.5, ec="#c00000"
)
outline.set_zorder(3)
ax.add_patch(outline)

_ = plt.tight_layout()

# %%
# What the table reads
# --------------------
# ``read_styler`` returns a ``StyledTable``: the data without hidden rows and
# columns, the style of each styled cell and the formatted texts. Cells count from 0
# in the shown data; the header row is row -1.

styled = mtl.read_styler(styler)
print(styled.data, end="\n\n")
# a header cell, a fall in "Change" and the total of "North"
for cell in [(-1, 0), (1, 3), (4, 0)]:
    print(cell, styled.cells[cell], repr(styled.texts.get(cell)))

# %%
# CSS that a table does not draw
# ------------------------------
# ``mtl.table`` and ``read_styler`` warn once per CSS property that a table does not
# draw, e.g. a font size or the gradient of ``Styler.bar``, and list it in
# ``left_out``. The table draws the rest.

bars = sales[shops].style.bar().set_properties(**{"font-size": "8pt"})
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    unread = mtl.read_styler(bars)
print("left out:", unread.left_out)
for warning in caught:
    print("warning: ", warning.message)
