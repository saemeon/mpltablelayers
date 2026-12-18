"""
A table from a DataFrame
========================

``mtl.table`` draws a DataFrame on an axes: the index becomes the row labels and the
columns the header.

The table shows the made-up visitors of five museums by season, in thousands. The
preset ``booktabs`` draws rules above and below the header and at the bottom,
``indented_rows`` aligns the row labels left, ``formats`` sets the display text of
one column, and ``add_note`` writes below the table.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

visitors = pd.DataFrame(
    {
        "Spring": [42.1, 28.4, 19.7, 11.2, 8.9],
        "Summer": [61.5, 40.2, 33.8, 14.6, 12.1],
        "Autumn": [38.0, 25.9, 21.4, 12.8, 9.4],
        "Winter": [29.3, 19.1, 15.0, 10.3, 6.7],
        "Change": [0.042, -0.013, 0.087, 0.021, -0.035],
    },
    index=["Art", "Science", "History", "Design", "Toys"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    visitors,
    ax=ax,
    header=mtl.booktabs,
    rows=mtl.indented_rows,
    formats={"Change": "{:+.1%}"},
    bbox=(0, 0.08, 1, 0.92),
    fontsize=11,
)
t.add_note("Visitors in thousands; change on last year.", pad=6)

_ = plt.tight_layout()

# %%
# The defaults
# ------------
# Without ``header=``, the table has matplotlib's look: a box around each cell.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
_ = mtl.table(
    visitors, ax=ax, formats={"Change": "{:+.1%}"}, bbox=(0, 0, 1, 1), fontsize=11
)

_ = plt.tight_layout()
