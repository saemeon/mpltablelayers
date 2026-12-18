"""
Coloured header groups in a report
==================================

One colour per top-level header group, drawn with ``span`` on a header selection.

``t.header[0, "Revenue"]`` selects the top header cell above all "Revenue" columns;
``span`` draws one cell over it with its own fill and font. A Styler formats the
numbers and sets the bold total row; layers add the stripes, the total rule, a callout
and a source note.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mpltablelayers as mtl

rng = np.random.default_rng(7)
regions = ["North", "South", "East", "West", "Centre"]
revenue = rng.integers(820, 1480, size=(5, 2))
costs = rng.integers(540, 1050, size=(5, 2))
columns = pd.MultiIndex.from_product([["Revenue", "Costs", "Margin"], ["H1", "H2"]])
report = pd.DataFrame(
    np.hstack([revenue, costs, revenue - costs]), index=regions, columns=columns
)
report.loc["Total"] = report.sum()

styled = report.style.format("{:,.0f}").set_properties(
    subset=pd.IndexSlice["Total", :], **{"font-weight": "bold"}
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(styled, ax=ax, bbox=(0, 0.08, 1, 0.84), edges="open", fontsize=11)
t.artist.auto_set_font_size(False)
ax.set_title("Half-year results by region", loc="left", fontsize=12)

# One span per group on the top header level, a light shade on the level below.
colours = {"Revenue": "#1f5f99", "Costs": "#8b2e2a", "Margin": "#1e6b44"}
for group, colour in colours.items():
    t.header[0, group].span(
        facecolor=colour,
        edgecolor="white",
        linewidth=2,
        color="white",
        fontweight="bold",
    )
t.header[1].shade("#e5e8eb")

# Stripes on every second region, a rule above the total, a circle around the
# weakest margin and a source note.
for region in regions[1::2]:
    t.loc[region, :].shade("#f4f6f8")
t.loc["Total", :].rule("above", linewidth=1.5, color="#0b2a4a")

margin = report.loc[regions, "Margin"]
worst = margin.stack().idxmin()
t.loc[worst[0], ("Margin", worst[1])].add_patch(
    "ellipse", pad=2, edgecolor="#8b2e2a", linewidth=1.5
)
t.add_note("Source: made-up ledger figures, in thousands.", pad=6, fontsize=9)

_ = plt.tight_layout()
