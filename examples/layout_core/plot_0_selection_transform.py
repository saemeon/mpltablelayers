"""
Plain matplotlib artists on cells
=================================

A selection's ``transform`` places any matplotlib artist on table cells.

Here a ``Rectangle`` shades the values of a row, a ``Line2D`` underlines the header, an
``Ellipse`` circles a cell, ``ax.annotate`` labels a header cell and a
``ConnectionPatch`` links a cell to its bar in a chart. The table draws the cell
fills behind its texts, so the shade sits between fill and text.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import ConnectionPatch, Ellipse, Rectangle

import mpltablelayers as mtl

df = pd.DataFrame(
    {"2024": [2.1, 3.4, 1.2, 4.0], "2025": [2.6, 3.1, 1.8, 4.4]},
    index=["Goods", "Services", "Energy", "Rents"],
)

fig, (ax, chart) = plt.subplots(1, 2, figsize=(10, 6), width_ratios=(3, 2))
ax.axis("off")
t = mtl.table(df, ax=ax, loc="center", fontsize=11)
t.artist.scale(1, 2)

# A shade on one row: a patch without a zorder sits above the cell fills
# and below the cell texts.
row = t.loc["Services", :]
ax.add_patch(Rectangle((0, 0), 1, 1, transform=row.transform, color="#fde8d8"))

# A rule under the header, along the bottom edge of the header cells.
header = t.header[0, :]
ax.add_line(Line2D([0, 1], [0, 0], transform=header.transform, color="k", lw=2))

# An ellipse a little larger than its cell.
cell = t.loc["Rents", "2025"]
ax.add_patch(
    Ellipse((0.5, 0.5), 1.2, 1.4, transform=cell.transform, fill=False, color="C3")
)

# A note above a header cell, in points from its top edge.
ax.annotate(
    "forecast",
    xy=(0.5, 1),
    xycoords=t.header[0, "2025"].transform,
    xytext=(0, 20),
    textcoords="offset points",
    ha="center",
    color="C0",
    arrowprops={"arrowstyle": "->", "color": "C0"},
)

# The bar chart, and a connector from the cell to its bar.
chart.barh(df.index, df["2025"], color="0.7")
chart.invert_yaxis()
chart.set_title("2025")
fig.add_artist(
    ConnectionPatch(
        xyA=(1, 0.5),
        coordsA=cell.transform,
        xyB=(df.loc["Rents", "2025"], df.index.get_loc("Rents")),
        coordsB=chart.transData,
        color="C3",
        arrowstyle="->",
    )
)

_ = plt.tight_layout()
