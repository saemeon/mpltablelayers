"""
Period columns with the year above
==================================

``HeaderLayout.from_columns`` turns flat ``pandas.Period`` columns into two header
levels, the year above the quarter or month.

The table shows the made-up sales of a bike shop: quarters first, then the months
of the last quarter. ``expand_periods()`` makes the levels. The break rule
``breaks_frequency`` breaks the "2025" span where quarters change to months, and
``breaks_empty_labels`` keeps an empty label from spanning. ``dataclasses.replace``
changes a preset: here ``booktabs`` with a bold year.
"""

# %%
import dataclasses

import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

columns = [
    *pd.period_range("2025Q1", periods=3, freq="Q"),
    *pd.period_range("2025-10", periods=3, freq="M"),
]
bikes = pd.DataFrame(
    [
        [120, 210, 245, 48, 35, 52],
        [85, 160, 190, 31, 22, 27],
        [60, 140, 175, 38, 30, 41],
        [310, 420, 465, 96, 88, 140],
        [150, 260, 280, 61, 47, 39],
    ],
    index=["Road", "Mountain", "Electric", "Parts", "Repairs"],
    columns=columns,
)

layout = mtl.HeaderLayout.from_columns(
    bikes.columns,
    expand=mtl.expand_periods(),
    breaks=[mtl.breaks_frequency, mtl.breaks_empty_labels],
)
style = dataclasses.replace(mtl.booktabs, bold_levels=[0])

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    bikes,
    ax=ax,
    header=style,
    header_layout=layout,
    rows=mtl.indented_rows,
    bbox=(0, 0, 1, 1),
    fontsize=11,
)

_ = plt.tight_layout()

# %%
# The computed layout
# -------------------
# ``texts`` holds the label of each header cell, top level first. ``spans`` lists
# the cells that each label covers; "2025" is two spans, one above the quarters and
# one above the months.

for row in layout.texts:
    print(row)
for span in layout.spans:
    if span.level == 0:
        print(f"{span.label!r:10} columns {span.start_col}–{span.end_col}")

# %%
# Without break rules
# -------------------
# Without ``breaks``, one "2025" span covers quarters and months alike. The preset
# ``boxed`` draws a box around each header cell, so each span is easy to see.

plain = mtl.HeaderLayout.from_columns(bikes.columns, expand=mtl.expand_periods())

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    bikes,
    ax=ax,
    header=mtl.boxed,
    header_layout=plain,
    rows=mtl.indented_rows,
    bbox=(0, 0, 1, 1),
    fontsize=11,
)

_ = plt.tight_layout()
