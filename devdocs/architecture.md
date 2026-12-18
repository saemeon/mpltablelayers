# Architecture

## Gallery

The gallery plugin (`mkdocs.yml` → `plugins.gallery`) picks up every `.py` file under `examples/` recursively. Within a subsection it sorts by file name (`FileNameSortKey`).

### Where files go

| Example | Directory |
|---|---|
| Core feature | `examples/` |
| Gallery section (one per module, design note 14) | `examples/<section>/`, e.g. `examples/layout_core/` |
| Integration with a table backend | `examples/integrations/` |
| Known limitation or caveat | `examples/known_limitations/` |

Every folder under `examples/` needs a `README.md` (or `README.txt`): mkdocs-gallery aborts without one, and its text is the section intro.

### File names
- `plot_<N>_<short_slug>.py`: numbered, for ordered core examples. Use the number prefix when order matters.
- `plot_<short_slug>.py`: un-numbered, for showcase sub-galleries.

### File structure

```python
"""# <Page title: the gallery card title and the H1 heading>

<One or two sentences on what this example shows.>
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers

# ... plotting code ...

_ = plt.tight_layout()
```

1. The module docstring comes first. Its first line is `"""# <Title>`; mkdocs-gallery renders the `#` line as the page H1 and the card caption.
2. A `# %%` line goes directly before the imports. Further `# %%` lines start new cells; text after `# %%` becomes a sub-heading.
3. The last line is `_ = plt.tight_layout()`, so the gallery does not print `None`.
4. No `plt.show()`: the plugin captures figures itself.
5. `figsize=(8, 5)` for one table, `(10, 6)` for side-by-side comparisons.

### Docstring prose
- First line after the title: one declarative sentence that states the feature.
- Parameter names in double backticks, e.g. ``` ``zorder`` ```.
- Known-limitation files may use RST-style sub-headings (`Workarounds` underlined with `-`).
