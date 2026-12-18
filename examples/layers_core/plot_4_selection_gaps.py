"""
One layer per cell when a selection has gaps
============================================

A selection's ``transform`` is the box around all its cells. A column picked with
``iloc`` skips the title rows, but one ``shade`` over it also covers them (left).
``map_cells`` makes one layer per drawn cell, so the title rows stay clear
(right).
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

index = pd.MultiIndex.from_tuples(
    [
        ("Fiction", "Novels"),
        ("Fiction", "Comics"),
        ("Fiction", "Poetry"),
        ("Non-fiction", "History"),
        ("Non-fiction", "Science"),
        ("Non-fiction", "Travel"),
    ]
)
loans = pd.DataFrame(
    {"March": [412, 158, 37, 96, 121, 64], "April": [398, 171, 45, 88, 134, 79]},
    index=index,
)

fig, (left, right) = plt.subplots(1, 2, figsize=(7.5, 5))
for ax, title in (
    (left, "column.shade()"),
    (right, "mtl.map_cells(mtl.shade, column)"),
):
    ax.axis("off")
    ax.set_title(title, fontsize=10, family="monospace")
    t = mtl.table(loans, ax=ax, bbox=(0, 0, 1, 1), fontsize=10)
    t.artist.auto_set_font_size(False)
    column = t.iloc[:, 1]  # April: body rows only, the title rows lie between
    if ax is left:
        column.shade(facecolor="#dde8f5")
    else:
        mtl.map_cells(mtl.shade, column, facecolor="#dde8f5")

_ = plt.tight_layout()
