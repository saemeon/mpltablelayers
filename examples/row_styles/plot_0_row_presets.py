"""
Row presets
===========

The presets ``indented_rows``, ``title_rows`` and ``label_columns`` draw the same
row MultiIndex in three ways. A row such as ``("North", None)`` is a parent of the
rows below it; a first-level label without a row of its own, such as ``"Guests"``,
is a title.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

index = pd.MultiIndex.from_tuples(
    [
        ("North", None),
        ("North", "Lions"),
        ("North", "Hawks"),
        ("South", None),
        ("South", "Otters"),
        ("South", "Wolves"),
        ("Guests", "Comets"),
    ]
)
league = pd.DataFrame(
    {
        "Won": [15, 9, 6, 13, 8, 5, 3],
        "Lost": [9, 3, 6, 11, 4, 7, 5],
        "Points": [45, 27, 18, 39, 24, 15, 9],
    },
    index=index,
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    league,
    ax=ax,
    header=mtl.plain_header,
    rows=mtl.indented_rows,
    bbox=(0, 0, 1, 1),
    fontsize=11,
)
t.artist.auto_set_font_size(False)
_ = plt.tight_layout()

# %%
# All three presets
# -----------------
# ``indented_rows`` indents each level by 1 em, ``title_rows`` draws each
# first-level label as a bold title and does not indent below it, and
# ``label_columns`` draws one label column per level, each outer label once
# at the top of its rows, as a pivot table does.
presets = {
    "indented_rows": mtl.indented_rows,
    "title_rows": mtl.title_rows,
    "label_columns": mtl.label_columns,
}
fig, axs = plt.subplots(1, 3, figsize=(13, 4.2))
for ax, (name, style) in zip(axs, presets.items(), strict=True):
    ax.axis("off")
    ax.set_title(name, loc="left", fontsize=12)
    t = mtl.table(
        league,
        ax=ax,
        header=mtl.plain_header,
        rows=style,
        bbox=(0, 0, 1, 0.94),
        fontsize=10,
    )
    t.artist.auto_set_font_size(False)

_ = plt.tight_layout()
