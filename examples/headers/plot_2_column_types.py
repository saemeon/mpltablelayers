"""
Timestamp, interval and text columns
====================================

``HeaderLayout.from_columns`` has built-in expanders for more column types: timestamps,
intervals (bins) and text labels with a separator.

The data keys stay as they are; only the drawn header changes. ``mtl.table`` takes the
expander as part of ``header_layout=``; with a header style and no layout, it picks the
expander from the column types (``expand_auto``).
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mpltablelayers as mtl

rng = np.random.default_rng(1)


def draw(layout, data, title):
    """Draw the data with a header layout and the grouped preset."""
    fig, ax = plt.subplots(figsize=(6, 4.2))
    ax.axis("off")
    ax.set_title(title, loc="left", fontsize=11)
    t = mtl.table(
        data.round(1),
        ax=ax,
        header=mtl.grouped,
        header_layout=layout,
        bbox=(0, 0, 1, 0.95),
        fontsize=11,
    )
    t.artist.auto_set_font_size(False)


# %%
# Timestamps
# ----------
# ``expand_datetimes(levels)`` gives one header level per calendar level, here year,
# quarter and month.

columns = pd.date_range("2024-10-01", periods=6, freq="MS")
data = pd.DataFrame(
    rng.normal(size=(5, 6)),
    index=["North", "South", "East", "West", "Centre"],
    columns=columns,
)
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
    rng.uniform(0, 30, size=(5, 6)),
    index=["2021", "2022", "2023", "2024", "2025"],
    columns=columns,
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
    rng.normal(2, 1, size=(5, 5)),
    index=["2021", "2022", "2023", "2024", "2025"],
    columns=columns,
)
layout = mtl.HeaderLayout.from_columns(data.columns, expand=mtl.expand_split("|"))
draw(layout, data, "expand_split('|')")

_ = plt.tight_layout()
