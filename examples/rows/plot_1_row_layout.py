"""
Row labels from a row MultiIndex
================================

``RowLayout.from_frame`` reads the row structure from a row MultiIndex: indent steps,
parent rows, title rows and empty rows.

Each level of the index is one indent step. An outer label with a row of its own is a
parent; a first-level label without a row of its own is a title, drawn once above its
rows. A key such as ``("_", None)`` without values is an empty row. ``mtl.table``
draws the layout with a row style; here the preset ``indented_rows`` (see "Row
styles" for the others).
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

# Library loans in thousands, by medium
index = pd.MultiIndex.from_tuples(
    [
        ("All loans", None),
        ("Books", None),
        ("Books", "Fiction"),
        ("Books", "Non-fiction"),
        ("Media", None),
        ("Media", "Films"),
        ("_", None),  # an empty row
        ("Digital", "E-books"),  # a title above its rows
        ("Digital", "Audiobooks"),
    ]
)
data = pd.DataFrame(
    {
        "2024": [412, 305, 188, 117, 64, 41, None, 31, 12],
        "2025": [398, 287, 171, 116, 58, 37, None, 39, 14],
    },
    index=index,
    dtype="Int64",  # whole numbers stay whole next to the missing values
)

# %%
# The computed layout
# -------------------
# Row positions count the rows of ``layout.data``, the data without its empty rows.

layout = mtl.RowLayout.from_frame(data)
print("labels:    ", layout.labels)
print("levels:    ", layout.levels)
print("parents:   ", layout.parents)
print("title rows:", layout.title_rows)
print("empty rows:", layout.empty_rows)

# %%
# Drawn
# -----
# ``indented_rows`` indents each level by a step in em, draws parent and title labels
# in bold and leaves the empty row blank.


def draw(data, height):
    """Draw a frame with indented row labels."""
    fig, ax = plt.subplots(figsize=(6, height))
    ax.axis("off")
    _ = mtl.table(
        data,
        ax=ax,
        header=mtl.booktabs,
        rows=mtl.indented_rows,
        bbox=(0, 0, 1, 1),
        fontsize=11,
    )


draw(data, 4.2)

# %%
# Repeated keys with ``"_"`` markers
# ----------------------------------
# The same rows twice, e.g. for two branches of the library: a first label that
# starts with ``"_"`` makes each key unique but is not drawn. A first label without
# ``"_"`` would be drawn as a title row instead.

index = pd.MultiIndex.from_tuples(
    [
        ("_north", "Books"),
        ("_north", "Media"),
        ("_", None),
        ("_south", "Books"),
        ("_south", "Media"),
    ]
)
data = pd.DataFrame(
    {"2024": [161, 29, None, 140, 25], "2025": [154, 31, None, 133, 27]},
    index=index,
    dtype="Int64",
)
draw(data, 3)

_ = plt.tight_layout()
