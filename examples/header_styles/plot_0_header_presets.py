"""
Header presets
==============

The presets ``booktabs``, ``plain_header``, ``boxed`` and ``grouped`` draw the same
two-level header in four ways. Pass one as ``header=`` to ``mtl.table``.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

columns = pd.MultiIndex.from_tuples(
    [("2024", "H1"), ("2024", "H2"), ("2025", "H1"), ("2025", "H2"), ("Total", "")]
)
sales = pd.DataFrame(
    [
        [412, 465, 438, 501, 1816],
        [298, 341, 322, 360, 1321],
        [156, 170, 188, 214, 728],
        [87, 95, 102, 99, 383],
        [64, 71, 69, 80, 284],
    ],
    index=["Coffee", "Pastries", "Sandwiches", "Juices", "Gift cards"],
    columns=columns,
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    sales,
    ax=ax,
    header=mtl.booktabs,
    rows=mtl.indented_rows,
    bbox=(0, 0, 1, 1),
    fontsize=11,
)
t.artist.auto_set_font_size(False)
_ = plt.tight_layout()

# %%
# All four presets
# ----------------
# ``plain_header`` draws one rule under the header, ``booktabs`` adds top,
# bottom and trimmed span rules, ``boxed`` draws a box around each header cell
# and ``grouped`` a line between the top-level groups.
presets = {
    "plain_header": mtl.plain_header,
    "booktabs": mtl.booktabs,
    "boxed": mtl.boxed,
    "grouped": mtl.grouped,
}
fig, axs = plt.subplots(2, 2, figsize=(11, 6))
for ax, (name, style) in zip(axs.flat, presets.items(), strict=True):
    ax.axis("off")
    ax.set_title(name, loc="left", fontsize=12)
    t = mtl.table(
        sales,
        ax=ax,
        header=style,
        rows=mtl.indented_rows,
        bbox=(0, 0, 1, 0.95),
        fontsize=10,
    )
    t.artist.auto_set_font_size(False)

_ = plt.tight_layout()
