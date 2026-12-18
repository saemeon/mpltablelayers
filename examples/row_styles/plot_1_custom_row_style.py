"""
A custom row style
==================

A ``RowStyle`` with a wider indent, bold parent rows, shaded title rows and a
half-height empty row. The empty row comes from the data: a row ``("_", None)``
without values.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

index = pd.MultiIndex.from_tuples(
    [
        ("Coast", None),
        ("Coast", "Harbourtown"),
        ("Coast", "Sandbay"),
        ("_", None),
        ("Mountains", "Pine Ridge"),
        ("Mountains", "Snowfield"),
        ("Mountains", "Stonepass"),
    ]
)
weather = pd.DataFrame(
    {
        "Jan": [4.1, 4.6, 3.6, None, -3.2, -7.5, -5.1],
        "Apr": [10.2, 10.8, 9.6, None, 6.4, 1.2, 4.0],
        "Jul": [19.5, 20.1, 18.9, None, 17.2, 11.8, 15.3],
        "Oct": [12.0, 12.4, 11.6, None, 8.1, 2.9, 6.2],
    },
    index=index,
)

style = mtl.RowStyle(
    indent=2.0,
    parent_bold=True,
    title_props={"fontweight": "bold", "facecolor": "0.92"},
    empty_row_height=0.5,
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    weather,
    ax=ax,
    header=mtl.booktabs,
    rows=style,
    bbox=(0, 0, 1, 1),
    fontsize=11,
)
t.artist.auto_set_font_size(False)

_ = plt.tight_layout()
