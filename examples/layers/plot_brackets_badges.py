"""
Brackets, braces and badges
===========================

``add_bracket`` draws a square bracket or a curly brace along one side of a
selection, with a label beside it; ``add_badge`` writes a small boxed text next
to a cell. Both sit on the selection's ``transform``: they follow the cells, and
their depth, gaps and curls stay the same size in points.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

league = pd.DataFrame(
    {
        "Won": [9, 8, 6, 5, 3, 2],
        "Drawn": [2, 1, 3, 2, 4, 2],
        "Lost": [1, 3, 3, 5, 5, 8],
        "Points": [29, 25, 21, 17, 13, 8],
    },
    index=["Harbour", "Millbrook", "Eastfield", "Ridgeway", "Oakvale", "Northgate"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
# label_width (in em) leaves room for the badge inside the label cell
t = mtl.table(
    league, ax=ax, bbox=(0, 0.02, 0.76, 0.82), edges="open", fontsize=11,
    label_width=8,
)  # fmt: skip
t.cells[0, :].rule("below", linewidth=1)

# A curly brace over the three match columns, labelled above it.
t.header[0, "Won":"Lost"].add_bracket(
    "above", "Matches", kind="curly", depth=8, textprops={"fontsize": 10}
)

# Square brackets on the right: the top two go up, the last one goes down.
t.loc["Harbour":"Millbrook", :].add_bracket(
    "right", "promoted", color="#4a7ab5", textprops={"color": "#4a7ab5"}
)
t.loc[["Northgate"], :].add_bracket(
    "right", "relegated", color="#c0504d", textprops={"color": "#c0504d"}
)

# Badges: inside the label cell (a negative offset), and next to a value.
t.labels["Eastfield"].add_badge("new", side="left", offset=-2)
t.loc["Ridgeway", "Points"].add_badge("−3", bbox={"facecolor": "#c0504d"})

_ = plt.tight_layout()

# %%
# A brace in the table margin
# ---------------------------
# With ``outside=True`` the bracket sits at the outer edge of the whole table,
# beside the row labels, and still spans only the selected rows.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(league, ax=ax, bbox=(0.22, 0.02, 0.78, 0.9), edges="open", fontsize=11)
t.cells[0, :].rule("below", linewidth=1)
t.loc["Harbour":"Eastfield", "Won"].add_bracket(
    "left", "North", kind="curly", outside=True, depth=8, labelpad=4
)
t.loc["Ridgeway":"Northgate", "Won"].add_bracket(
    "left", "South", kind="curly", outside=True, depth=8, labelpad=4
)

_ = plt.tight_layout()
