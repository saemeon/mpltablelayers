"""
Period columns with the year above
==================================

With a header style, ``mtl.table`` turns flat ``pandas.Period`` columns into two
header levels, the year above the quarter or month.

The table shows the made-up sales of a bike shop: quarters first, then the months
of the last quarter. ``expand_auto`` makes the levels. By default, the break rule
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

style = dataclasses.replace(mtl.booktabs, bold_levels=[0])

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    bikes,
    ax=ax,
    header=style,
    rows=mtl.indented_rows,
    bbox=(0, 0, 1, 1),
    fontsize=11,
)

_ = plt.tight_layout()

# %%
# The computed layout
# -------------------
# ``t.spec.header`` is the ``HeaderLayout`` that the table computed. ``texts``
# holds the label of each header cell, top level first. ``spans`` lists the cells
# that each label covers; "2025" is two spans, one above the quarters and one above
# the months.

layout = t.spec.header
for row in layout.texts:
    print(row)
for span in layout.spans:
    if span.level == 0:
        print(f"{span.label!r:10} columns {span.start_col}–{span.end_col}")

# %%
# Without break rules
# -------------------
# ``breaks=[]`` turns the break rules off: one "2025" span covers quarters and
# months alike. ``breaks`` also takes other rules, e.g. ``[mtl.breaks_frequency]``.
# The preset ``boxed`` draws a box around each header cell, so each span is easy to
# see.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    bikes,
    ax=ax,
    header=mtl.boxed,
    breaks=[],
    rows=mtl.indented_rows,
    bbox=(0, 0, 1, 1),
    fontsize=11,
)

_ = plt.tight_layout()
