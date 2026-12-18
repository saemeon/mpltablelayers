"""
Row labels from a row MultiIndex
================================

``RowLayout.from_frame`` reads the row structure from a row MultiIndex: indent steps,
parent rows, title rows and empty rows.

Each level of the index is one indent step. An outer label with a row of its own is a
parent; a first-level label without a row of its own is a title, drawn once above its
rows. A key such as ``("_", None)`` without values is an empty row. The layout is
computed by today's code and drawn with ``make_table``, with the indent as spaces in the
label text. The coming ``Table`` object will draw it with the row presets
(``indented_rows``, ``title_rows``, ``label_columns``) and an indent in em.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

index = pd.MultiIndex.from_tuples(
    [
        ("Headline", None),
        ("Goods", None),
        ("Goods", "Food"),
        ("Goods", "Energy"),
        ("Services", None),
        ("Services", "Rent"),
        ("_", None),  # an empty row
        ("Core inflation", "Trimmed mean"),  # a title above its rows
        ("Core inflation", "Median"),
    ]
)
data = pd.DataFrame(
    {
        "2024": [2.1, 1.5, 2.0, -0.5, 2.8, 3.1, None, 2.4, 2.2],
        "2025": [1.9, 1.2, 1.8, 0.3, 2.5, 2.9, None, 2.1, 2.0],
    },
    index=index,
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
# Drawn with make_table
# ---------------------
# The indent is four spaces per step, parent rows are bold, and ``make_table``
# inserts the title and empty rows above the rows the layout names.


def draw(layout, height):
    """Draw a row layout with make_table."""
    labels = [
        "    " * level + label for level, label in zip(layout.levels, layout.labels)
    ]
    shown = layout.data.set_axis(labels, axis=0)
    parents = [i for i, parent in enumerate(layout.parents) if parent]
    fig, ax = plt.subplots(figsize=(5, height))
    # make_table puts the row labels left of the axes: leave room for them
    fig.subplots_adjust(left=0.3, right=0.97, top=0.85, bottom=0.02)
    ax.axis("off")
    mtl.make_table(
        shown,
        ax=ax,
        title_rows=layout.title_rows,
        empty_rows=layout.empty_rows,
        cell_properties=[
            ([(i, -1) for i in parents], {"text_props": {"weight": "bold"}})
        ]
        if parents
        else None,
        title_row_properties={"text_props": {"weight": "bold"}},
    )


draw(layout, 3.6)

# %%
# Repeated keys with ``"_"`` markers
# ----------------------------------
# The same rows twice, e.g. month-on-month and year-on-year: a first label that
# starts with ``"_"`` makes each key unique but is not drawn. A first label without
# ``"_"`` would be drawn as a title row instead.

index = pd.MultiIndex.from_tuples(
    [
        ("_m/m", "Goods"),
        ("_m/m", "Services"),
        ("_", None),
        ("_y/y", "Goods"),
        ("_y/y", "Services"),
    ]
)
data = pd.DataFrame({"2025": [0.1, 0.2, None, 1.5, 2.5]}, index=index)
draw(mtl.RowLayout.from_frame(data), 2.2)

_ = plt.tight_layout()
