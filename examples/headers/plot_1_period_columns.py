"""
Period columns with the year above
==================================

``HeaderLayout.from_columns`` turns flat ``pandas.Period`` columns into two header
levels, the year above the quarter or month.

``expand_periods()`` makes the levels. The break rule ``breaks_frequency`` breaks the
"2025" span where quarters change to months, and ``breaks_empty_labels`` keeps an empty
label from spanning. ``mtl.table`` draws the layout given as ``header_layout=`` with a
header preset.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mpltablelayers as mtl

columns = [
    *pd.period_range("2024Q3", periods=4, freq="Q"),
    *pd.period_range("2025-01", periods=3, freq="M"),
    "Target",
]
rng = np.random.default_rng(0)
data = pd.DataFrame(
    rng.integers(20, 90, size=(6, len(columns))),
    index=["Bikes", "Scooters", "Helmets", "Locks", "Lights", "Repairs"],
    columns=columns,
)

# %%
# The computed layout
# -------------------
# ``texts`` holds the label of each header cell, top level first. ``spans`` lists
# the cells that each label covers; "2025" is two spans, one above the quarters and
# one above the months.

layout = mtl.HeaderLayout.from_columns(
    data.columns,
    expand=mtl.expand_periods(),
    breaks=[mtl.breaks_frequency, mtl.breaks_empty_labels],
)
for row in layout.texts:
    print(row)
for span in layout.spans:
    if span.level == 0:
        print(f"{span.label!r:10} columns {span.start_col}–{span.end_col}")

# %%
# Drawn with a header preset
# --------------------------
# ``mtl.table`` takes the layout as ``header_layout=``; the preset ``boxed`` draws a
# box around each header cell, so each span is easy to see.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    data,
    ax=ax,
    header=mtl.boxed,
    header_layout=layout,
    bbox=(0, 0, 1, 1),
    fontsize=11,
)
t.artist.auto_set_font_size(False)
_ = plt.tight_layout()

# %%
# Without break rules
# -------------------
# Without ``breaks``, one "2025" span covers quarters and months alike.

plain = mtl.HeaderLayout.from_columns(data.columns, expand=mtl.expand_periods())

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    data,
    ax=ax,
    header=mtl.boxed,
    header_layout=plain,
    bbox=(0, 0, 1, 1),
    fontsize=11,
)
t.artist.auto_set_font_size(False)

_ = plt.tight_layout()
