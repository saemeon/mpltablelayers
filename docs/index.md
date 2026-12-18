# mpltablelayers

**Tables for matplotlib, built from layers.** mpltablelayers draws tables from pandas DataFrames on [matplotlib](https://matplotlib.org/stable/api/table_api.html), [blume](https://github.com/swfiua/blume) and [plottable](https://github.com/znstrider/plottable). Its core idea is a layout core that keeps where each selection of cells sits and exposes it as a matplotlib transform. Every element on the table (a shade, a shape, a rule, a text, an arrow, an axes) is a plain matplotlib artist placed in that transform, so each element stays small and you can add your own with matplotlib alone. See the [gallery](auto_examples/index.rst) for what you can draw, and [What is supported](status.md) for the status of each feature.

## Installation

```bash
pip install mpltablelayers
```

To draw a pandas Styler (`df.style`), install the `styler` extra; pandas needs jinja2 for `.style`:

```bash
pip install "mpltablelayers[styler]"
```

## Quickstart

```python
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

sales = pd.DataFrame(
    {"Q1": [120, 85, 64], "Q2": [135, 92, 58], "Q3": [128, 110, 71]},
    index=["Bread", "Cheese", "Coffee"],
)

fig, ax = plt.subplots(figsize=(4, 2))
ax.axis("off")
t = mtl.table(sales, ax=ax, header=mtl.booktabs)

# Shade the data cells of one row.
t.loc["Cheese", :].shade(facecolor="#fde8d8")

plt.show()
```

See the [gallery](auto_examples/index.rst) for each part: selections, header and row
styles, a pandas Styler, layers, charts in cells and tables aligned to an axes.

```{toctree}
:hidden:

Gallery <auto_examples/index>
status
api
```
