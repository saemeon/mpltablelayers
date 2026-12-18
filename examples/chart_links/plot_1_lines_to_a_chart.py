"""
Lines from cells to a chart
===========================

``add_connection`` draws a line from a point of the cells to a data point of another
axes. The line is a ``ConnectionPatch``: it follows the table and the chart when
the figure changes size or the axis limits change.

The chart shows the made-up monthly visitors of a museum in two years; the table
to its left lists the busiest and the quietest month of each year. A line runs
from each row to its point on the chart, and a swatch before each row label gives
the year's colour.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]  # fmt: skip
visitors = pd.DataFrame(
    {
        "2025": [2.4, 2.9, 3.8, 4.6, 5.2, 6.8, 8.1, 8.6, 6.0, 4.4, 3.1, 3.5],
        "2026": [2.8, 3.1, 4.2, 5.4, 6.1, 7.4, 9.3, 8.8, 6.6, 4.9, 3.0, 4.0],
    },
    index=months,
)
colors = {"2025": "#4a7ab5", "2026": "#c0504d"}

rows = {}
for year in visitors:
    rows[f"Peak {year}"] = (year, visitors[year].idxmax())
for year in visitors:
    rows[f"Low {year}"] = (year, visitors[year].idxmin())
summary = pd.DataFrame(
    {
        "Month": [month for _, month in rows.values()],
        "Visitors (k)": [visitors.at[m, y] for y, m in rows.values()],
    },
    index=list(rows),
)

fig, (ax_table, chart) = plt.subplots(
    1, 2, figsize=(6, 4.2), gridspec_kw={"width_ratios": [1, 1.4]}
)
lines = {}
for year, color in colors.items():
    (lines[year],) = chart.plot(range(12), visitors[year], color=color, linewidth=1.5)
chart.set_xticks(range(0, 12, 2), months[::2])
chart.set_ylim(0, 10)
chart.set_title("Visitors (thousands)", loc="left", fontsize=10)
chart.spines[["top", "right"]].set_visible(False)

ax_table.axis("off")
t = mtl.table(
    summary,
    ax=ax_table,
    bbox=(0.05, 0.3, 0.95, 0.45),
    fontsize=10,
    cellLoc="center",
    edges="open",
    formats={"Visitors (k)": "{:.1f}"},
)
_ = t.header[0].rule("below")
t.artist.auto_set_column_width(range(3))

# One line per row: xy=(1, 0.5) is the middle of the right edge of the row's
# last cell; the end point is in data coordinates of the chart.

for label, (year, month) in rows.items():
    point = (months.index(month), visitors.at[month, year])
    _ = t.loc[label, "Visitors (k)"].add_connection(
        point, chart, xy=(1, 0.5), color=colors[year], linewidth=0.6
    )
    chart.plot(*point, "o", color=colors[year], markersize=4)

key = [lines[year] for year, _ in rows.values()]
_ = t.labels[:].add_color_key(key, kind="patch", size=6, pad=2)

_ = plt.tight_layout()
