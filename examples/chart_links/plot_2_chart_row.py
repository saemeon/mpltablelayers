"""
A chart row under the table
===========================

An empty row at the end of the data is drawn below the last row, so it can hold
a chart: ``add_row_axes`` on that row puts ``x = i`` on the centre of the i-th
month, and each bar stands under its column.

The table lists the made-up bike rentals of four stations per month. The key
``"_chart"`` has no values and starts with "_", so it is not drawn as a label: the
row is an empty row. Its bars show the total of each month.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

rentals = pd.DataFrame(
    {
        "Jan": [112, 84, 61, 45],
        "Feb": [128, 90, 66, 52],
        "Mar": [176, 131, 98, 70],
        "Apr": [231, 172, 140, 96],
        "May": [289, 214, 181, 127],
        "Jun": [342, 251, 207, 149],
    },
    index=["Harbour", "Station", "Park", "Campus"],
)
# an empty row at the end: no drawn label ("_" ...) and no values
drawn = rentals.reindex([*rentals.index, "_chart"])

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    drawn,
    ax=ax,
    bbox=(0, 0, 1, 1),
    fontsize=11,
    cellLoc="center",
    edges="open",
)
_ = t.header[0].rule("below")
_ = t.rows["Campus"].rule("below", linewidth=0.5, color="0.6")

# The chart row keeps its key: ``t.loc["_chart"]`` selects its month cells,
# without the label column, and ``t.labels["_chart"]`` its label cell.
# ``height=3`` makes it three rows high.

chart_row = t.loc["_chart"]
chart_row.set(height=3)
bars = chart_row.add_row_axes(pad=(-4, -6))
totals = rentals.sum()
bars.bar(range(6), totals, width=0.6, color="0.75")
bars.set_ylim(0, 1.25 * totals.max())
for i, total in enumerate(totals):
    bars.text(i, total, f"{total}", ha="center", va="bottom", fontsize=9)
_ = t.labels["_chart"].set(text="Total", va="top")

_ = plt.tight_layout()
