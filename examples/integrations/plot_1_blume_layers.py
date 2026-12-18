"""
Layers on a blume table
=======================

``mtl.table(..., backend="blume")`` draws the table with blume's ``Table``, a
fork of matplotlib's. Selections, styles and every layer work as on a matplotlib
table; blume keeps its own text padding.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

weather = pd.DataFrame(
    {
        "Jan": [2, 5, -1, 8],
        "Apr": [11, 13, 9, 15],
        "Jul": [24, 22, 21, 27],
        "Oct": [12, 14, 10, 17],
    },
    index=["Northport", "Easton", "Hillside", "Southbay"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    weather,
    ax=ax,
    bbox=(0, 0.12, 1, 0.82),
    header=mtl.booktabs,
    backend="blume",
    fontsize=11,
)

# Heat colours under the texts, an ellipse around the warmest value, a rule
# under one row and a note below.
t.loc[:, :].heat(cmap="coolwarm", alpha=0.6)
t.loc["Southbay", "Jul"].add_patch("ellipse", pad=1, edgecolor="black", linewidth=1.2)
t.cells[3, :].rule("below", trim=4, linewidth=0.6)
t.add_note("Mean temperature in °C, made-up cities.", pad=6)

_ = plt.tight_layout()
