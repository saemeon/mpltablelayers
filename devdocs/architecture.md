# Architecture

## Public interface

- Every public name is importable from `mpltablelayers`; modules are internal.
- A public function whose first parameter is a selection or a table also exists as a method of the same name: `mtl.shade(sel)` is `sel.shade()`, `mtl.align_below(t, ax)` is `t.align_below(ax)`. The method is a one-line delegate that imports the module inside it. `tests/test_public_api.py` checks this. Exceptions: `selection_transform` (the property `Selection.transform`), `map_cells` (its first parameter is the layer) and the short `Table.plot` for `plot_column`. (owner, 2026-12-18)

The pandas Styler stays apart (owner, 2026-12-18): `styler.py` reads a Styler, `_styled.py` applies what it read through `Selection.set`. Selections (`where`), the layers and the highlight family do not import or know about the Styler.

Layers that draw on the box of a selection (`shade`, `outline`, `rule`, `annotate`, `add_badge`) take `per=`: `"block"` (default; one shape per rectangular block of adjacent cells, taken in reading order), `"cell"`, `"box"` (the bounding box, gaps included), and for `outline` also `"region"` (the stepped outer border). Title and empty rows do not split a block. Ask the owner before adding a value. (owner, 2026-12-18)

Names form families by their first word, so they sort together in autocompletion and on the API page (owner, 2026-12-18):
- `add_*` adds a new, separate object to the table: an axes, a note, a footnote, a bracket, a badge, a colour key, a connection (as `Figure.add_axes`).
- A plain verb draws on the box of the selected cells: `shade`, `outline`, `rule`, `span`, `annotate`, `heat`.
- A plural noun draws one mark in each cell by its value: `data_bars`, `icons`, `delta_arrows` (as `Axes.bar`, `Axes.errorbar`).
- `highlight_*` shades each cell whose value meets a condition, with the names and `axis` of pandas' `Styler`: `highlight_max`, `highlight_min`, `highlight_between`, `highlight_null`. Each is `Selection.where` with a condition, then one patch per cell.
- Other families: `align_*`, `cell_*` (chart functions for `plot_column`), `expand_*` and `breaks_*` (header expanders). A new name joins a family where it fits.

Each verb has a natural mode, stated in one sentence ("Natural mode: ...") at the top of its docstring (owner, 2026-12-18: `per=` is the one switch; no `sel.each` proxy):
- Per cell, no `per=`: `set`, `heat`, `map_cells`, `data_bars`, `icons`, `delta_arrows`, `highlight_*`, `plot_column`, `add_footnote`, `add_color_key`.
- Per group, no `per=`: `span`, `add_bracket`, `add_axes`, `add_row_axes`, `add_column_axes`, `add_connection`. `span` and `add_bracket` raise a `TypeError` on `per=`, since their `**props` would take it; `span` also raises on a selection with gaps, while `add_bracket` spans the gaps.
- Switchable with `per=` (default `"block"`): `shade`, `outline`, `rule`, `annotate`, `add_badge`. On a rectangle every value but `"cell"` draws the one shape it drew before `per=`.

## Selection engine and verbs (load-bearing, owner 2026-12-18)
- The package is a selection engine plus verbs. The engine (`_select/`) turns a key into drawn cells: a frozen `Cells` of positions. `grid.Selection` subclasses `Cells`, binds it to a drawn table and adds a transform that follows the layout. Verbs (`set`, the layers, the chart links) act on a selection.
- The engine imports pandas and numpy only, and nothing from the parent package, so it can become a package of its own (owner via chartbridge, 2026-12-18). `tests/test_select_engine.py` imports it with an empty stand-in for `mpltablelayers` and checks that no matplotlib module loads.
- Keys mirror pandas: labels, masks, functions of `t.data`, `pd.col` expressions. Where pandas has no answer (row-index levels, header levels) the engine extends the same vocabulary, not a new one.
- Verbs see only positions, never keys; the engine never draws. A new way to select then works with every verb, and a new verb with every selection. The one shared rule for verbs is how they draw on a selection with gaps (`per=`).
- Input adapters (the Styler) apply through public verbs (`Selection.set`); nothing in the engine or the verbs knows them.

## Modules of the engine

| Module | Holds |
|---|---|
| `_select/spec.py` | `TableSpec`, `Region`, `Track`: what is drawn where |
| `_select/headers.py`, `_select/rows.py` | `HeaderLayout`, `RowLayout` (pure layouts), the header and row styles and presets as data |
| `_select/periods.py` | Periods read from column labels, for the header expanders |
| `_select/cells.py` | `Cells`: positions, `rows`, `cols`, `blocks()`, `iter_cells()`, `\|`, `&`, `-`, `where(cond, data)` |
| `_select/keys.py` | Selectors `loc`, `iloc`, `cells`, `rows`, `header`, `labels`, `titles`, `body`, each `(spec, key, data=None) -> Cells` (`body` takes no key); `Indexer(spec, select, data=None, wrap=None)` for the `x.loc[...]` syntax |
| `_select/pdcol.py` | Evaluation of functions and `pd.col` expressions on keys (private pandas API, `tests/test_pandas_col.py`) |
| `grid.py` | `Selection(Cells)`: bound to a `Table`, with `transform`, `values`, `set`, `where(cond)` and the verb methods |

