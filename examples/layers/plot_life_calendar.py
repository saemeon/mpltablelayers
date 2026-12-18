"""
Life calendar
=============

Eighty years of fifty-two weeks each as a table of 80 rows and 52 columns. One
``shade`` covers the years lived, a second one the weeks of the current year;
``add_patch`` circles this week and ``annotate`` points at it.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.transforms import blended_transform_factory

import mpltablelayers as mtl

N_YEARS, N_WEEKS = 80, 52
age_years, age_weeks = 36, 11  # a made-up age: 36 years and 11 weeks

weeks = pd.DataFrame("", index=range(N_YEARS), columns=range(1, N_WEEKS + 1))

fig, ax = plt.subplots(figsize=(6.5, 7))
ax.axis("off")
t = mtl.table(weeks, ax=ax, bbox=(0.04, 0, 0.8, 0.96), edges="open")
t.artist.auto_set_font_size(False)
t.artist.set_fontsize(3.5)

t.iloc[:age_years, :].shade(facecolor="#2980b9")
t.iloc[age_years, :age_weeks].shade(facecolor="#2980b9")
now = t.iloc[age_years, age_weeks]
now.add_patch("circle", pad=1.5, edgecolor="#c0392b", linewidth=1.5)
now.annotate(
    "this week",
    xy=(1, 0.5),
    # x in the axes, y in the row of this week: the text sits right of the table
    xytext=(0.88, 0.5),
    textcoords=blended_transform_factory(ax.transAxes, now.transform),
    va="center",
    color="#c0392b",
    fontsize=8,
    fontweight="bold",
    arrowprops={"arrowstyle": "->", "color": "#c0392b"},
)
ax.set_title("80 years × 52 weeks", fontsize=10)

_ = plt.tight_layout()
