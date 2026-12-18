"""
Period columns with the year above
==================================

``HeaderLayout.from_columns`` turns flat ``pandas.Period`` columns into two header
levels, the year above the quarter or month.

``expand_periods()`` makes the levels. The break rule ``breaks_frequency`` breaks the
"2025" span where quarters change to months, and ``breaks_empty_labels`` keeps an empty
label from spanning. The layout is computed by today's code and drawn with
``add_hierarchical_header``; the coming ``Table`` object will take ``expand=`` and
``breaks=`` itself and draw the header presets (``booktabs``, ``boxed``, ``grouped``).
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mpltablelayers as mtl

columns = [
    *pd.period_range("2024Q3", periods=4, freq="Q"),
    *pd.period_range("2025-01", periods=3, freq="M"),
    "Weight",
]
rng = np.random.default_rng(0)
data = pd.DataFrame(
    rng.normal(2, 1, size=(3, len(columns))).round(1),
    index=["Goods", "Services", "Energy"],
    columns=columns,
)

# %%
# The computed layout
# -------------------
# ``texts`` holds the label of each header cell, top level first. ``spans`` lists
# the cells that each label covers; "2025" is two spans, one above the quarters and
# one above the months.

layout = mtl.HeaderLayout.from_columns(
    data.columns,
    expand=mtl.expand_periods(),
    breaks=[mtl.breaks_frequency, mtl.breaks_empty_labels],
)
for row in layout.texts:
    print(row)
for span in layout.spans:
    if span.level == 0:
        print(f"{span.label!r:10} columns {span.start_col}–{span.end_col}")

# %%
# Drawn with add_hierarchical_header
# ----------------------------------
# A plain matplotlib table holds the header rows and the data. Today's
# ``add_hierarchical_header`` draws one span cell per label that covers more than one
# column. It breaks a span to the left of the keys in ``break_span``: here the first
# column of each top-level span of the layout.


def draw(ax, layout, data):
    """Draw a header layout above the data with add_hierarchical_header."""
    header = [list(row) for row in layout.texts]
    for span in layout.spans:
        if span.width > 1:  # the span cell carries the label
            for col in range(span.start_col, span.end_col + 1):
                header[span.level][col] = ""
    body = [[f"{v:.1f}" for v in row] for row in data.to_numpy()]
    table = ax.table(
        cellText=header + body,
        rowLabels=[""] * layout.nlevels + list(data.index),
        loc="center",
        edges="open",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1, 1.4)
    starts = [s.start_col for s in layout.spans if s.level == 0][1:]
    mtl.add_hierarchical_header(
        table,
        layout.columns,
        break_span=[layout.columns[c] for c in starts],
        default_properties={
            "facecolor": "#dbe6f2",
            "edgecolor": "white",
            "linewidth": 2,
            "zorder": 2,
            "text_props": {"weight": "bold", "ha": "center"},
        },
    )


fig, ax = plt.subplots(figsize=(8, 2.2))
ax.axis("off")
draw(ax, layout, data)

# %%
# Without break rules
# -------------------
# Without ``breaks``, one "2025" span covers quarters and months alike.

plain = mtl.HeaderLayout.from_columns(data.columns, expand=mtl.expand_periods())

fig, ax = plt.subplots(figsize=(8, 2.2))
ax.axis("off")
draw(ax, plain, data)

_ = plt.tight_layout()
