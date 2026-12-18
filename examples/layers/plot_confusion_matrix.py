"""
Confusion matrix
================

``heat`` colours each count of a confusion matrix, and ``add_bracket`` names the
two axes of the matrix: the predicted class above the columns, the actual class
beside the rows. ``outline`` marks the cells on the diagonal, the right answers.

The counts are made up: a camera on a packing line sorts fruit into four kinds.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import Normalize

import mpltablelayers as mtl

kinds = ["Apple", "Pear", "Plum", "Cherry"]
counts = pd.DataFrame(
    [[182, 11, 4, 3], [14, 160, 6, 0], [3, 5, 121, 21], [1, 0, 17, 152]],
    index=kinds,
    columns=kinds,
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    counts, ax=ax, bbox=(0.2, 0, 0.8, 0.86), fontsize=11, cellLoc="center",
    edges="open",
)  # fmt: skip
# a scale up to twice the largest count keeps the fills light under the numbers
_ = t.loc[:, :].heat("Blues", norm=Normalize(0, 2 * counts.to_numpy().max()))
for kind in kinds:
    _ = t.loc[kind, kind].outline(edgecolor="0.3", linewidth=1)

_ = t.header[0, :].add_bracket(
    "above", "Predicted", depth=6, textprops={"fontweight": "bold"}
)
_ = t.loc[:, kinds[0]].add_bracket(
    "left", "Actual", outside=True, depth=6, textprops={"fontweight": "bold"}
)

_ = plt.tight_layout()
