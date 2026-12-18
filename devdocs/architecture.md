# Architecture

## Docs

Sphinx with sphinx-gallery and the pydata-sphinx-theme. `docs/conf.py` holds the configuration. Pages in `docs/*.md` are Markdown (myst-parser); `docs/api.md` renders the docstrings with autodoc and numpydoc. Build: `uv run sphinx-build -W --keep-going -b html docs docs/_build/html` (strict: a warning fails the build). `.github/workflows/docs.yml` runs the same build and deploys `docs/_build/html` to GitHub Pages on a push to main.

## Gallery

sphinx-gallery (`docs/conf.py` → `sphinx_gallery_conf`) runs every `plot_*.py` under `examples/` recursively and writes the pages to `docs/auto_examples/` (generated, gitignored). One subfolder is one section; sections sort by folder name, examples within a section by file name (`FileNameSortKey`).

### Where files go

| Example | Directory |
|---|---|
| Layers on a table (shading, spans, shapes, arrows, text) | `examples/layers/` |
| Layout core (selections, transforms) | `examples/layout_core/` |
| Placement (`loc`, `iloc`, `cells`, inserted rows) | `examples/placement/` |
| Headers | `examples/headers/` |
| Row labels | `examples/rows/` |
| pandas Styler | `examples/styler/` |
| Integration with a table back end (blume, plottable) | `examples/integrations/` |
| Known limitation or caveat | `examples/known_limitations/` |

A new section from design note section 14 (Placement, Charts in cells, Alignment, One-call tables) gets its own folder. Every folder under `examples/` needs a `GALLERY_HEADER.rst`: sphinx-gallery leaves a folder without one out of the gallery. Its text is the section intro: a title underlined with `-` (the root `examples/GALLERY_HEADER.rst` with `=`), then one paragraph.

### Data and look (owner, 2026-12-18)
- Use made-up, neutral data with varied themes (shop sales, city weather, a sports league, lab readings, random numbers from a seeded `rng`).
- Thumbnails are cards of 400 x 280 px (aspect about 1.4). The thumbnail figure (the first, or the one named by `# sphinx_gallery_thumbnail_number = N`) has an aspect between 4:3 and 3:2, e.g. `figsize=(6, 4.2)`, and a small table (at most about 6 columns and 8 rows) that fills it. Show wide tables in a later figure.
- An example is self-contained: copied alone, it runs. It imports only installed packages and top-level `mpltablelayers` names (`import mpltablelayers as mtl`), no helper module from `examples/` and no `mpltablelayers.<module>`. `tests/test_examples_self_contained.py` checks this.
- An example should look finished: readable font size, no clipped text, little empty space around the table.

### File names
- `plot_<N>_<short_slug>.py`: numbered, for ordered examples. Use the number prefix when order matters.
- `plot_<short_slug>.py`: un-numbered, for showcase examples.

### File structure

All text is reST, not Markdown: sphinx-gallery copies the docstring and the text cells into a generated `.rst` page.

```python
"""
<Page title: the gallery card title and the H1 heading>
=======================================================

<One or two sentences on what this example shows.>
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

# %%
# Sub-heading
# -----------
# Text of the cell.

# ... plotting code ...

_ = plt.tight_layout()
```

1. The module docstring comes first: the title, underlined with `=` as long as the title, then the text.
2. A `# %%` line goes directly before the imports. Further `# %%` lines start new cells; their comment lines are the cell text, and a line underlined with `-` is a sub-heading.
3. The last line is `_ = plt.tight_layout()`, in a cell that draws a figure: in a cell without one it adds an empty figure.
4. No `plt.show()`: sphinx-gallery captures the figures itself.
5. Figure size as in "Data and look": between 4:3 and 3:2, e.g. `figsize=(6, 4.2)`.
6. Each cell that draws a figure builds it completely: sphinx-gallery saves and closes the figures at the end of each cell, so a layer added in a later cell does not show. A later cell starts a new figure.
7. A cell's last line must not be a bare call that returns an object, or assign it to `_`. (`capture_repr` is off in `docs/conf.py`, so it would not be printed, but the habit keeps examples portable.)

### Docstring prose
- First line after the title: one declarative sentence that states the feature.
- Parameter and function names in double backticks, e.g. ``` ``zorder`` ```.
- An example of a pure module says what today's code draws and what waits for the `Table` object.
- Known-limitation files may use reST sub-headings (`Workarounds` underlined with `-`).
