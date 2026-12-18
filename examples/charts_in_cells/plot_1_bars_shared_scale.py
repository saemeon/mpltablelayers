"""
Bars with a shared scale
========================

``t.plot`` with ``cell_bar`` draws one bar per row. The bars share one scale, so
their lengths compare across rows. A second column shows the range of the daily
sales with ``cell_range``: from the lowest to the highest day, with a dot at the
mean.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

sales = pd.DataFrame(
    {
        "Sales (k)": [42.0, 35.5, 28.1, 19.4, 12.8, 7.3],
        "Share": [42.0, 35.5, 28.1, 19.4, 12.8, 7.3],
        "Daily (k)": [
            (0.9, 2.1, 1.4),
            (0.6, 1.9, 1.2),
            (0.5, 1.4, 0.9),
            (0.3, 1.1, 0.6),
            (0.2, 0.7, 0.4),
            (0.1, 0.5, 0.2),
        ],
    },
    index=["Bakery", "Produce", "Dairy", "Drinks", "Snacks", "Household"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(sales, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
t.artist.auto_set_font_size(False)
_ = t.plot("Share", mtl.cell_bar, pad=(-4, 0), color="#4a7ab5")
_ = t.plot("Daily (k)", mtl.cell_range, pad=(-8, 0), color="#6a6a6a")

_ = plt.tight_layout()
