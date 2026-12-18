"""
Row heights and column widths
=============================

Sizes are in em of the table's font size and are laid out at each draw.

The label column fits its texts and the data columns share the rest of the
width. A label or a cell text with a line break makes its row taller. With
``bbox``, the rows stretch to fill the box and keep their ratios.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

rain = pd.DataFrame(
    {
        "Jan": [62, 48, 71, 39, 58, 66],
        "Feb": [48, 39, 55, 31, 44, 52],
        "Mar": [55, 41, 60, 36, 50, 57],
        "Apr": [71, 52, 66, 45, 61, 70],
    },
    index=[
        "Hillford",
        "Lakeside\n(new gauge)",
        "Northgate",
        "Saltmarsh",
        "Westbrook",
        "Oakridge",
    ],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    rain, ax=ax, header=mtl.booktabs, rows=mtl.indented_rows, fontsize=11,
    bbox=(0, 0, 1, 1),
)  # fmt: skip

_ = plt.tight_layout()

# %%
# Fixed sizes
# -----------
# Without ``bbox``, rows keep their height in points when the figure or the axes
# changes size: 1.2 em, or the multiple of that set with ``set(height=...)``.
# ``label_width`` fixes the width of the label column, in em; ``set(width=...)``
# fixes the width of any selected column. The other columns share what is left.

fig, ax = plt.subplots(figsize=(6, 2.6))
ax.axis("off")
t = mtl.table(
    rain, ax=ax, header=mtl.booktabs, rows=mtl.indented_rows, fontsize=11,
    loc="center", label_width=10,
)  # fmt: skip
_ = t.cells[:, :].set(height=1.4)
_ = t.loc[:, "Apr"].set(width=4, facecolor="#e3eef8")

_ = plt.tight_layout()
