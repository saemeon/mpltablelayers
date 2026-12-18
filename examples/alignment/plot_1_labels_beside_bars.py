"""
A label table beside horizontal bars
====================================

``align_beside`` puts each data row of a table next to its bar: the row centres are
the bar positions of ``ax.barh``, in the units of the y axis.

The chart shows the made-up points of six teams in a league; the table to the left
of it gives each team's games, wins and losses. The team names are the row labels
of the table and the categories of the bars, so both use the same order.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

league = pd.DataFrame(
    {
        "Played": [20, 20, 20, 20, 20, 20],
        "Won": [14, 12, 11, 9, 6, 4],
        "Lost": [3, 5, 6, 8, 11, 13],
        "Points": [45, 39, 36, 30, 21, 15],
    },
    index=["Harbour", "Rovers", "Mill Lane", "Castle", "Old Town", "Riverside"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.barh(league.index, league["Points"], height=0.6, color="#4a7ab5")
ax.invert_yaxis()  # first team on top, as in the table
ax.tick_params(labelleft=False, left=False)
ax.set_xlabel("Points")
ax.spines[["top", "right"]].set_visible(False)

table_data = league[["Played", "Won", "Lost"]]
t = mtl.table(table_data, ax=ax, fontsize=10, cellLoc="center", edges="open")
t.header[0].rule("below")
t.artist.auto_set_column_width(range(4))
mtl.align_beside(t, ax, row_centers=table_data.index, pad=4)

_ = plt.tight_layout()
