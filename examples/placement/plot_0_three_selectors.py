"""
Three selectors: loc, iloc and cells
====================================

``t.loc`` selects by data labels, ``t.iloc`` by data positions and ``t.cells`` by drawn
positions, header rows, title rows, empty rows and empty columns included.

The table shows the sales of a shop by department. The row MultiIndex gives a title row
above each department, the key ``("_", None)`` without values gives an empty row, and
``empty_cols=[2]`` draws an empty column before the third quarter. Each selection is
marked with a ``Rectangle`` on the ``transform`` of each of its cells: (0, 0) is the
bottom left and (1, 1) the top right of the cell. ``sel.transform`` does the same for
the bounding box of the whole selection.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Rectangle

import mpltablelayers as mtl

index = pd.MultiIndex.from_tuples(
    [
        ("Garden", "Seeds"),
        ("Garden", "Tools"),
        ("_", None),  # an empty row
        ("Kitchen", "Pans"),
        ("Kitchen", "Knives"),
    ]
)
sales = pd.DataFrame(
    {
        "Q1": [120, 340, None, 210, 95],
        "Q2": [410, 380, None, 190, 110],
        "Q3": [260, 300, None, 230, 140],
    },
    index=index,
    dtype=object,  # whole numbers stay ints next to the None of the empty row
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
                    lw=0 if fill else 2.5,
                )
            )


fig = plt.figure(figsize=(6, 4.2))
ax = fig.add_axes((0.02, 0.13, 0.96, 0.85))
ax.axis("off")
t = mtl.table(sales, ax=ax, bbox=(0, 0, 1, 1), fontsize=11, empty_cols=[2])

mark(ax, t.loc[("Kitchen", "Pans"), "Q2"], "C0")
mark(ax, t.iloc[:, 0], "C1")
mark(ax, t.cells[-1, :], "C2")

fig.legend(
    handles=[
        Rectangle((0, 0), 1, 1, color=c, alpha=0.5, label=label)
        for c, label in [
            ("C0", 't.loc[("Kitchen", "Pans"), "Q2"]'),
            ("C1", "t.iloc[:, 0]"),
            ("C2", "t.cells[-1, :]"),
        ]
    ],
    loc="lower center",
    ncols=3,
    frameon=False,
    fontsize=9,
)

# %%
# The drawn rows and columns
# --------------------------
# ``t.spec.drawn_rows`` and ``t.spec.drawn_cols`` list each drawn row and column with
# its region and its data position. The data rows keep their positions 0 to 3 and the
# data columns 0 to 2; the header, title, empty rows and the empty column are drawn
# between them.

for drawn, track in enumerate(t.spec.drawn_rows):
    print(f"row {drawn}: {track.region.value:<6} {track.pos}")
for drawn, track in enumerate(t.spec.drawn_cols):
    print(f"col {drawn}: {track.region.value:<6} {track.pos}")

# %%
# Inserted rows shift cells, not loc and iloc
# -------------------------------------------
# The same values without the title rows and the empty row. ``loc`` and ``iloc`` select
# the same data cells on both tables; ``cells[3, 1]`` is the same drawn position, so it
# lands on a different cell.

flat = sales.dropna().droplevel(0)

fig, (left, right) = plt.subplots(1, 2, figsize=(9, 3.6))
for ax, data, title in [
    (left, flat, "data as given"),
    (right, sales, "title rows and an empty row"),
]:
    ax.axis("off")
    t = mtl.table(data, ax=ax, bbox=(0, 0, 1, 1), fontsize=10)
    mark(ax, t.loc[t.data.index[2], "Q2"], "C0")
    mark(ax, t.iloc[0, :], "C1")
    mark(ax, t.cells[3, 1], "C2")
    ax.set_title(title, loc="left", fontsize=10)

_ = plt.tight_layout()
