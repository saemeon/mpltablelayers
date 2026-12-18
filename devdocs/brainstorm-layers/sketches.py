"""Static sketches for devdocs/brainstorm-layers.html (not library code)."""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import ConnectionPatch, Ellipse, FancyBboxPatch, Rectangle
from matplotlib.transforms import Bbox

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(1)
ROWS = ["Goods", "Services", "Energy", "Food", "Rent"]
COLS = ["2022", "2023", "2024", "2025"]
VALS = np.round(rng.normal(2, 1.5, (5, 4)), 1)


def base(cols=COLS, vals=VALS, extra_cols=(), figsize=(4.2, 2.0)):
    fig, ax = plt.subplots(figsize=figsize)
    ax.axis("off")
    text = [[f"{v:.1f}" for v in r] + ["" for _ in extra_cols] for r in vals]
    t = ax.table(
        cellText=text,
        rowLabels=ROWS,
        colLabels=list(cols) + list(extra_cols),
        loc="center",
        cellLoc="right",
        edges="open",
    )
    t.auto_set_font_size(False)
    t.set_fontsize(8)
    t.scale(1, 1.25)
    fig.canvas.draw()
    return fig, ax, t


def box(fig, t, r0, c0, r1=None, c1=None):
    """Figure-fraction bbox of the drawn cells (r0..r1, c0..c1); row 0 is the header."""
    r1 = r0 if r1 is None else r1
    c1 = c0 if c1 is None else c1
    r = fig.canvas.get_renderer()
    cd = t.get_celld()
    bbs = [
        cd[i, j].get_window_extent(r)
        for i in range(r0, r1 + 1)
        for j in range(c0, c1 + 1)
        if (i, j) in cd
    ]
    return Bbox.union(bbs).transformed(fig.transFigure.inverted())


def rect(fig, bb, **kw):
    p = Rectangle((bb.x0, bb.y0), bb.width, bb.height, transform=fig.transFigure, **kw)
    fig.add_artist(p)
    return p


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=130, bbox_inches="tight")
    plt.close(fig)


# 1 axes over a span: sparkline across a row, bar chart across a column
fig, ax, t = base(extra_cols=["Trend"])
for i in range(1, 6):
    bb = box(fig, t, i, 4)
    a = fig.add_axes(
        [bb.x0 + 0.005, bb.y0 + bb.height * 0.15, bb.width - 0.01, bb.height * 0.7]
    )
    a.plot(VALS[i - 1], lw=1, color="C0")
    a.plot(3, VALS[i - 1, -1], "o", ms=2, color="C3")
    a.axis("off")
save(fig, "axes-per-cell")

fig, ax, t = base(extra_cols=["  "])
bb = box(fig, t, 1, 4, 5, 4)
a = fig.add_axes([bb.x0, bb.y0, bb.width, bb.height])
a.barh(range(5)[::-1], VALS[:, -1], height=0.6, color="C0")
a.axvline(0, color="k", lw=0.5)
a.set_ylim(-0.5, 4.5)
a.axis("off")
bb = box(fig, t, 3, 0, 3, 3)
a = fig.add_axes([bb.x0, bb.y0, bb.width, bb.height], facecolor="none")
a.plot(range(4), VALS[2], color="C3", lw=1.2, alpha=0.5)
a.set_xlim(-0.5, 3.5)
a.axis("off")
save(fig, "axes-over-span")

