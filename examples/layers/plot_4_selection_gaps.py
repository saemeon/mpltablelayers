"""
One shape per cell across title rows
====================================

A selection's ``transform`` is the box around all its cells. A column picked with
``iloc`` skips the title rows, but title and empty rows do not split a block of
cells, so one ``shade`` over it also covers them (left). ``per="cell"`` draws one
shape per drawn cell, so the title rows stay clear (right); ``map_cells`` does the
same for any layer.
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

fig, (left, right) = plt.subplots(1, 2, figsize=(7, 4.8))
for ax, title in (
    (left, "column.shade()"),
    (right, 'column.shade(per="cell")'),
):
    ax.axis("off")
    ax.set_title(title, fontsize=10, family="monospace")
    t = mtl.table(loans, ax=ax, bbox=(0, 0, 1, 1), fontsize=10)
    column = t.iloc[:, 1]  # April: body rows only, the title rows lie between
    if ax is left:
        column.shade(facecolor="#e3eef8")
    else:
        column.shade(facecolor="#e3eef8", per="cell")

_ = plt.tight_layout()
