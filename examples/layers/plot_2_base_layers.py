"""
Base layers: text, axes and links
=================================

``TextLayer`` writes at a point of a selection, offset in points. ``AxesLayer``
covers a selection with a plain axes to draw into. ``LinkLayer`` connects a cell
to a point in another axes, here the bar of the chart.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

league = pd.DataFrame(
    {"Won": [9, 7, 6, 4], "Lost": [2, 4, 5, 7], "Points": [27, 21, 18, 12], "Form": ""},
    index=["Lions", "Hawks", "Otters", "Bears"],
)
form = {
    "Lions": [3, 3, 1, 3, 3],
    "Hawks": [0, 3, 3, 1, 3],
    "Otters": [3, 0, 1, 3, 0],
    "Bears": [0, 0, 3, 0, 1],
}

fig, (ax, chart) = plt.subplots(1, 2, figsize=(6, 4.2), width_ratios=(3, 2))
ax.axis("off")
t = mtl.table(league, ax=ax, bbox=(0, 0.05, 1, 0.9), fontsize=10)

# A small mark in the corner of a cell, as a footnote mark.
mtl.TextLayer(
    t.loc["Otters", "Points"],
    "a",
    (1, 1),
    offset=(-3, -3),
    ha="right",
    va="top",
    fontsize=8,
    color="C3",
)

# One axes per row in the "Form" column: points of the last five games.
for team, points in form.items():
    layer = mtl.AxesLayer(t.loc[team, "Form"], pad=(-6, -5))
    layer.ax.plot(points, marker="o", ms=3)
    layer.ax.set_ylim(-0.5, 3.5)
    layer.ax.axis("off")

# The chart, and a connector from a cell to its bar.
chart.barh(league.index, league["Points"], color="0.75")
chart.invert_yaxis()
chart.spines[["top", "right"]].set_visible(False)
chart.set_title("Points", fontsize=11)
_ = mtl.LinkLayer(
    t.loc["Lions", "Points"],
    (1, 0.5),
    to=(league.loc["Lions", "Points"], 0),
    to_coords=chart.transData,
    arrowstyle="->",
    color="C3",
)

_ = plt.tight_layout()
