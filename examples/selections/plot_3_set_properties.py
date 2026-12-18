"""
Cell properties with set
========================

``Selection.set`` sets the properties of the selected cells, their texts and their rows.

Its keys are matplotlib's: cell keys (``facecolor``, ``linewidth``,
``visible_edges``, ``pad``) go to the cells, text keys (``color``, ``fontweight``,
``ha``, ``va``, ``visible``) go to their texts, and ``height`` sets whole rows, as a
multiple of the default row height. ``visible=False`` hides texts and keeps the
cells. A text that spans several cells, such as a header label over its columns or a
title row, counts as the text of each cell it covers.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

columns = pd.MultiIndex.from_product([["2025", "2026"], ["H1", "H2"]])
df = pd.DataFrame(
    [[12, 14, 15, 17], [8, 9, 9, 11], [5, 6, 7, 6], [25, 29, 31, 34]],
    index=["Tea", "Coffee", "Cocoa", "Total"],
    columns=columns,
)

# %%
# Header, total row and edges
# ---------------------------
# The header rows get 1.4 times the row height, with their texts at the bottom.
# The year labels span two columns each; ``set`` on the top header row reaches them.
# The total row gets a fill, bold texts and one thicker edge on top.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(df, ax=ax, header=mtl.booktabs, fontsize=11, bbox=(0, 0, 1, 1))

t.cells[0:2, :].set(height=1.4, va="bottom")
t.cells[0, :].set(color="#4a7ab5", fontweight="bold")
t.rows["Total"].set(
    facecolor="#e3eef8", fontweight="bold", visible_edges="T", linewidth=1.2
)

_ = plt.tight_layout()

# %%
# Title rows
# ----------
# The title rows of a row style are inserted rows: select them by their drawn
# positions. Here they are taller, with their texts at the bottom, so that each
# group starts with some space above its title.

index = pd.MultiIndex.from_tuples(
    [("Hot", "Tea"), ("Hot", "Coffee"), ("Cold", "Juice"), ("Cold", "Soda")]
)
drinks = pd.DataFrame(df.iloc[:4].to_numpy(), index=index, columns=columns)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    drinks,
    ax=ax,
    header=mtl.booktabs,
    rows=mtl.title_rows,
    fontsize=11,
    bbox=(0, 0, 1, 1),
)

titles = t.cells[t.spec.title_rows(), :]
titles.set(height=1.6, va="bottom", color="#c0504d")

_ = plt.tight_layout()
