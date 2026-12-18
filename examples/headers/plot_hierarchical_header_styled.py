"""
Styled hierarchical header
==========================

A compact demo focused on the *table header itself* — what
``add_hierarchical_header`` gives you out of the box, combined with
``apply_table_row_property`` / ``apply_table_col_property`` for light styling.
No banners, no logos: just a MultiIndex header rendered as a two-level
grouping with per-level and per-label emphasis.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mpltablelayers as mtl

# %%
# Data: two metric groups × two sub-metrics across four regions.

columns = pd.MultiIndex.from_tuples(
    [
        ("Revenue", "Actual"),
        ("Revenue", "Plan"),
        ("Margin", "Actual"),
        ("Margin", "Plan"),
    ]
)
regions = ["North", "South", "East", "West"]

rng = np.random.default_rng(3)
df = pd.DataFrame(
    rng.integers(80, 200, size=(4, 4)),
    index=regions,
    columns=columns,
)

# %%
# Build the table scaffold: two header rows + one label col + data rows.

HDR_TOP, HDR_BOT = 0, 1
DATA_START = 2
N_COLS = 1 + len(columns)

cell_text = [
    [""] * N_COLS,
    ["Region"] + [sub for _, sub in columns],
    *[[r] + [f"{v}" for v in df.loc[r].values] for r in df.index],
]

fig, ax = plt.subplots(figsize=(8, 3.2))
ax.axis("off")

table = ax.table(cellText=cell_text, loc="center", cellLoc="center", edges="B")
table.auto_set_font_size(False)
table.set_fontsize(10)
table.scale(1, 1.55)

# %%
# Hierarchical header — level 0 uses one color per label; level 1 stays subdued.
# Passing ``zorder`` ensures the SpanCells paint in front of the blank top row.

mtl.add_hierarchical_header(
    table,
    columns,
    start_row=HDR_TOP,
    start_col=1,
    default_properties={
        "zorder": 2,
        "text_props": {"color": "white", "weight": "bold"},
    },
    label_properties={
        "Revenue": {"facecolor": "#1f5f99"},
        "Margin": {"facecolor": "#1e6b44"},
    },
)

# %%
# Row- and column-level styling via the package helpers — no manual cell loops.

mtl.apply_table_row_property(
    table,
    row=HDR_BOT,
    property_dict={
        "facecolor": "#e5e8eb",
        "text_props": {"weight": "bold", "color": "#1c2833"},
    },
)

mtl.apply_table_col_property(
    table,
    col=0,
    property_dict={
        "text_props": {"weight": "bold", "ha": "left"},
    },
)

_ = plt.tight_layout()
