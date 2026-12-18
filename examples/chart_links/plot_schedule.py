"""
Schedule with bars across month columns
=======================================

``add_row_axes`` over the month cells of a row maps ``x = i`` to the centre of
the i-th month, so a bar from ``start - 0.5`` to ``end - 0.5`` covers the months
of a task. One axes per row draws the task's bar; one axes over all rows draws
the line of today.

The tasks of a made-up garden project fill the table, with the person who leads
each task in the first column. The bar colour gives the phase: blue for
planning, grey for building, red for the opening.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
tasks = pd.DataFrame(
    {
        "Lead": ["Ana", "Ben", "Ana", "Cleo", "Ben", "Cleo"],
        "Phase": ["Plan", "Plan", "Build", "Build", "Build", "Open"],
        # start and end in months from the start of January
        "Start": [0.0, 0.5, 1.5, 2.0, 3.0, 4.5],
        "End": [1.0, 2.0, 3.5, 4.5, 5.0, 6.0],
    },
    index=["Survey site", "Draw plans", "Dig beds", "Lay paths", "Plant",
           "Open day"],
)  # fmt: skip
phase_colors = {"Plan": "#4a7ab5", "Build": "0.6", "Open": "#c0504d"}
today = 2.6  # in months from the start of January

# the drawn table: the lead and one empty column per month
drawn = tasks[["Lead"]].assign(**dict.fromkeys(months, ""))

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(drawn, ax=ax, bbox=(0, 0, 1, 1), fontsize=11, edges="open")
_ = t.header[0].rule("below")
_ = t.loc[:, months].set(visible_edges="L", edgecolor="0.85")
_ = t.header[0, months].set(ha="center")

# One axes per row: x = i is the centre of the i-th month, so January starts at
# x = -0.5.

for task, row in tasks.iterrows():
    bar = t.loc[task, months].add_row_axes(pad=(0, -7))
    bar.barh(
        0,
        row["End"] - row["Start"],
        left=row["Start"] - 0.5,
        height=1,
        color=phase_colors[row["Phase"]],
    )
    bar.set_ylim(-0.5, 0.5)

# One axes over all rows: a vertical line at today.

block = t.loc[:, months].add_row_axes()
block.axvline(today - 0.5, color="#c0504d", linewidth=1, linestyle="--")
block.text(today - 0.5, 0, "today", color="#c0504d", fontsize=10, ha="center", va="top",
           transform=block.get_xaxis_transform())  # fmt: skip

_ = plt.tight_layout()
