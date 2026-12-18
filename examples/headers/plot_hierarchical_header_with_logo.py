"""
Corporate report with branded header
====================================

A publication-quality quarterly report that stitches together most of the
library's layering primitives into a single table:

- **Branded banner** — a full-width ``SpanCell`` carrying a programmatic
  hex logo, wordmark, tagline, and right-aligned confidentiality +
  report-ID block.
- **Gold accent bar** between banner and data as a thin ``SpanCell``.
- **Two-level hierarchical header** (Revenue / Costs / Margin × Q1–Q4)
  via ``add_hierarchical_header`` with per-label color scheming.
- **Alternating row shading** for scannability.
- **Totals row** with a navy top rule and bold numerics.
- **Outlier callout** on the weakest quarterly margin via
  ``add_table_cell_annotation``.
- **Footer strip** with data source, classification, and pagination.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.offsetbox import AnnotationBbox, DrawingArea
from matplotlib.patches import Polygon, Rectangle

import mpltablelayers as mtl

NAVY = "#0b2a4a"
NAVY_DEEP = "#081f38"
GOLD = "#c9a227"
GOLD_SOFT = "#e8d27a"
INK = "#1c2833"
PAPER = "#ffffff"
STRIPE = "#f4f6f8"
REV_COLOR = "#1f5f99"
COST_COLOR = "#8b2e2a"
MARGIN_COLOR = "#1e6b44"


def make_logo(size: int = 58) -> DrawingArea:
    """Compose a dual-tone hex monogram as a self-contained OffsetBox artist."""
    da = DrawingArea(size, size, 0, 0)
    cx = cy = size / 2
    r_outer = size / 2 - 1
    r_inner = r_outer - 5
    angles = np.linspace(np.pi / 2, 2 * np.pi + np.pi / 2, 7)[:-1]

    da.add_artist(
        Polygon(
            [(cx + r_outer * np.cos(a), cy + r_outer * np.sin(a)) for a in angles],
            closed=True,
            facecolor=NAVY_DEEP,
            edgecolor=GOLD,
            linewidth=1.4,
        )
    )
    da.add_artist(
        Polygon(
            [(cx + r_inner * np.cos(a), cy + r_inner * np.sin(a)) for a in angles],
            closed=True,
            facecolor=NAVY,
            edgecolor="none",
        )
    )
    da.add_artist(
        plt.Text(
            cx,
            cy + 1,
            "M",
            color=GOLD,
            ha="center",
            va="center",
            fontsize=24,
            fontweight="bold",
            fontfamily="serif",
        )
    )
    da.add_artist(
        Rectangle(
            (cx - 9, cy - 11),
            18,
            1.6,
            facecolor=GOLD,
            edgecolor="none",
        )
    )
    return da


# %%
# Build the data: 3 categories × 4 quarters × 5 regions + totals row.

quarters = ["Q1", "Q2", "Q3", "Q4"]
categories = ["Revenue", "Costs", "Margin"]
columns = pd.MultiIndex.from_product([categories, quarters])
regions = ["North America", "EMEA", "APAC", "Latin America", "Other"]

rng = np.random.default_rng(7)
revenue = rng.integers(820, 1_480, size=(5, 4))
costs = rng.integers(540, 1_050, size=(5, 4))
margin = revenue - costs
df = pd.DataFrame(np.hstack([revenue, costs, margin]), index=regions, columns=columns)
totals = df.sum(axis=0)

# %%
# Lay out the table scaffold. Rows::
#
#   0: banner           1: gold accent stripe
#   2: category header  3: quarter header (+ "Region" label)
#   4–8: data rows      9: totals row
#  10: footer strip
BANNER, ACCENT, CAT, QTR = 0, 1, 2, 3
DATA_START = 4
TOTALS = DATA_START + len(df)
FOOTER = TOTALS + 1
N_COLS = 1 + len(columns)


def fmt(v):
    return f"{v:,.0f}"


cell_text = [
    [""] * N_COLS,  # banner
    [""] * N_COLS,  # accent
    [""] * N_COLS,  # category row
    ["Region"] + [q for _, q in columns],  # quarter row
    *[[r] + [fmt(v) for v in df.loc[r].values] for r in df.index],
    ["TOTAL"] + [fmt(v) for v in totals.values],  # totals
    [""] * N_COLS,  # footer
]

fig, ax = plt.subplots(figsize=(14, 6.2))
fig.patch.set_facecolor(PAPER)
ax.axis("off")

table = ax.table(cellText=cell_text, loc="center", cellLoc="center")
table.auto_set_font_size(False)
table.set_fontsize(9.5)
table.scale(1, 1.5)

# Hide every cell's border up-front; we paint structure selectively below.
for cell in table.get_celld().values():
    cell.set_linewidth(0)
    cell.set_edgecolor("none")

# Widen the region-label column; value columns share the rest evenly.
label_w = 0.14
value_w = (1.0 - label_w) / len(columns)
for r in range(len(cell_text)):
    table[r, 0].set_width(label_w)
    for c in range(1, N_COLS):
        table[r, c].set_width(value_w)

for c in range(N_COLS):
    table[BANNER, c].set_height(0.14)
    table[ACCENT, c].set_height(0.012)
    table[FOOTER, c].set_height(0.05)

# %%
# Banner — navy block with logo, wordmark, tagline, right-side meta stack.

banner = mtl.add_table_multispan_cell(
    table,
    y0x0=(BANNER, 0),
    width=N_COLS,
    height=1,
    facecolor=NAVY,
    zorder=3,
)

ax.add_artist(
    AnnotationBbox(
        make_logo(),
        xy=(0.018, 0.5),
        xycoords=banner,
        frameon=False,
        box_alignment=(0, 0.5),
    )
)

ax.annotate(
    "MERIDIAN HOLDINGS",
    xy=(0.085, 0.62),
    xycoords=banner,
    ha="left",
    va="center",
    color=PAPER,
    fontsize=19,
    fontweight="bold",
    fontfamily="serif",
)
ax.annotate(
    "Quarterly Financial Summary  ·  Fiscal Year 2025",
    xy=(0.085, 0.28),
    xycoords=banner,
    ha="left",
    va="center",
    color=GOLD_SOFT,
    fontsize=10.5,
    style="italic",
)
ax.annotate(
    "  CONFIDENTIAL  ",
    xy=(0.985, 0.66),
    xycoords=banner,
    ha="right",
    va="center",
    color=NAVY_DEEP,
    fontsize=9,
    fontweight="bold",
    bbox=dict(boxstyle="round,pad=0.35", facecolor=GOLD, edgecolor="none"),
)
ax.annotate(
    "Report Q4-2025   ·   31 December 2025",
    xy=(0.985, 0.28),
    xycoords=banner,
    ha="right",
    va="center",
    color="#d6dde5",
    fontsize=9,
)

# %%
# Gold accent stripe.

mtl.add_table_multispan_cell(
    table,
    y0x0=(ACCENT, 0),
    width=N_COLS,
    height=1,
    facecolor=GOLD,
    zorder=2,
)

# %%
# Hierarchical header — categories on CAT row, quarters on QTR row.

for c in range(1, N_COLS):
    table[CAT, c].get_text().set_text("")

mtl.add_hierarchical_header(
    table,
    columns,
    start_row=CAT,
    start_col=1,
    default_properties={
        "facecolor": "#566573",
        "zorder": 2,
        "text_props": {"color": PAPER, "weight": "bold", "fontsize": 11},
    },
    label_properties={
        "Revenue": {"facecolor": REV_COLOR},
        "Costs": {"facecolor": COST_COLOR},
        "Margin": {"facecolor": MARGIN_COLOR},
    },
)

mtl.apply_table_row_property(
    table,
    row=QTR,
    property_dict={
        "facecolor": "#e5e8eb",
        "text_props": {"weight": "bold", "color": INK, "fontsize": 9.5},
    },
)

# %%
# Data rows — alternating stripes, right-aligned numerics, bold region labels.

for i, r in enumerate(range(DATA_START, TOTALS)):
    stripe = STRIPE if i % 2 else PAPER
    mtl.apply_table_row_property(
        table,
        row=r,
        property_dict={
            "facecolor": stripe,
            "text_props": {"ha": "right", "color": INK, "fontsize": 10},
        },
    )
    table[r, 0].set_text_props(weight="bold", ha="left", color=INK, fontsize=10)

# %%
# Totals row: navy top rule + bold type + subtle tint.

mtl.apply_table_row_property(
    table,
    row=TOTALS,
    property_dict={
        "facecolor": "#eef3f8",
        "text_props": {
            "weight": "bold",
            "ha": "right",
            "color": NAVY,
            "fontsize": 10.5,
        },
    },
)
table[TOTALS, 0].set_text_props(weight="bold", ha="left", color=NAVY, fontsize=10.5)

rule = mtl.add_table_multispan_cell(
    table,
    y0x0=(TOTALS, 0),
    width=N_COLS,
    height=1,
    facecolor="none",
    zorder=4,
)
rule.set_linewidth(1.8)
rule.set_edgecolor(NAVY)
rule.visible_edges = "T"

# %%
# Footer strip — subdued band with source, classification, pagination.

footer = mtl.add_table_multispan_cell(
    table,
    y0x0=(FOOTER, 0),
    width=N_COLS,
    height=1,
    facecolor="#f1f3f5",
    zorder=2,
)

ax.annotate(
    "Source: Internal ledger (unaudited)",
    xy=(0.012, 0.5),
    xycoords=footer,
    ha="left",
    va="center",
    color="#566573",
    fontsize=8,
    fontstyle="italic",
)
ax.annotate(
    "Classification: INTERNAL",
    xy=(0.5, 0.5),
    xycoords=footer,
    ha="center",
    va="center",
    color="#566573",
    fontsize=8,
)
ax.annotate(
    "Page 1 of 1",
    xy=(0.988, 0.5),
    xycoords=footer,
    ha="right",
    va="center",
    color="#566573",
    fontsize=8,
)

# %%
# Annotate the weakest margin quarter with a circled callout.

worst_region_idx = int(np.argmin(margin.min(axis=1)))
worst_q_idx = int(np.argmin(margin[worst_region_idx]))
worst_row = DATA_START + worst_region_idx
worst_col = 1 + 8 + worst_q_idx  # Margin block starts at col 9

callout = mtl.add_table_cell_annotation(
    table,
    y0x0=(worst_row, worst_col),
    edgecolor=COST_COLOR,
    linewidth=1.8,
    padding=0.02,
)
ax.annotate(
    "Review",
    xy=(0.5, -0.35),
    xycoords=callout,
    ha="center",
    va="top",
    color=COST_COLOR,
    fontsize=8.5,
    fontweight="bold",
    annotation_clip=False,
)

_ = plt.subplots_adjust(left=0.02, right=0.98, top=0.96, bottom=0.04)
