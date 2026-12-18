"""
Layers on a plottable table
===========================

``mtl.Table.wrap`` takes a table that plottable drew and gives it selections:
drawn row 0 is plottable's column-label row, drawn column 0 its index column, and
``loc`` takes the keys of the DataFrame. plottable places its cells once, in data
coordinates, so each selection's ``transform`` maps onto them and ``shade``,
``add_patch``, ``rule``, ``heat``, ``annotate`` and ``add_note`` work. ``span``
does not: plottable's cells have no edges, fill or text to copy, so it raises an
error. Column groups are not part of the grid, and header and row styles do not
apply.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd
from plottable import ColumnDefinition, Table

import mpltablelayers as mtl

league = pd.DataFrame(
    {
        "Won": [9, 7, 6, 4, 3],
        "Lost": [2, 4, 5, 7, 8],
        "Scored": [31, 25, 22, 15, 12],
        "Conceded": [12, 18, 20, 26, 29],
    },
    index=pd.Index(["Lions", "Falcons", "Otters", "Badgers", "Herons"], name="Team"),
)

fig, ax = plt.subplots(figsize=(6, 4.2))
tab = Table(
    league,
    ax=ax,
    column_definitions=[
        ColumnDefinition("Team", textprops={"ha": "left"}),
        ColumnDefinition("Won", group="Games"),
        ColumnDefinition("Lost", group="Games"),
        ColumnDefinition("Scored", group="Goals"),
        ColumnDefinition("Conceded", group="Goals"),
    ],
)
t = mtl.Table.wrap(tab)

# A shade over the leader's row, a rounded box around the best attack, a rule
# above the relegation place and an arrow at the most goals conceded.
t.cells[1, :].shade(facecolor="#e3eef8")
t.loc["Lions", "Scored"].add_patch("round", pad=1, edgecolor="C2", linewidth=1.5)
t.cells[5, :].rule("above", color="C3", linewidth=1.2)
t.loc["Herons", "Conceded"].annotate(
    "most",
    xy=(1, 0.5),
    xytext=(12, 0),
    textcoords="offset points",
    va="center",
    color="C3",
    arrowprops={"arrowstyle": "->", "color": "C3"},
)
t.add_note("A made-up league after eleven games.", pad=4)

_ = plt.tight_layout()
