# mpltablelayers

**Tables for matplotlib, built from layers.** mpltablelayers draws pandas DataFrames as tables on [matplotlib](https://matplotlib.org/stable/api/table_api.html), [blume](https://github.com/swfiua/blume) and [plottable](https://github.com/znstrider/plottable). You select cells as in pandas, by label, position or condition, and put layers on them: shades, outlines, rules, data bars, footnotes, even small charts. Each selection knows where its cells sit and gives that as a matplotlib transform, so every layer is a plain matplotlib artist that follows its cells. See the [gallery](auto_examples/index.rst) for what you can draw, and [What is supported](status.md) for the status of each feature.

## Installation

```bash
pip install mpltablelayers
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

# Select by label, as DataFrame.loc, and shade the cells.
t.loc["Cheese", :].shade(facecolor="#fde8d8")

# Select by condition: a pd.col expression (pandas 3) or a function of t.data.
t.loc[pd.col("Q3") > 100, "Q3"].outline(edgecolor="C3", pad=-2)

# Keep the selected cells that meet a condition; one shape per block of cells.
t.loc[:, :].where(lambda d: d < 70).set(color="C3")

plt.show()
```

## Selections

`t.loc` and `t.iloc` take what pandas' `.loc` and `.iloc` take: labels, positions, slices, lists, boolean masks and functions of the data; `t.loc` also takes `pd.col` expressions, on data columns and row-index levels in the row position and on column levels in the column position. Selections combine with `|`, `&` and `-`. `t.cells` selects drawn cells, header rows included; `t.rows`, `t.header` and `t.labels` select whole rows, header cells and row labels. `Selection.where` narrows a selection by a condition, as pandas' `where`. On any selection, `set` changes the look of the cells, and the layers draw on them: `shade`, `outline`, `rule`, `heat`, `data_bars`, `add_footnote` and more.

The [gallery](auto_examples/index.rst) shows each part: selections, header and row styles, layers, charts in cells, tables aligned to an axes and other back ends. To draw an existing pandas Styler, see [Import a pandas Styler](styler.md).

```{toctree}
:hidden:

Gallery <auto_examples/index>
status
styler
api
```
