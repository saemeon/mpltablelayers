"""
Header row height, alignment and lines
======================================

``Selection.set`` sets the height and the vertical alignment of the header rows,
and the width of the cell edges; ``vertical_lines="labels"`` draws a line left of
each header label.

The table shows the made-up mean rainfall of six cities, in mm per month, by
quarter. The header has the year above the quarter, with ``span="blank"``: a year
stands above its first quarter only. The last column, "Mean", has no quarter.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

columns = [*pd.period_range("2024Q3", periods=4, freq="Q"), "Mean"]
rain = pd.DataFrame(
    [
        [62, 81, 74, 58, 69],
        [35, 48, 52, 30, 41],
        [88, 112, 95, 79, 94],
        [21, 44, 39, 18, 31],
        [54, 70, 66, 47, 59],
        [40, 57, 61, 36, 49],
    ],
    index=["Harbourtown", "Millbrook", "Westfell", "Sandmere", "Oakridge", "Lowfield"],
    columns=columns,
)

# %%
# A taller header with texts at the bottom
# ----------------------------------------
# ``t.header[:].set(height=1.4, va="bottom")`` makes each header row 1.4 times
# the height of a body row and puts its texts a quarter of their font size above
# the bottom edge. ``height`` acts on whole rows, label column included.
# ``vertical_lines="labels"`` draws a line left of each cell with a label only:
# none left of a blank repeat of the year, and none through the empty cell under
# "Mean".

style = mtl.HeaderStyle(span="blank", vertical_lines="labels", bold_levels=[0])

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(rain, ax=ax, header=style, bbox=(0, 0, 1, 1), fontsize=11)
t.header[:].set(height=1.4, va="bottom")

_ = plt.tight_layout()

# %%
# Lines left of labels or of spans
# --------------------------------
# ``vertical_lines="all"`` draws a line left of every span, down to the lowest
# level, so a line runs through the empty cell under "Mean". ``"labels"`` draws
# each line in the cell of its label only.

fig, axs = plt.subplots(1, 2, figsize=(10, 3.4))
for ax, lines in zip(axs, ["all", "labels"], strict=True):
    ax.axis("off")
    ax.set_title(f'vertical_lines="{lines}"', fontfamily="monospace", fontsize=10)
    style = mtl.HeaderStyle(span="blank", vertical_lines=lines, bold_levels=[0])
    t = mtl.table(rain, ax=ax, header=style, bbox=(0, 0, 1, 1), fontsize=10)
    t.header[:].set(height=1.4, va="bottom")

_ = plt.tight_layout()

# %%
# Edge width
# ----------
# ``linewidth`` is the width of the cell edges, in points; ``edgecolor`` their
# colour. Here every cell gets thin grey edges; ``edges="horizontal"`` draws them
# between the rows, and the header cells of a header style draw none. The header
# lines are not cell edges: ``rule_width`` of the header style sets their width.

style = mtl.HeaderStyle(
    span="blank", vertical_lines="labels", bold_levels=[0], rule_width=1.2
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    rain, ax=ax, header=style, edges="horizontal", bbox=(0, 0, 1, 1), fontsize=11
)
t.header[:].set(height=1.4, va="bottom")
t.cells[:, :].set(linewidth=0.4, edgecolor="0.6")

_ = plt.tight_layout()
