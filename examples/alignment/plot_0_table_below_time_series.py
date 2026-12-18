"""
A table below a monthly time series
===================================

``align_below`` puts each data column of a table under its month of a time series:
the column edges are dates in the units of the x axis.

The chart shows the made-up daily temperature of a city over six months; the table
below it gives the monthly rain and hours of sun. The edges are the first days of
the months, seven edges for six columns. The month names in the header replace the
tick labels of the x axis.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mpltablelayers as mtl

rng = np.random.default_rng(7)
days = pd.date_range("2025-01-01", "2025-06-30", freq="D")
season = 4 + 14 * np.sin(np.pi * (days.dayofyear - 20) / 365)
temperature = season + rng.normal(0, 2.5, len(days))

edges = pd.date_range("2025-01-01", periods=7, freq="MS")
months = pd.DataFrame(
    {
        "Rain (mm)": [62, 48, 55, 71, 83, 90],
        "Sun (h)": [58, 85, 132, 160, 196, 214],
    },
    index=edges[:-1].strftime("%b"),
).T


def chart(figsize):
    """Draw the temperature with the table below it; return the axes."""
    fig, ax = plt.subplots(figsize=figsize)
    ax.plot(days, temperature, color="#4a7ab5", lw=1)
    ax.set_xlim(edges[0], edges[-1])
    ax.set_xticks(edges)
    ax.tick_params(labelbottom=False)
    ax.grid(axis="x", color="0.85")
    ax.set_ylabel("Temperature (°C)")
    t = mtl.table(months, ax=ax, fontsize=10, cellLoc="center", edges="open")
    t.header[0].rule("below")
    t.artist.auto_set_column_width([0])
    mtl.align_below(t, ax, col_edges=edges, pad=2)
    return ax


ax = chart(figsize=(6, 4.2))
_ = plt.tight_layout()

# %%
# New limits after the alignment
# ------------------------------
# The table is placed again at each layout, so limits set later still hold. Here a
# wider figure shows the year up to September: the columns get narrower and stay
# under their months, and the rows keep their height.

ax = chart(figsize=(8, 3.6))
ax.set_xlim(edges[0], pd.Timestamp("2025-09-30"))
_ = plt.tight_layout()
