# mpltablelayers

Tables for matplotlib, built from layers.

mpltablelayers draws a pandas DataFrame as a matplotlib table. You select cells
by label or position, and put layers on them: shades, spans, outlines, rules,
notes. Each layer is a plain matplotlib artist that follows the cells.

## Install

```bash
pip install mpltablelayers
```

## Example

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

## Documentation

- Docs: [saemeon.github.io/mpltablelayers](https://saemeon.github.io/mpltablelayers/)
- Gallery: [saemeon.github.io/mpltablelayers/auto_examples](https://saemeon.github.io/mpltablelayers/auto_examples/index.html)
- Changes: [CHANGELOG.md](https://github.com/saemeon/mpltablelayers/blob/main/CHANGELOG.md)

## Licence

MIT
