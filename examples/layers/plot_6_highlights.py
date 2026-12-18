"""
Highlight the largest, the smallest and the missing values
==========================================================

``highlight_max``, ``highlight_min``, ``highlight_between`` and
``highlight_null`` shade the cells whose value meets a condition, as the methods
of the same name of pandas' ``Styler``. ``axis=0`` compares within each column,
``axis=1`` within each row and ``axis=None`` over the whole selection; all cells
that tie are shaded. Each is one patch layer per cell.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

weather = pd.DataFrame(
    {
        "Jan": [3.1, -1.4, 8.2, 11.5, 0.6],
        "Apr": [11.8, 9.6, 15.4, 15.4, 10.2],
        "Jul": [22.4, 20.9, 24.7, 22.4, None],
        "Oct": [12.6, 9.8, 17.3, 18.0, 10.9],
    },
    index=["Lyon", "Vienna", "Seville", "Lisbon", "Oslo"],
)
digits = dict.fromkeys(weather.columns, "{:.1f}")

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(weather, ax=ax, bbox=(0, 0, 1, 1), fontsize=11, formats=digits)
_ = t.loc[:, :].highlight_max(axis=0, facecolor="#f6d6d5")
_ = t.loc[:, :].highlight_min(axis=0, facecolor="#e3eef8")
# a negative pad draws the dashed line inside the cell, apart from its border
_ = t.loc[:, :].highlight_null(
    edgecolor="0.4", fill=False, linewidth=1.5, linestyle="--", pad=-3
)

_ = plt.tight_layout()

# %%
# Per row, and a range
# --------------------
# Above, Seville and Lisbon tie for the warmest April, so both cells are shaded.
# Here ``axis=1`` finds the warmest month of each city. ``highlight_between``
# with ``left`` and ``right`` marks a range; keyword arguments go to the patch,
# so ``edgecolor`` and ``fill=False`` draw an outline instead of a fill.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
u = mtl.table(weather, ax=ax, bbox=(0, 0, 1, 1), fontsize=11, formats=digits)
_ = u.loc[:, :].highlight_max(axis=1, facecolor="#f6d6d5")
_ = u.loc[:, :].highlight_between(
    left=10, right=15, edgecolor="#4a7ab5", fill=False, linewidth=1.5
)

_ = plt.tight_layout()
