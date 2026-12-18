"""
Timestamp, interval and text columns
====================================

``HeaderLayout.from_columns`` has built-in expanders for more column types: timestamps,
intervals (bins) and text labels with a separator.

The data keys stay as they are; only the drawn header changes. Each layout is computed
by today's code and drawn with ``add_hierarchical_header``; the coming ``Table`` object
will take ``expand=`` itself. ``expand_auto`` picks the expander from the column types.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mpltablelayers as mtl

rng = np.random.default_rng(1)


def draw(layout, data, title):
    """Draw a header layout above the data with add_hierarchical_header."""
    fig, ax = plt.subplots(figsize=(8, 2.2))
    ax.axis("off")
    ax.set_title(title, loc="left", fontsize=10)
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


# %%
# Timestamps
# ----------
# ``expand_datetimes(levels)`` gives one header level per calendar level, here year,
# quarter and month.

columns = pd.date_range("2024-10-01", periods=6, freq="MS")
data = pd.DataFrame(rng.normal(size=(2, 6)), index=["North", "South"], columns=columns)
layout = mtl.HeaderLayout.from_columns(
    data.columns, expand=mtl.expand_datetimes(("year", "quarter", "month"))
)
draw(layout, data, "expand_datetimes(('year', 'quarter', 'month'))")

# %%
# Intervals
# ---------
# ``expand_intervals(fmt, group)`` gives one label per bin; ``group`` adds a level
# above it.

columns = pd.interval_range(0, 60, freq=10)
data = pd.DataFrame(
    rng.uniform(0, 30, size=(2, 6)), index=["2024", "2025"], columns=columns
)
layout = mtl.HeaderLayout.from_columns(
    data.columns,
    expand=mtl.expand_intervals(
        fmt="{left}–{right}",
        group=lambda i: "under 30" if i.right <= 30 else "30 and over",
    ),
)
draw(layout, data, "expand_intervals(group=...)")

# %%
# Text with a separator
# ---------------------
# ``expand_split(sep)`` splits text labels into levels. A label with fewer parts is
# filled with "" below. The keys stay as written, so the data is still addressed as
# ``data["Sales | Online"]``.

columns = [
    "Sales | Online",
    "Sales | Store",
    "Returns | Online",
    "Returns | Store",
    "Staff",
]
data = pd.DataFrame(
    rng.normal(2, 1, size=(2, 5)), index=["2024", "2025"], columns=columns
)
layout = mtl.HeaderLayout.from_columns(data.columns, expand=mtl.expand_split("|"))
draw(layout, data, "expand_split('|')")

_ = plt.tight_layout()