`Table` makes its indexers with `Indexer(..., wrap=Selection._of)`, so `t.loc[...]` returns a bound `Selection`.

## Docs

Sphinx with sphinx-gallery and the pydata-sphinx-theme. `docs/conf.py` holds the configuration. Pages in `docs/*.md` are Markdown (myst-parser); `docs/api.md` renders the docstrings with autodoc and numpydoc. Build: `uv run sphinx-build -W --keep-going -b html docs docs/_build/html` (strict: a warning fails the build). `.github/workflows/docs.yml` runs the same build and deploys `docs/_build/html` to GitHub Pages on a push to main.

The figure at the top of `README.md` is `docs/assets/showcase.png`, drawn from the README's "Example" code by `tools/readme_figure.py`: run it after that code changes. `tests/test_readme.py` runs every Python block of the README.

For agents, the build also writes `llms.txt` (an index, llmstxt.org), `llms-full.txt` (all pages in one file) and a Markdown copy of each page (`page.html.md`, `page.md`), with the extension `sphinx_llm.txt` (sphinx-llm). Its Markdown builder warns "unknown node type" for nodes it skips (gallery images, abbreviations, numpydoc classifiers); a filter in `conf.py` drops only these warnings. The description at the top of `llms.txt` is `llms_txt_details` in `conf.py`: update it when the core API changes.

## Gallery

sphinx-gallery (`docs/conf.py` → `sphinx_gallery_conf`) runs every `plot_*.py` under `examples/` recursively and writes the pages to `docs/auto_examples/` (generated, gitignored). One subfolder is one section. Sections follow `subsection_order` in `docs/conf.py`, a tour from a first table to other back ends, then the import from a pandas Styler (owner, 2026-12-18: the docs lead with selections; the Styler is an import route, not a main way in); a new folder must be added there. Examples within a section sort by file name (`FileNameSortKey`). The scraper `docs/_scraper.py` saves each figure with `bbox_inches="tight"`, so the cards show little empty space.

### Where files go

| Example | Directory |
|---|---|
| A first table: `mtl.table`, `formats`, `t.artists`, cell texts | `examples/tables/` |
| Selections (`loc`, `iloc`, `cells`, `rows`, inserted rows, `transform`) | `examples/selections/` |
| Header styles and layouts | `examples/headers/` |
| Row labels and row styles | `examples/rows/` |
| pandas Styler | `examples/styler/` |
| Layers on a table (shading, spans, shapes, arrows, text, own layers) | `examples/layers/` |
| Charts in cells | `examples/charts_in_cells/` |
| Table aligned to an axes | `examples/alignment/` |
| Links to charts (axes on cell centres, colour keys, connectors) | `examples/chart_links/` |
| Integration with a table back end (blume, plottable) | `examples/integrations/` |
| Known limitation or caveat | `examples/known_limitations/` (add it to `subsection_order`) |

Every folder under `examples/` needs a `GALLERY_HEADER.rst`: sphinx-gallery leaves a folder without one out of the gallery. Its text is the section intro: a title underlined with `-` (the root `examples/GALLERY_HEADER.rst` with `=`), then one paragraph.

### Data and look (owner, 2026-12-18)
- Use made-up, neutral data with varied themes (shop sales, city weather, a sports league, lab readings, random numbers from a seeded `rng`).
- Thumbnails are cards of 400 x 280 px (aspect about 1.4). The thumbnail figure (the first, or the one named by `# sphinx_gallery_thumbnail_number = N`) has an aspect between 4:3 and 3:2, e.g. `figsize=(6, 4.2)`, and a small table (at most about 6 columns and 8 rows) that fills it. Show wide tables in a later figure.
- An example is self-contained: copied alone, it runs. It imports only installed packages and top-level `mpltablelayers` names (`import mpltablelayers as mtl`), no helper module from `examples/` and no `mpltablelayers.<module>`. `tests/test_examples_self_contained.py` checks this.
- One look across sections: `fontsize=11` for a table that fills its figure (10 in multi-panel figures); a light shade `#e3eef8`, accent blue `#4a7ab5` and accent red `#c0504d`; grey `0.75` for plain bars; titles of code keys in monospace.
- No example hides values by covering them (a black box or a span over the cells): in PDF and SVG the covered text stays in the file and can be copied. To leave a value out, leave it out of the data (`formats=`); the `span` docstring says so too. (owner, 2026-12-18)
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
- Known-limitation files may use reST sub-headings (`Workarounds` underlined with `-`).
