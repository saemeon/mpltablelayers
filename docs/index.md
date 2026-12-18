# mpltablelayers

**Tables for matplotlib, built from layers.** mpltablelayers draws tables from pandas DataFrames on [matplotlib](https://matplotlib.org/stable/api/table_api.html), [blume](https://github.com/swfiua/blume) and [plottable](https://github.com/znstrider/plottable). Its core idea is a layout core that keeps where each selection of cells sits and exposes it as a matplotlib transform. Every element on the table (a shade, a shape, a rule, a text, an arrow, an axes) is a plain matplotlib artist placed in that transform, so each element stays small and you can add your own with matplotlib alone. See the [gallery](auto_examples/index.rst) for what you can draw today, and [What is supported](status.md) for the status of each feature on the way to the first release.

## Installation

mpltablelayers is not on PyPI yet. Install it from GitHub:

```bash
pip install git+https://github.com/saemeon/mpltablelayers
```

## Quickstart

```python
import matplotlib.pyplot as plt
import pandas as pd
import mpltablelayers

df = pd.DataFrame({"A": [1, 2], "B": [3, 4]})

fig, ax = plt.subplots(figsize=(4, 2))
ax.axis("off")
table = ax.table(cellText=df.values.tolist(), colLabels=df.columns.tolist(), loc="center")

# shade the first data row
mpltablelayers.add_table_multispan_cell(table, y0x0=(1, 0), width=2, height=1, facecolor="#d4e6f1")
plt.tight_layout()
plt.show()
```

## Hierarchical headers

`resolve_header_spans` analyzes a `pd.MultiIndex` and returns `HeaderSpan`
objects describing which columns should be merged at each level.
`add_hierarchical_header` creates styled `SpanCell` overlays from those spans:

```python
import mpltablelayers as mtl

columns = pd.MultiIndex.from_tuples([
    ("Revenue", "Q1"), ("Revenue", "Q2"),
    ("Costs", "Q1"), ("Costs", "Q2"),
])

fig, ax = plt.subplots()
ax.axis("off")

header_rows = [[""] * 4] * columns.nlevels
data = [["100", "120", "80", "90"], ["110", "130", "85", "95"]]
table = ax.table(cellText=header_rows + data, cellLoc="right", loc="upper left")

mtl.add_hierarchical_header(
    table, columns,
    default_properties={"facecolor": "lightblue", "text_props": {"weight": "bold"}},
    label_properties={"Costs": {"facecolor": "lightyellow"}},
)
plt.show()
```

## Property dictionaries

All `apply_table_*` functions accept a property dictionary:

| Key | Effect |
|-----|--------|
| `text_props` | Forwarded to `cell.set_text_props(**text_props)` |
| `pad` | Sets `cell.PAD` |
| `height_scaling` | Multiplies current cell height |
| `visible_edges` | Sets `cell.visible_edges` |
| `custom_modifiers` | List of callables invoked with the cell |
| Any other key | Forwarded to `cell.set(**kwargs)` |

See the [Examples](auto_examples/index.rst) gallery for focused demonstrations of each feature.

```{toctree}
:hidden:

Gallery <auto_examples/index>
status
api
```
