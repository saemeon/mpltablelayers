"""
An axes over a span of cells
============================

``add_axes`` on a selection of several cells gives one axes over their box. Here
an empty column (``empty_cols``) holds one bar chart over all body rows: with
y limits from -0.5 to the number of rows less 0.5, inverted, bar ``i`` sits in
row ``i``.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

league = pd.DataFrame(
    {
        "R1": [3, 3, 1, 0, 1],
        "R2": [3, 1, 3, 3, 0],
        "R3": [1, 3, 0, 3, 1],
        "R4": [3, 0, 3, 1, 0],
    },
    index=["Rovers", "Albion", "United", "Town", "Athletic"],
)
points = league.sum(axis=1)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(league, ax=ax, bbox=(0, 0, 1, 1), fontsize=11, empty_cols=[4])
t.artist.auto_set_font_size(False)
_ = t.cells[0, 5].span("Points")

# ``t.cells`` selects by drawn positions: row 0 is the header, column 5 the empty
# column after the label column and the four rounds.
bars = t.cells[1:, 5].add_axes(pad=(-6, 0))
bars.barh(range(len(points)), points, height=0.6, color="#4a7ab5")
bars.set_ylim(len(points) - 0.5, -0.5)
bars.set_xlim(0, 14)
bars.set_axis_off()
for i, value in enumerate(points):
    bars.text(value + 0.3, i, f"{value}", va="center", fontsize=10)

_ = plt.tight_layout()
