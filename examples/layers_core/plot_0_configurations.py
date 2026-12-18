"""
Shade, span, outlines, rules and notes
======================================

Each method of a selection puts one layer on its cells: ``shade`` fills them,
``span`` draws one cell over them, ``add_patch`` outlines them, ``rule`` draws a
line along one edge and ``annotate`` points at them. ``Table.add_note`` writes
below the table.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

sales = pd.DataFrame(
    {
        "Q1": [120, 85, 64, 210, 479],
        "Q2": [135, 92, 58, 198, 483],
        "Q3": [128, 110, 71, 225, 534],
        "Q4": [160, 131, 90, 260, 641],
    },
    index=["Bread", "Cheese", "Coffee", "Fruit", "Total"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(sales, ax=ax, bbox=(0, 0.12, 0.86, 0.86), edges="open", fontsize=11)

# A shade on one row, label included: above the cell fills, below the texts.
t.cells[2, :].shade(facecolor="#fde8d8")

# One cell over the header of two columns.
t.header[0, "Q1":"Q2"].span("First half", fontweight="bold")

# Outlines: a box, a rounded box, an ellipse and a circle.
t.loc["Bread":"Cheese", "Q3"].add_patch("box", pad=2, edgecolor="C0")
t.loc["Coffee", "Q1":"Q2"].add_patch("round", pad=1, edgecolor="C2")
t.loc["Fruit", "Q4"].add_patch("ellipse", pad=3, edgecolor="C3", lw=1.5)
t.loc["Coffee", "Q4"].add_patch("circle", edgecolor="C4", lw=1.5)

# Rules: under the header (above the span, which draws over the table), and
# above the total, trimmed at its ends.
t.cells[0, :].rule("below", linewidth=1.2, zorder=3)
t.loc["Total", :].rule("above", trim=4)

# A callout with matplotlib's annotate signature, and a note below the table.
t.loc["Fruit", "Q4"].annotate(
    "record",
    xy=(1, 0.5),
    xytext=(16, 0),
    textcoords="offset points",
    va="center",
    color="C3",
    arrowprops={"arrowstyle": "->", "color": "C3"},
)
t.add_note("Units sold per quarter in a made-up shop.", pad=6)

_ = plt.tight_layout()
