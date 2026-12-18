"""
Mathtext in cells
=================

Cell texts in ``$...$`` are drawn by matplotlib's mathtext, so formulas need no
LaTeX installation. Here ``shade`` marks every second row.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

formulas = pd.DataFrame(
    {
        "Formula": [
            r"$\bar{x} = \frac{1}{n}\sum_i x_i$",
            r"$s = \sqrt{\frac{1}{n-1}\sum_i (x_i - \bar{x})^2}$",
            r"$\hat{\beta} = (X^\top X)^{-1} X^\top y$",
            r"$R^2 = 1 - \frac{SS_{res}}{SS_{tot}}$",
        ]
    },
    index=["Mean", "Standard deviation", "OLS estimate", "R squared"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    formulas,
    ax=ax,
    header=mtl.booktabs,
    rows=mtl.indented_rows,
    bbox=(0, 0, 1, 1),
    fontsize=11,
    cellLoc="center",
)

# drawn rows 2 and 4: the header is drawn row 0; .cells includes the label column
for row in (2, 4):
    t.cells[row, :].shade(facecolor="#e3eef8")

_ = plt.tight_layout()
