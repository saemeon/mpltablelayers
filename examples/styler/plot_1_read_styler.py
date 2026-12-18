"""
Cell styles from a pandas Styler
================================

``read_styler`` reads what a pandas ``Styler`` computes: background and text colours,
bold and italic, alignment, number formats and hidden rows and columns.

It returns a ``StyledTable``: the data without hidden rows, the style of each styled
cell and the formatted texts. ``mtl.table`` takes the Styler itself and draws what
``read_styler`` reads (see "Draw a pandas Styler").
"""

# %%
import warnings

import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

# Mean monthly temperature in °C
data = pd.DataFrame(
    {
        "Oslo": [-4.3, -3.1, 0.4, 5.2],
        "Lisbon": [11.6, 12.4, 14.9, 16.1],
        "Cairo": [14.1, 15.6, 18.3, 22.4],
    },
    index=["Jan", "Feb", "Mar", "Apr"],
)
styler = (
    data.style.format("{:.1f}")
    .highlight_max(color="#c6efce")
    .map(lambda v: "color: #c00000" if v < 0 else "")
    .set_properties(subset=["Oslo"], **{"font-weight": "bold"})
    .set_properties(subset=pd.IndexSlice["Feb", :], **{"font-style": "italic"})
    .map_index(lambda v: "font-weight: bold; background-color: #dbe6f2", axis=1)
    .hide(["Mar"])
)

# %%
# The read styles
# ---------------
# Cells count from 0 in the shown data: "Mar" is hidden, so "Apr" is row 2. The
# header row is row -1.

styled = mtl.read_styler(styler)
print(styled.data, end="\n\n")
for (row, col), style in sorted(styled.cells.items()):
    print((row, col), style)
print("\ntexts:", styled.texts)

# %%
# CSS that a table does not draw
# ------------------------------
# ``read_styler`` warns and lists such CSS in ``left_out``, e.g. a font size or the
# gradient of ``Styler.bar``.

with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    unread = mtl.read_styler(data.style.bar().set_properties(**{"font-size": "8pt"}))
print("left out:", unread.left_out)
print("warning: ", caught[0].message)

# %%
# Drawn
# -----
# ``mtl.table`` draws the same styles: fills, bold, italic, text colour and the
# formatted texts, without the hidden row.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(styler, ax=ax, bbox=(0, 0, 1, 1), fontsize=13)
