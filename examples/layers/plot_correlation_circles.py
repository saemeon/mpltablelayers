"""
Correlation matrix with circles
===============================

``map_cells`` draws a ``Circle`` in each cell of a correlation matrix, its area
by the size of the correlation and its colour by the sign. The numbers stay
readable above the circles.

The made-up readings of soil samples come from a seeded random generator.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Circle

import mpltablelayers as mtl

rng = np.random.default_rng(3)
n = 60
moisture = rng.normal(30, 6, n)
nitrogen = rng.normal(20, 4, n)
readings = pd.DataFrame(
    {
        "Moisture": moisture,
        "Nitrogen": nitrogen,
        "pH": 7.4 - 0.04 * nitrogen + rng.normal(0, 0.15, n),
        "Temp": 24 - 0.3 * moisture + rng.normal(0, 1.5, n),
        "Light": 70 - 0.9 * moisture + rng.normal(0, 6, n),
        "Yield": 0.6 * moisture + 0.9 * nitrogen + rng.normal(0, 4, n),
    }
)
corr = readings.corr()

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    corr,
    ax=ax,
    bbox=(0, 0, 1, 1),
    fontsize=10,
    cellLoc="center",
    edges="open",
    formats=dict.fromkeys(corr, "{:.2f}"),
)
_ = t.header[0].rule("below")


# One circle per cell. ``square=True`` makes the box the square around the cell,
# so the circle stays round; a radius of 0.3 keeps the largest circle inside the
# cell, which is wider than high.
def circle(selection, value, facecolor):
    patch = Circle((0.5, 0.5), 0.3 * np.sqrt(value))
    return mtl.PatchLayer(
        selection, patch, square=True, facecolor=facecolor, alpha=0.45
    )


def sign_color(value):
    return "#4a7ab5" if value > 0 else "#c0504d"


_ = mtl.map_cells(circle, t.loc[:, :], value=abs, facecolor=sign_color)

_ = plt.tight_layout()
