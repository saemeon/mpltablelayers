"""
Life calendar
=============

Eighty years of fifty-two weeks each as a table of 52 rows and 80 columns: one
column per year, one row per week. One ``shade`` covers the years lived, a second
one the weeks of the current year; ``add_patch`` circles this week and
``annotate`` points at it.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

N_YEARS, N_WEEKS = 80, 52
age_years, age_weeks = 36, 11  # a made-up age: 36 years and 11 weeks

weeks = pd.DataFrame("", index=range(1, N_WEEKS + 1), columns=range(N_YEARS))

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(weeks, ax=ax, bbox=(0, 0, 1, 0.94), fontsize=3)
# thin grey cell edges, so the weeks to come show as an empty grid; the year and
# week numbers are too small to read, so they are hidden
for (row, col), cell in t.artist.get_celld().items():
    cell.set_edgecolor("0.8")
    cell.set_linewidth(0.3)
    if row == 0 or col == 0:
        cell.get_text().set_visible(False)

lived = "#4a7ab5"
t.iloc[:, :age_years].shade(facecolor=lived)
t.iloc[:age_weeks, age_years].shade(facecolor=lived)
now = t.iloc[age_weeks, age_years]
now.add_patch("circle", pad=1.5, edgecolor="#c0504d", linewidth=1.5)
now.annotate(
    "this week",
    xy=(1, 0.5),
    xytext=(40, -12),
    textcoords="offset points",
    va="center",
    color="#c0504d",
    fontsize=10,
    fontweight="bold",
    bbox={"facecolor": "white", "edgecolor": "none", "pad": 1},
    arrowprops={"arrowstyle": "->", "color": "#c0504d"},
)
ax.set_title("80 years × 52 weeks, one column per year", loc="left", fontsize=11)

_ = plt.tight_layout()
