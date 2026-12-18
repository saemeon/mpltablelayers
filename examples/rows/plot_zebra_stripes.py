"""
Zebra stripes
=============

``t.rows[::2].set(facecolor=...)`` fills every other row, so the eye can follow a
long row across the table. ``t.rows`` takes any key ``Series.loc`` takes, so a
slice with a step or a boolean mask picks the striped rows.

The departures of a made-up train station fill the table.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mpltablelayers as mtl

departures = pd.DataFrame(
    {
        "To": ["Lakeside", "Hillford", "Old Harbour", "Northgate", "Lakeside",
               "Millbrook", "Hillford", "Old Harbour"],
        "Platform": [3, 1, 4, 2, 3, 5, 1, 4],
        "Stops": [6, 11, 4, 9, 6, 14, 11, 4],
        "Minutes": [42, 75, 28, 61, 42, 96, 75, 28],
    },
    index=["07:05", "07:20", "07:32", "07:45", "08:05", "08:12", "08:20", "08:32"],
)  # fmt: skip

# %%
# Every other row
# ---------------
# ``t.rows`` selects whole drawn rows, the row labels included. ``set`` gives the
# cells a fill; the texts stay as they are.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(departures, ax=ax, bbox=(0, 0, 1, 1), fontsize=11, edges="open")
_ = t.rows[::2].set(facecolor="#e3eef8")
_ = t.header[0].rule("below")

_ = plt.tight_layout()

# %%
# Stripes by group
# ----------------
# A boolean mask with one value per row stripes groups of rows: here each block of
# two departures, so the stripes follow the half hours.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(departures, ax=ax, bbox=(0, 0, 1, 1), fontsize=11, edges="open")
in_block = np.arange(len(departures)) // 2 % 2 == 0
_ = t.rows[in_block].set(facecolor="#e3eef8")
_ = t.header[0].rule("below")

_ = plt.tight_layout()
