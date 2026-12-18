"""
Levels and set operations
=========================

Selections take the names of index levels, of the rows and of the columns, and combine
with ``|``, ``&`` and ``-`` as ``pandas.Index`` does.

The table shows the sales of five shops in two regions, in thousands, per half-year.
The row levels are named ``region`` and ``shop``, the column levels ``year`` and
``half``. In the row position, ``pd.col`` (pandas 3) names a data column or a row
level, as ``DataFrame.query`` does; in the column position and in ``t.header``, it
names a column level.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

sales = pd.DataFrame(
    [
        [42, 48, 45, 51],
        [30, 28, 33, 36],
        [38, 41, 40, 39],
        [25, 27, 31, 34],
        [18, 22, 20, 26],
    ],
    index=pd.MultiIndex.from_tuples(
        [
            ("North", "Centre"),
            ("North", "Station"),
            ("South", "Centre"),
            ("South", "Station"),
            ("South", "Harbour"),
        ],
        names=["region", "shop"],
    ),
    columns=pd.MultiIndex.from_tuples(
        [("2025", "H1"), ("2025", "H2"), ("2026", "H1"), ("2026", "H2")],
        names=["year", "half"],
    ),
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(sales, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)

# the year 2026: its header cells and its body cells, as one selection
year_2026 = t.header[:, pd.col("year") == "2026"] | t.loc[:, pd.col("year") == "2026"]
year_2026.shade(facecolor="#e3eef8")

# a row level in pd.col: the rows of the station shops in both regions
t.rows[pd.col("shop") == "Station"].outline(edgecolor="#c0504d", linewidth=1.5, pad=-2)

# a title row by its label
t.titles["South"].set(color="#4a7ab5")

_ = plt.tight_layout()

# %%
# Header levels and label levels by name
# --------------------------------------
# ``t.header`` takes the name of a column level for its header row, and ``t.labels``
# the name of a row level for its label cells. With ``mtl.label_columns`` each row
# level has its own label column. A difference of selections can have gaps: here the
# second half-years without the South's centre shop. ``shade`` draws one shape per
# block of adjacent cells.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(sales, ax=ax, rows=mtl.label_columns, bbox=(0, 0, 1, 1), fontsize=11)

t.header["year", :].set(fontweight="bold")
t.labels[:, "shop"].set(fontstyle="italic")

second_halves = t.loc[:, pd.col("half") == "H2"]
(second_halves - t.loc[("South", "Centre")]).shade(facecolor="#e3eef8")

_ = plt.tight_layout()