# 2 shapes
fig, ax, t = base()
bb = box(fig, t, 2, 2)
fig.add_artist(
    Ellipse(
        ((bb.x0 + bb.x1) / 2, (bb.y0 + bb.y1) / 2),
        bb.width * 1.3,
        bb.height * 1.6,
        transform=fig.transFigure,
        fill=False,
        ec="C3",
        lw=1.5,
    )
)
bb = box(fig, t, 4, 0, 5, 1)
fig.add_artist(
    FancyBboxPatch(
        (bb.x0, bb.y0),
        bb.width,
        bb.height,
        boxstyle="round,pad=0.005,rounding_size=0.02",
        transform=fig.transFigure,
        fill=False,
        ec="C2",
        lw=1.2,
    )
)
bb = box(fig, t, 1, 3, 3, 3)
x = bb.x1 + 0.02
fig.add_artist(
    plt.Line2D(
        [x - 0.01, x, x, x - 0.01],
        [bb.y1, bb.y1, bb.y0, bb.y0],
        transform=fig.transFigure,
        color="C0",
    )
)
fig.text(x + 0.01, (bb.y0 + bb.y1) / 2, "bracket", va="center", fontsize=7, color="C0")
bb = box(fig, t, 4, 3, 5, 3)
fig.text(
    bb.x1 + 0.01,
    (bb.y0 + bb.y1) / 2,
    "}",
    fontsize=22,
    va="center",
    color="C1",
    family="serif",
)
fig.text(
    bb.x1 + 0.045, (bb.y0 + bb.y1) / 2, "brace", fontsize=7, va="center", color="C1"
)
save(fig, "shapes")

# 3 fills: heat colouring, data bars, hatch, gradient
fig, ax, t = base()
cmap = plt.get_cmap("RdBu_r")
for i in range(5):
    for j in range(2):
        rect(fig, box(fig, t, i + 1, j), color=cmap((VALS[i, j] + 2) / 8), zorder=-1)
lo, hi = VALS[:, 2].min(), VALS[:, 2].max()
for i in range(5):
    bb = box(fig, t, i + 1, 2)
    z = bb.x0 + bb.width * (0 - lo) / (hi - lo) if lo < 0 else bb.x0
    w = bb.width * VALS[i, 2] / (hi - min(lo, 0))
    rect(
        fig,
        Bbox.from_bounds(z, bb.y0 + bb.height * 0.2, w, bb.height * 0.6),
        color="C0",
        alpha=0.3,
        zorder=-1,
    )
for i in (2, 4):
    rect(fig, box(fig, t, i, 3), facecolor="none", hatch="////", ec="0.6", lw=0)
bb = box(fig, t, 0, 0, 0, 3)
grad = np.linspace(0, 1, 100)[None, :]
fig.add_axes([bb.x0, bb.y1, bb.width, 0.03]).imshow(
    grad, aspect="auto", cmap="Greys", alpha=0.5
).axes.axis("off")
save(fig, "fills")

