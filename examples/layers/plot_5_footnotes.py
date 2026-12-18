"""
Footnote marks
==============

``add_footnote`` puts a mark right after a cell's text and lists the note below
the table. Marks are numbered in reading order, whatever the order of the
calls, and the same note keeps one mark.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

rain = pd.DataFrame(
    {
        "Jan": [62, 48, 85, 31, 57],
        "Feb": [55, 41, 77, 29, 50],
        "Mar": [60, 45, 81, 35, 54],
        "Apr": [58, 52, 70, 40, 56],
    },
    index=["Hillford", "Lakeside", "Northgate", "Saltmarsh", "Mean"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(rain, ax=ax, bbox=(0, 0.3, 1, 0.7), edges="open", fontsize=11)
t.loc["Mean", :].rule("above")

# Notes below the table stack in the order added: the note list follows the
# source note.
t.add_note("Source: made-up readings.", pad=6)

# Body, label and header cells. The body note comes first in the calls, but
# the header cell comes first in reading order, so its mark is 1.
t.loc["Northgate", "Mar"].add_footnote("Gauge replaced in March.")
t.labels["Saltmarsh"].add_footnote("Station opened in January.")
t.header[0, "Apr"].add_footnote("April: provisional.")

# The same note on two cells keeps one mark; the mark colour is a text property.
t.loc[["Hillford", "Lakeside"], "Feb"].add_footnote("Snow, as water.", color="#c0504d")

_ = plt.tight_layout()

# %%
# Symbols and alignment
# ---------------------
# ``marks="symbols"`` gives \*, †, ‡. The mark is placed on the drawn text, so
# it follows a left-aligned, centred or right-aligned text and the font size.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(rain.iloc[:4, :3], ax=ax, bbox=(0, 0.25, 1, 0.75), fontsize=11)
t.header[0, :].shade("#e3eef8")
# t.artist is matplotlib's table: t.artist[row, col] is a drawn cell.
for col, ha in enumerate(["left", "center", "right"], start=1):
    t.artist[1, col].get_text().set_horizontalalignment(ha)
t.artist[3, 3].get_text().set_fontsize(16)

t.loc["Hillford", "Jan"].add_footnote("Left-aligned.", marks="symbols")
t.loc["Hillford", "Feb"].add_footnote("Centred.")
t.loc["Hillford", "Mar"].add_footnote("Right-aligned.")
t.loc["Northgate", "Mar"].add_footnote("Larger font.", color="#4a7ab5")

_ = plt.tight_layout()
