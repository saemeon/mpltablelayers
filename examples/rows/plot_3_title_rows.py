"""
Title rows
==========

``t.titles`` selects the title rows, so ``Selection.set`` gives them a height, an
alignment and a padding. A ``RowStyle`` does the same with ``title_props``.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

index = pd.MultiIndex.from_tuples(
    [
        ("Fruit", "Apples"),
        ("Fruit", "Pears"),
        ("Fruit", "Plums"),
        ("Vegetables", "Carrots"),
        ("Vegetables", "Leeks"),
    ]
)
stock = pd.DataFrame(
    {"Mon": [120, 85, 40, 210, 64], "Tue": [96, 70, 52, 188, 71]}, index=index
)

# %%
# Height, alignment and padding with ``t.titles``
# -----------------------------------------------
# The title rows are 1.6 rows high, and each title sits at the bottom, flush
# left with less padding than the labels. ``height`` is a multiple of the default
# row height; ``pad`` is the horizontal padding, a fraction of the width of the
# first column.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    stock,
    ax=ax,
    header=mtl.booktabs,
    rows=mtl.title_rows,
    fontsize=11,
    bbox=(0, 0, 1, 1),
)
t.titles.set(height=1.6, ha="left", va="bottom", pad=0.02, color="#4a7ab5")

_ = plt.tight_layout()

# %%
# The same in a row style
# -----------------------
# ``title_props`` takes the keys of ``Selection.set``. Here the titles sit at the
# top of a shaded row and keep the default padding.

style = mtl.RowStyle(
    mode="titles",
    title_props={
        "fontweight": "bold",
        "facecolor": "#e3eef8",
        "height": 1.4,
        "va": "top",
    },
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    stock,
    ax=ax,
    header=mtl.booktabs,
    rows=style,
    fontsize=11,
    bbox=(0, 0, 1, 1),
)

_ = plt.tight_layout()
