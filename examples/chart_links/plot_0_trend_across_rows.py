"""
Lines and bars on the cell centres
==================================

``add_row_axes`` maps ``x = i`` to the centre of the i-th column, so a line
through ``range(n)`` passes over the cells of each month; ``add_column_axes``
maps ``y = i`` to the i-th row, so each bar sits in its row.

The made-up sales of three shops fill the table. A row "Trend" without values
holds the line chart of the three shops, and an empty column (``empty_cols``)
holds a bar of each shop's total. Swatches before the row
labels match the line colours.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

sales = pd.DataFrame(
    {
        "Jan": [42, 35, 28],
        "Feb": [45, 33, 30],
        "Mar": [51, 36, 29],
        "Apr": [48, 41, 34],
        "May": [56, 44, 33],
        "Jun": [61, 43, 38],
    },
    index=["North", "Centre", "South"],
)
colors = ["#4a7ab5", "#c0504d", "0.45"]
# a row without values for the chart
drawn = pd.concat([sales, pd.DataFrame(index=["Trend"], columns=sales.columns)])

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    drawn,
    ax=ax,
    bbox=(0.04, 0, 0.96, 1),
    fontsize=11,
    cellLoc="center",
    edges="open",
    empty_cols=[6],
    formats={col: lambda v: "" if pd.isna(v) else f"{v:.0f}" for col in sales},
)
_ = t.cells[0, 7].span("Total")
_ = t.header[0].rule("below")
_ = t.rows["Trend"].rule("above", linewidth=0.5, color="0.6")
# the chart row is three rows high, the column of totals two columns wide
for (row, col), cell in t.artist.get_celld().items():
    if row == 4:
        cell.set_height(3 * cell.get_height())
    if col == 7:
        cell.set_width(2 * cell.get_width())

# A line through the months: the axes covers the six month cells of the row
# "Trend"; x = 0 is the centre of "Jan", x = 5 the centre of "Jun".

trend = t.loc["Trend", :].add_row_axes(pad=(0, -6))
for shop, color in zip(sales.index, colors, strict=True):
    trend.plot(range(6), sales.loc[shop], color=color, marker="o", markersize=3)
trend.set_axis_off()

# Bars in their rows: the axes covers the body rows of the empty column; y = 0
# is the first shop.

totals = t.cells[1:4, 7].add_column_axes(pad=(-6, 0))
bars = totals.barh(range(3), sales.sum(axis=1), height=0.6, color=colors)
totals.set_xlim(0, 380)
totals.set_axis_off()
for i, value in enumerate(sales.sum(axis=1)):
    totals.text(value + 5, i, f"{value}", va="center", fontsize=10)

# A colour key: one swatch per row label, in the colour of its line.

_ = t.labels[sales.index.tolist()].add_color_key(
    trend.get_lines(), kind="patch", size=7
)

_ = plt.tight_layout()
