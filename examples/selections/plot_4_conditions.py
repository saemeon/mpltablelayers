"""
Selections by condition
=======================

Selections take conditions as pandas' ``.loc`` and ``where`` do: boolean masks,
functions of the data and ``pd.col`` expressions (pandas 3).

The table shows the monthly rainfall of six cities, in millimetres. ``Selection.where``
keeps the selected cells that meet a condition, so the result can have gaps; ``shade``,
``outline`` and ``rule`` then draw one shape per block of adjacent cells. ``pd.col`` is
a row condition, as in pandas: it keeps whole rows.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

rain = pd.DataFrame(
    {
        "Jan": [190, 50, 70, 80, 35, 40],
        "Feb": [150, 35, 75, 60, 35, 45],
        "Mar": [170, 45, 65, 55, 25, 50],
        "Apr": [110, 40, 80, 50, 45, 55],
    },
    index=["Bergen", "Oslo", "Rome", "Dublin", "Madrid", "Vienna"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(rain, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)

# a function that returns a boolean DataFrame: a mask of single cells
t.loc[:, :].where(lambda d: d >= 80).shade(facecolor="#e3eef8")

# pd.col in the row position: April wetter than January, in Rome, Madrid, Vienna
t.loc[pd.col("Apr") > pd.col("Jan"), "Apr"].outline(edgecolor="#c0504d", linewidth=1.5)

_ = plt.tight_layout()

# %%
# Functions in the column position
# --------------------------------
# A function of the data in the column position returns column labels or a mask, as
# in pandas. Here it picks the months with a mean above 65 mm: January, February and
# March. ``t.header`` takes the same function. ``t.rows`` takes ``pd.col``, here to
# grey out the cities with a dry January.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(rain, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)


def wet_months(d):
    return d.columns[d.mean() > 65]


t.loc[:, wet_months].shade(facecolor="#e3eef8")
t.header[0, wet_months].set(fontweight="bold")
t.rows[pd.col("Jan") < 50].set(color="0.5")

_ = plt.tight_layout()

# %%
# A condition on the selected cells
# ---------------------------------
# ``where`` sees only the selected cells, as pandas' ``where`` on ``df.loc[...]``
# does. A ``pd.col`` expression or a boolean Series keeps whole rows of the selection;
# a function that returns a DataFrame keeps single cells. Chained, a later ``where``
# sees only what the earlier one kept: here the wettest month of each city among the
# months below 100 mm. Bergen has none.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(rain, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)

below_100 = t.loc[:, :].where(lambda d: d < 100)
wettest = below_100.where(lambda d: d.eq(d.max(axis=1), axis=0))
wettest.shade(facecolor="#e3eef8")

_ = plt.tight_layout()

# %%
# One shape per cell, per block or per region
# -------------------------------------------
# ``per`` chooses the shapes of ``shade``, ``outline`` and ``rule`` on a selection with
# gaps. ``"block"`` (the default) draws one shape per rectangular block of adjacent
# cells, taken in reading order: each block grows to the right along its row, then
# down. ``"cell"`` draws one shape per cell and ``"box"`` one over the whole box, gaps
# included. ``outline`` also takes ``"region"``: one outline along the outer border of
# the cells, with steps. The cells here have 60 mm or more.

fig, axes = plt.subplots(2, 2, figsize=(9, 6.3))
for ax, per in zip(axes.flat, ["block", "cell", "box", "region"], strict=True):
    ax.axis("off")
    t = mtl.table(rain, ax=ax, bbox=(0, 0, 1, 1), fontsize=10)
    wet = t.loc[:, :].where(lambda d: d >= 60)
    wet.shade(facecolor="#e3eef8", per="cell")
    # a negative pad keeps the outlines of adjacent cells apart
    wet.outline(per=per, edgecolor="#c0504d", linewidth=1.5, pad=-2)
    ax.set_title(f'per="{per}"', loc="left", fontsize=10, fontfamily="monospace")

_ = plt.tight_layout()

# %%
# Annotations per cell
# --------------------
# ``annotate`` and ``add_badge`` take ``per`` too. The cells here are the wettest
# month of each city: January in Bergen, Oslo and Dublin, April in the others. With
# ``per="block"`` (the default) a text marks each block of adjacent cells, so the
# blocks Bergen-Oslo and Madrid-Vienna get one text each; ``per="cell"`` marks each
# cell. ``xy`` is in the coordinates of each block or cell: here its top-left corner.

fig, axes = plt.subplots(1, 2, figsize=(9, 3.6))
for ax, per in zip(axes, ["block", "cell"], strict=True):
    ax.axis("off")
    t = mtl.table(rain, ax=ax, bbox=(0, 0, 1, 1), fontsize=10)
    wettest = t.loc[:, :].where(lambda d: d.eq(d.max(axis=1), axis=0))
    wettest.shade(facecolor="#e3eef8", per="cell")
    wettest.annotate(
        "max",
        xy=(0, 1),
        xytext=(3, -3),
        textcoords="offset points",
        ha="left",
        va="top",
        fontsize=8,
        color="#c0504d",
        per=per,
    )
    ax.set_title(f'per="{per}"', loc="left", fontsize=10, fontfamily="monospace")

_ = plt.tight_layout()
