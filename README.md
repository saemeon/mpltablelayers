[![PyPI](https://img.shields.io/pypi/v/mpltablelayers)](https://pypi.org/project/mpltablelayers/)
[![Python](https://img.shields.io/pypi/pyversions/mpltablelayers)](https://pypi.org/project/mpltablelayers/)
[![Docs](https://img.shields.io/badge/docs-saemeon.github.io%2Fmpltablelayers-blue)](https://saemeon.github.io/mpltablelayers/)
[![Tests](https://github.com/saemeon/mpltablelayers/actions/workflows/test.yml/badge.svg)](https://github.com/saemeon/mpltablelayers/actions/workflows/test.yml)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)

# mpltablelayers

Tables for matplotlib, built from layers.

mpltablelayers draws a pandas DataFrame as a matplotlib table. It reads
multi-level headers and indented row labels from the DataFrame's index. You select
cells by label or position, as in pandas, and put layers on them: shades, outlines,
data bars, footnotes, brackets, notes, even small charts. Each layer is a plain
matplotlib artist that follows its cells when the figure changes size.

![A table with two header levels, indented rows, shaded rows, data bars, an outline, a footnote and a bracket](https://raw.githubusercontent.com/saemeon/mpltablelayers/main/docs/assets/showcase.png)

**Full documentation at [saemeon.github.io/mpltablelayers](https://saemeon.github.io/mpltablelayers/)**

## Installation

```bash
pip install mpltablelayers
```

## Quick start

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
t = mtl.table(sales, ax=ax)

# Shade the data cells of one row.
t.loc["Cheese", :].shade(facecolor="#fde8d8")

plt.show()
```

## Example

The table at the top. A column MultiIndex gives the two header levels; a row
MultiIndex gives the indented rows. Each further line is one layer.

```python
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

# Sales of a made-up shop chain, in thousands
rows = pd.MultiIndex.from_tuples(
    [("North", None), ("North", "Bakery"), ("North", "Café"),
     ("South", None), ("South", "Bakery"), ("South", "Café")]
)
cols = pd.MultiIndex.from_tuples(
    [("2025", "H1"), ("2025", "H2"), ("2026", "H1"), ("2026", "H2"), ("Growth", "%")]
)
sales = pd.DataFrame(
    [[310, 342, 355, 389, 13.7],
     [180, 191, 196, 207, 8.4],
     [130, 151, 159, 182, 20.5],
     [205, 214, 201, 196, -8.4],
     [140, 146, 139, 131, -10.3],
     [65, 68, 62, 65, -4.4]],
    index=rows, columns=cols,
)

fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.axis("off")
t = mtl.table(sales, ax=ax, header=mtl.booktabs, rows=mtl.indented_rows,
              bbox=(0, 0, 1, 1), fontsize=11)

t.rows[("North", None)].shade(facecolor="#e3eef8")
t.rows[("South", None)].shade(facecolor="#e3eef8")
t.loc[:, ("Growth", "%")].data_bars(color="#a9c3e3")
t.loc[("North", "Café"), ("2026", "H2")].outline("ellipse", pad=2, edgecolor="#c0504d")
t.loc[("South", "Café"), ("2026", "H1")].add_footnote("Closed for six weeks.")
t.loc["South", :].add_bracket("right", "shrinking", outside=True)
t.add_note("Source: made-up data.", fontsize=9)

plt.show()
```

## What it provides

- **A table from a DataFrame or a pandas Styler:** `mtl.table(df, ax=ax)`. Header
  styles (`booktabs`, `boxed`, `grouped`) and row styles (`indented_rows`,
  `title_rows`) are presets; expanders such as `expand_periods` turn flat period
  or date columns into header levels.
- **Selections:** `t.loc` (labels), `t.iloc` (positions), `t.cells` (drawn
  cells) and `t.rows` (whole rows).
- **Layers on a selection.** The names form families:
  - a plain verb draws on the box of the cells: `shade`, `outline`, `rule`,
    `span`, `annotate`, `heat`;
  - a plural noun draws one mark per cell, by its value: `data_bars`, `icons`,
    `delta_arrows`;
  - `add_*` adds a separate object: `add_footnote`, `add_bracket`,
    `add_badge`, `add_note`, `add_axes`, `add_connection`.
- **Charts and alignment:** `t.plot_column` draws a sparkline or bar in each cell;
  `add_row_axes` puts an axes on the column centres; `align_below` and
  `align_beside` line a table up with a chart.
- **Back ends:** matplotlib's own table, [blume](https://github.com/swfiua/blume)
  and [plottable](https://github.com/znstrider/plottable).

Every function also exists as a method: `mtl.shade(sel)` is `sel.shade()`.

## Under the hood

A selection knows where its cells are, and gives that as a matplotlib transform:
`sel.transform` maps (0, 0) to the bottom left and (1, 1) to the top right of its
cells. One draw hook per table keeps the transform current when the figure, the
column widths or the fonts change.

Every layer is a plain matplotlib artist in that transform. So any matplotlib
artist can become a layer. On the table of the example:

```python
from matplotlib.patches import Rectangle

cafe = t.loc[("North", "Café"), :]
ax.add_patch(Rectangle((0, 0), 1, 1, transform=cafe.transform, fill=False, lw=2))
```

`annotate` and `ConnectionPatch` take the transform too, so they point at cells.
Fills, outlines and rules draw below the cell texts, so they do not hide values.
A saved PDF or SVG keeps every artist as a vector.

## Documentation

- Docs: [saemeon.github.io/mpltablelayers](https://saemeon.github.io/mpltablelayers/)
- Gallery: [saemeon.github.io/mpltablelayers/auto_examples](https://saemeon.github.io/mpltablelayers/auto_examples/index.html)
- For agents: [llms.txt](https://saemeon.github.io/mpltablelayers/llms.txt)
- Changes: [CHANGELOG.md](https://github.com/saemeon/mpltablelayers/blob/main/CHANGELOG.md)

## Licence

MIT
