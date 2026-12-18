"""
A custom header: years above quarters
=====================================

A header for period columns, built from the pieces. The expander
``expand_periods`` puts the year above each quarter. The break rules
``breaks_empty_labels`` and ``breaks_frequency`` keep the quarters of a year apart
from a whole year. ``dataclasses.replace`` changes a preset, and any matplotlib
artist can join the style's own.
"""

# %%
import dataclasses

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D

import mpltablelayers as mtl

columns = [*pd.period_range("2025Q1", periods=4, freq="Q"), pd.Period("2026", "Y")]
bikes = pd.DataFrame(
    [
        [120, 210, 245, 130, 760],
        [85, 160, 190, 90, 560],
        [60, 140, 175, 95, 520],
        [310, 420, 465, 300, 1600],
        [150, 260, 280, 170, 900],
    ],
    index=["Road bikes", "Mountain bikes", "E-bikes", "Accessories", "Repairs"],
    columns=columns,
)

layout = mtl.HeaderLayout.from_columns(
    bikes.columns,
    expand=mtl.expand_periods(),
    breaks=[mtl.breaks_empty_labels, mtl.breaks_frequency],
)
# %%
# A preset with changes
# ---------------------
# Here ``booktabs`` with a bold year and a gap below the header, and a dashed line
# on a selection's ``transform`` that marks the plan for 2026.
style = dataclasses.replace(mtl.booktabs, bold_levels=[0], space_below=1)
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
t.artist.auto_set_font_size(False)
plan = t.cells[:, 5]
ax.add_line(Line2D([0, 0], [0, 1], transform=plan.transform, color="C3", ls="--"))

_ = plt.tight_layout()
