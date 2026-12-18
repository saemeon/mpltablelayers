"""
Heat colouring, and the same from a base layer
==============================================

``heat`` fills each cell by its value through a colormap; its ``mappable`` gives a
colour bar. The second figure builds the same with ``map_cells`` and
``PatchLayer``: one rectangle per cell, its ``facecolor`` a function of the
cell's value.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import TwoSlopeNorm

import mpltablelayers as mtl

weather = pd.DataFrame(
    {
        "Jan": [-1.2, 3.4, 8.1, -6.5, 12.0],
        "Apr": [9.8, 11.2, 14.6, 4.1, 17.3],
        "Jul": [19.5, 18.0, 24.9, 16.2, 26.4],
        "Oct": [10.1, 12.7, 17.2, 3.9, 20.8],
    },
    index=["Northvale", "Bayside", "Sunford", "Highmoor", "Southport"],
)
norm = TwoSlopeNorm(0, vmin=-10, vmax=30)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(weather, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
t.artist.auto_set_font_size(False)  # keep 11 pt; matplotlib shrinks long labels
heat = t.loc[:, :].heat(cmap="RdBu_r", norm=norm)
fig.colorbar(heat.mappable, ax=ax, label="Mean temperature (°C)", shrink=0.9)

_ = plt.tight_layout()

# %%
# The same from the base layer
# ----------------------------
# ``map_cells`` calls ``PatchLayer`` once per cell and passes the cell's value to
# each parameter that is a function.

cmap = plt.get_cmap("RdBu_r")
fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
u = mtl.table(weather, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
u.artist.auto_set_font_size(False)
_ = mtl.map_cells(mtl.PatchLayer, u.loc[:, :], facecolor=lambda v: cmap(norm(v)))

_ = plt.tight_layout()
