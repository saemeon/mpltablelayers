"""
Keys of loc: tuples, partial keys, masks and repeated keys
==========================================================

``t.loc`` takes any key ``DataFrame.loc`` takes, and selects the drawn cells of the data
it finds.

The table shows a football club's matches. A full tuple selects one row of the row
MultiIndex, a first-level label all its rows, a boolean mask the rows where it is true.
The club met the Lynx twice away, so the key ``("Away", "Lynx")`` is drawn twice; it
selects both rows, and ``Selection.one()`` raises and asks for a position.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Rectangle

import mpltablelayers as mtl

index = pd.MultiIndex.from_tuples(
    [
        ("Home", "Otters"),
        ("Home", "Hawks"),
        ("Home", "Lynx"),
        ("Away", "Lynx"),
        ("Away", "Lynx"),  # the same key twice
        ("Away", "Hawks"),
    ]
)
columns = pd.MultiIndex.from_tuples(
    [("Goals", "for"), ("Goals", "against"), ("Shots", "on target")]
)
matches = pd.DataFrame(
    [[3, 1, 7], [0, 0, 4], [2, 2, 6], [1, 3, 3], [2, 1, 5], [4, 0, 9]],
    index=index,
    columns=columns,
)


def mark(ax, sel, color):
    """Shade and outline each selected cell, with rectangles on the cell's transform."""
    for row, col in sel.positions:
        cell = sel.table.cells[row, col]
        for fill in (True, False):
            ax.add_patch(
                Rectangle(
                    (0, 0),
                    1,
                    1,
                    transform=cell.transform,
                    fill=fill,
                    facecolor=color,
                    edgecolor=color,
                    alpha=0.25 if fill else 1,
                    lw=0 if fill else 2,
                )
            )


# %%
# A repeated key
# --------------
# ``("Away", "Lynx")`` with the column ``("Goals", "for")`` selects two drawn cells.

fig = plt.figure(figsize=(6, 4.2))
ax = fig.add_axes((0.02, 0.02, 0.96, 0.86))
ax.axis("off")
t = mtl.table(matches, ax=ax, header=mtl.boxed, bbox=(0, 0, 1, 1), fontsize=11)
sel = t.loc[("Away", "Lynx"), ("Goals", "for")]
mark(ax, sel, "C0")
ax.set_title(
    't.loc[("Away", "Lynx"), ("Goals", "for")]', family="monospace", fontsize=10
)

print("drawn positions:", sel.positions)
try:
    sel.one()
except ValueError as err:
    print("one():", err)

# %%
# Other keys
# ----------
# A full tuple, a first-level label with a column label, and a boolean mask built on
# ``t.data``. ``t.data`` is the data as drawn; a mask has one value per data row.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(matches, ax=ax, header=mtl.boxed, bbox=(0, 0, 1, 1), fontsize=11)
keys = {
    't.loc[("Home", "Hawks")]': (("Home", "Hawks"), "C0"),
    't.loc["Away", "Shots"]': (("Away", "Shots"), "C1"),
    't.loc[t.data[("Goals", "for")] >= 3]': (t.data[("Goals", "for")] >= 3, "C2"),
}
for key, color in keys.values():
    mark(ax, t.loc[key], color)

ax.legend(
    handles=[
        Rectangle((0, 0), 1, 1, color=color, alpha=0.5, label=label)
        for label, (_key, color) in keys.items()
    ],
    loc="upper center",
    bbox_to_anchor=(0.5, -0.02),
    ncols=1,
    frameon=False,
    fontsize=9,
)

_ = plt.tight_layout()
