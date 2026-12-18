"""
A layer of your own from a plain artist
=======================================

Any matplotlib artist placed with ``selection.transform`` rides on the cells. Here
a ``Polygon`` marks the top-right corner of a reading out of range, as a
spreadsheet marks a comment. ``map_cells`` places the mark on each cell, with a
colour from the cell's value.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Polygon

import mpltablelayers as mtl

rng = np.random.default_rng(7)
readings = pd.DataFrame(
    rng.normal(7.0, 0.4, size=(6, 4)).round(1),
    index=[f"Sample {i}" for i in range(1, 7)],
    columns=["pH run 1", "pH run 2", "pH run 3", "pH run 4"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(readings, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)

# Plain matplotlib: one triangle in the top-right corner of one cell.
cell = t.loc["Sample 1", "pH run 1"]
ax.add_patch(
    Polygon([(0.85, 1), (1, 1), (1, 0.7)], transform=cell.transform, color="0.5")
)


# The same as a layer, placed on every cell by map_cells.
def corner_mark(selection, color):
    mark = Polygon([(0.85, 1), (1, 1), (1, 0.7)], color=color)
    return mtl.PatchLayer(selection, mark)


def out_of_range(value):
    return "C3" if abs(value - 7.0) > 0.5 else "none"


_ = mtl.map_cells(corner_mark, t.loc[:, :], color=out_of_range)

_ = plt.tight_layout()
