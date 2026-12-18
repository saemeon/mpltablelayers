"""
Data bars, icon sets and delta arrows
=====================================

``data_bars`` draws a bar inside each cell, its length by the cell's value, on one
scale for the whole selection. ``add_icons`` picks an icon per cell by
thresholds, and ``delta_arrows`` draws ▲ or ▼ by the sign of a change. Each is a
configuration of the base layers, one layer per cell, so the marks follow the
cells.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

league = pd.DataFrame(
    {
        "Points": [41, 37, 33, 30, 26, 21, 17],
        "Goal diff": [18, 11, 6, 0, -4, -12, -19],
        "Win %": [62.5, 56.3, 50.0, 43.8, 37.5, 31.3, 18.8],
        "Change": [1, -1, 2, 0, -2, 1, -1],
    },
    index=["Rovers", "Albion", "Harbour", "United", "Athletic", "Wanderers", "Town"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(league, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
_ = t.loc[:, "Points"].data_bars(color="#e3eef8")
_ = t.loc[:, "Goal diff"].data_bars()
_ = t.loc[:, "Win %"].add_icons(
    [35, 50], ["●", "●", "●"], colors=["#c0504d", "0.75", "#4a7ab5"]
)
_ = t.loc[:, "Change"].delta_arrows()

_ = plt.tight_layout()

# %%
# Negative values and a fixed scale
# ---------------------------------
# A selection over several columns shares one scale. With values on both sides
# of 0, each bar starts at a zero line; ``vmin`` and ``vmax`` fix the scale, so
# two tables compare. Missing values get no bar.

readings = pd.DataFrame(
    {
        "Mon": [2.4, -1.1, 0.6, None, -2.8],
        "Tue": [1.8, -0.4, 1.9, 0.3, -1.5],
        "Wed": [3.1, 0.7, -0.9, 1.2, -0.6],
        "Thu": [2.2, 1.5, -1.8, 2.6, 0.4],
    },
    index=["Lab A", "Lab B", "Lab C", "Lab D", "Lab E"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
u = mtl.table(readings, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
_ = u.loc[:, :].data_bars(vmin=-3, vmax=3, color="#a9c0dd")

_ = plt.tight_layout()
