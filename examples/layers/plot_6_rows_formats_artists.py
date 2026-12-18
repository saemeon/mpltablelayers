"""
Whole rows, column formats and the added artists
================================================

``t.rows`` selects whole drawn rows, row labels included, by the keys of the
index. ``formats`` sets the display text of each data column, and ``t.artists``
lists what the styles and the layers added to the table.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

index = pd.MultiIndex.from_tuples(
    [
        ("North", "Harbour FC"),
        ("North", "Ridge United"),
        ("North", "Mill Town"),
        ("South", "Coast Rovers"),
        ("South", "Valley Athletic"),
        ("South", "Old Bridge"),
    ]
)
league = pd.DataFrame(
    {
        "Played": [12, 12, 12, 12, 12, 12],
        "Points": [28, 21, 13, 25, 17, 9],
        "Win rate": [0.75, 0.5, 0.25, 0.667, 0.417, 0.167],
        "Goal diff.": [14, 3, -6, 9, -1, -12],
    },
    index=index,
)
formats = {"Win rate": "{:.0%}", "Goal diff.": lambda v: f"{v:+d}"}


def draw(ax):
    """Draw the league table with title rows, booktabs rules and two layers."""
    t = mtl.table(
        league,
        ax=ax,
        header=mtl.booktabs,
        rows=mtl.title_rows,
        formats=formats,
        bbox=(0, 0, 1, 1),
        fontsize=11,
    )
    t.artist.auto_set_font_size(False)
    # the leader of each division: the whole row, its label included; one shade
    # per row, since a selection's box would also cover the rows between them
    for leader in [("North", "Harbour FC"), ("South", "Coast Rovers")]:
        t.rows[leader].shade("#e3eef8")
    t.add_note("Made-up data.")
    return t


fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
_ = draw(ax)

_ = plt.tight_layout()

# %%
# The added artists
# -----------------
# ``t.artists`` lists the rules and title texts of the styles and the artists of
# the layers, in drawing order. Here they are hidden: what stays are the cells
# that the back end drew.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = draw(ax)
for artist in t.artists:
    artist.set_visible(False)

_ = plt.tight_layout()
