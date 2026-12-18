"""
Sparklines in a column
======================

``t.plot`` draws a sparkline in each cell of a column whose values are sequences.
The axes share their scale, so the lines compare across rows; ``sharey=False``
gives each line its own scale.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mpltablelayers as mtl

rng = np.random.default_rng(7)
cities = ["Northvale", "Bayside", "Sunford", "Highmoor", "Southport"]
base = np.array([9.0, 11.5, 15.0, 5.5, 17.0])
season = 8 * np.sin(np.linspace(-np.pi / 2, 3 * np.pi / 2, 12))
monthly = base[:, None] + season + rng.normal(0, 1, (5, 12))
weather = pd.DataFrame(
    {
        "Mean (°C)": monthly.mean(axis=1).round(1),
        "Max (°C)": monthly.max(axis=1).round(1),
        "Year": list(monthly),
    },
    index=cities,
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(weather, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
t.artist.auto_set_font_size(False)
_ = t.plot("Year", mtl.cell_sparkline, pad=(-6, -4), color="#c0504d")

_ = plt.tight_layout()

# %%
# Each line on its own scale
# --------------------------
# With ``sharey=False`` each line fills its cell: the shape of the year shows,
# the level does not.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
u = mtl.table(weather, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
u.artist.auto_set_font_size(False)
_ = u.plot("Year", mtl.cell_sparkline, sharey=False, pad=(-6, -4), color="#c0504d")

_ = plt.tight_layout()