# 4 markers and icons
fig, ax, t = base(extra_cols=["Δ", "Status", "Rating"])
for i in range(5):
    d = VALS[i, 3] - VALS[i, 2]
    bb = box(fig, t, i + 1, 4)
    fig.text(
        (bb.x0 + bb.x1) / 2,
        (bb.y0 + bb.y1) / 2,
        "▲" if d > 0 else "▼",
        color="C2" if d > 0 else "C3",
        ha="center",
        va="center",
        fontsize=8,
    )
    bb = box(fig, t, i + 1, 5)
    c = ["#2a9d58", "#e9c46a", "#d1495b"][min(2, int(abs(VALS[i, 3]) // 1.5))]
    fig.add_artist(
        plt.Line2D(
            [(bb.x0 + bb.x1) / 2],
            [(bb.y0 + bb.y1) / 2],
            marker="o",
            ms=6,
            color=c,
            transform=fig.transFigure,
        )
    )
    bb = box(fig, t, i + 1, 6)
    n = int(rng.integers(1, 6))
    fig.text(
        (bb.x0 + bb.x1) / 2,
        (bb.y0 + bb.y1) / 2,
        "★" * n + "☆" * (5 - n),
        color="orange",
        ha="center",
        va="center",
        fontsize=6,
    )
save(fig, "markers")

# 5 text layers
fig, ax, t = base()
bb = box(fig, t, 2, 3)
fig.text(bb.x1 - 0.002, bb.y1 - 0.01, "a", fontsize=6, va="top", ha="left", color="C3")
bb = box(fig, t, 0, 1)
fig.text(bb.x1 - 0.002, bb.y1 - 0.01, "1", fontsize=6, va="top", ha="left", color="C3")
bb = box(fig, t, 5, 3)
fig.text(
    bb.x1 + 0.01,
    (bb.y0 + bb.y1) / 2,
    " new ",
    fontsize=6,
    va="center",
    color="white",
    bbox=dict(boxstyle="round,pad=0.2", fc="C2", ec="none"),
)
bb = box(fig, t, 3, 2)
ax.annotate(
    "revised\nfrom 1.9",
    xy=((bb.x0 + bb.x1) / 2, bb.y1),
    xycoords="figure fraction",
    xytext=(1.08, 0.98),
    textcoords="axes fraction",
    fontsize=7,
    color="C0",
    arrowprops=dict(arrowstyle="-", color="C0", lw=0.7, connectionstyle="angle3"),
)
bb = box(fig, t, 5, -1, 5, 3)
fig.text(
    bb.x0,
    bb.y0 - 0.08,
    "a Provisional.  1 Break in series.\nSource: example data.",
    fontsize=6,
    va="top",
)
save(fig, "text")

# 6 highlights and rules
fig, ax, t = base()
rect(fig, box(fig, t, 3, -1, 3, 3), color="#fff2b3", zorder=-1)
rect(fig, box(fig, t, 0, 3, 5, 3), color="#dde8f5", zorder=-2)
rect(fig, box(fig, t, 1, 0, 2, 1), fill=False, ec="C3", lw=1.2)
bb = box(fig, t, 0, -1, 5, 3)
for y, lw in ((bb.y1, 1.2), (box(fig, t, 0, 0).y0, 0.6), (bb.y0, 1.2)):
    fig.add_artist(
        plt.Line2D([bb.x0, bb.x1], [y, y], lw=lw, color="k", transform=fig.transFigure)
    )
b4 = box(fig, t, 4, -1, 4, 3)
fig.add_artist(
    plt.Line2D(
        [b4.x0, b4.x1],
        [b4.y0, b4.y0],
        lw=0.5,
        ls="--",
        color="0.4",
        transform=fig.transFigure,
    )
)
save(fig, "highlights")

# 7 link to chart
fig = plt.figure(figsize=(6, 2.2))
cax = fig.add_axes([0.58, 0.12, 0.38, 0.78])
cols = [f"C{i}" for i in range(5)]
cax.barh(range(5)[::-1], VALS[:, 3], color=cols, height=0.6)
cax.set_yticks([])
cax.spines[["top", "right", "left"]].set_visible(False)
tax = fig.add_axes([0.02, 0.12, 0.42, 0.78])
tax.axis("off")
t = tax.table(
    cellText=[[f"{v:.1f}"] for v in VALS[:, 3]],
    rowLabels=ROWS,
    colLabels=["2025"],
    loc="center",
    edges="open",
    cellLoc="right",
)
t.set_fontsize(8)
t.scale(1, 1.5)
fig.canvas.draw()
for i in range(5):
    bb = box(fig, t, i + 1, -1)
    rect(
        fig,
        Bbox.from_bounds(bb.x0 - 0.015, bb.y0 + bb.height * 0.3, 0.01, bb.height * 0.4),
        color=cols[i],
    )
    bb = box(fig, t, i + 1, 0)
    fig.add_artist(
        ConnectionPatch(
            ((bb.x1 + 0.005), (bb.y0 + bb.y1) / 2),
            (0, 4 - i),
            "figure fraction",
            "data",
            axesB=cax,
            color="0.6",
            lw=0.6,
            ls=":",
        )
    )
save(fig, "link-to-chart")
print(sorted(p.name for p in OUT.iterdir()))
