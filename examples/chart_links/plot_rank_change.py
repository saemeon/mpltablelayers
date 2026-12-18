"""
Rank change between two tables
==============================

``add_connection`` draws a line from a row of one table to a row of a second
table. The end point is a data point of an axes: ``add_column_axes`` over the
row labels of the second table maps ``y = i`` to its i-th row, so the line ends
on the row of the same product.

The tables rank the made-up sales of a market stall in two years. Lines of the
products that rose are blue, of those that fell red.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

sales = pd.DataFrame(
    {
        "2025": [410, 380, 295, 260, 240, 180, 150],
        "2026": [395, 300, 340, 205, 290, 220, 140],
    },
    index=["Apples", "Pears", "Plums", "Cherries", "Berries", "Quinces", "Figs"],
)
ranked = {year: sales[year].sort_values(ascending=False) for year in sales}

fig, (ax_left, ax_right) = plt.subplots(1, 2, figsize=(6, 4.2))
tables = {}
boxes = {"2025": (0, 0, 0.8, 1), "2026": (0.25, 0, 0.75, 1)}
for ax, year in zip((ax_left, ax_right), sales, strict=True):
    ax.axis("off")
    frame = ranked[year].to_frame("Sold (kg)")
    tables[year] = mtl.table(frame, ax=ax, bbox=boxes[year], fontsize=11, edges="open")
    _ = tables[year].header[0].rule("below")
    ax.set_title(year, fontsize=11, fontweight="bold")
left, right = tables["2025"], tables["2026"]
_ = right.labels[:].set(ha="left")

# An axes over the row labels of the 2026 table: y = i is its i-th row. Its
# x axis is free; x = 0 is the left edge of the labels, which are left-aligned so
# that each line ends at its product.

target = right.labels[:].add_column_axes()
target.set_xlim(0, 1)

order_2026 = list(ranked["2026"].index)
for rank_2025, product in enumerate(ranked["2025"].index):
    rank_2026 = order_2026.index(product)
    color = "#4a7ab5" if rank_2026 < rank_2025 else "#c0504d"
    if rank_2026 == rank_2025:
        color = "0.6"
    _ = left.loc[product, :].add_connection(
        (0, rank_2026), target, xy=(1, 0.5), color=color, linewidth=1.2
    )

_ = plt.tight_layout()
