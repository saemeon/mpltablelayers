"""
Small multiples
===============

``mtl.table`` draws in any axes, so a grid of ``plt.subplots`` holds one small
table per panel. ``heat`` with one shared ``Normalize`` colours every table on
the same scale, so a colour means the same temperature in each city.

Each table gives the made-up mean temperature of a city by season and year.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import Normalize

import mpltablelayers as mtl

seasons = ["Win", "Spr", "Sum", "Aut"]
years = ["2024", "2025", "2026"]
cities = {
    "Northport": [[1, 9, 18, 10], [2, 10, 19, 10], [2, 11, 20, 11]],
    "Eastvale": [[4, 12, 22, 13], [5, 13, 24, 13], [5, 13, 23, 14]],
    "Southbay": [[11, 17, 27, 19], [12, 18, 28, 19], [12, 19, 29, 20]],
    "Westmoor": [[-3, 7, 16, 7], [-2, 8, 17, 8], [-1, 8, 18, 9]],
}
norm = Normalize(vmin=-20, vmax=45)  # wide, so the text stays readable

fig, axes = plt.subplots(2, 2, figsize=(6, 4.2))
for ax, (city, rows) in zip(axes.flat, cities.items(), strict=True):
    ax.axis("off")
    frame = pd.DataFrame(rows, index=years, columns=seasons)
    t = mtl.table(
        frame, ax=ax, bbox=(0, 0, 1, 1), fontsize=10, cellLoc="center", edges="open"
    )
    _ = t.loc[:, :].heat("RdBu_r", norm=norm)
    ax.set_title(city, loc="left", fontsize=10, fontweight="bold")

_ = plt.tight_layout()
