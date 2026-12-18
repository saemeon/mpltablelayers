# Roadmap
Styled overlay layers (span cells, shading, multi-level headers) for matplotlib, blume and plottable tables.

## In progress
- [ ] [Sizes in points at draw](#sizes-in-points-at-draw)
## Todo
## Review
## Ideas
- Rows: an empty row at the end of the data is dropped, so it cannot hold a chart row under the table (the natural use of `add_row_axes`); today a labelled row with blank `formats` does it. From the chart-links worker.
- Gallery: a test that each example's built page has one image per figure; splitting one figure over several `# %%` cells silently loses later layers. From the chart-links worker.
- Layers: brackets and badges are tested on matplotlib only, not on plottable. From the brackets worker.
- Docs: `devdocs/design-table-object.md` still describes the old helpers (module table, `make_table` as a thin wrapper); mark it as history or update it to `mtl.table`. From the hard-cut worker.
- Layers: `map_cells` skips cells without a value, so a missing value in a selection stays unshaded; a keyword such as `skip_missing=False` would draw on them too. Public API, so not built. From the layers worker.
- Layers: `sel.transform` is the union box, so one patch on a selection that skips title or empty rows also covers them; a per-cell form (`map_cells`) is the answer, and the gallery should show it. From the placement worker.

## Topics

### Release 0.2
Goal (owner, 2026-12-18): new features before the house-package port, which another session does. Each feature is a configuration of the base layers, in its own module, with a gallery example. The coordinator decides new public names (matplotlib/pandas vocabulary) and logs them; the owner reviews them in the gallery before 0.2.
Scope (owner, 2026-12-18): 0.2 also holds the layout control from a house-style wrapper built on 0.1.1 (14 points, items below). The release waits for all of them.

#### Sizes in points at draw
done when: row heights and column widths are kept in points or em and laid out at each draw; a pixel test after a resize and after an axes height change passes
- [ ] Row heights in points, laid out at draw; today they are axes fractions from `_approx_text_height` at build, so a later axes height change squashes the rows (point 14).
- [ ] A row with multi-line label or cell texts grows; the wrapper scales such rows by 1 + 0.75 * (lines - 1) (point 9).
- [ ] Data columns share the axes width, with the label columns on top; today each drawn column gets 1/n, label columns counted in (point 1).
- [ ] The label-column fit also shrinks, or `label_width=` (em) fixes it; today it only grows (point 2; was an idea).
- [ ] Column widths in em or points that stay fixed on resize (was an idea).
- [ ] `set(height=)` reads its base from a row that `set` has not touched, and `align_below` sets cell heights itself, so the base differs after `align_below`; take the row heights recorded in `Table._row_heights` over here. From the Selection.set worker.
- [ ] The `pad` of a title text is a fraction of the first column's width; give text pads in em or points. From the title-rows worker.

### Other table outputs
After 0.2 (owner, 2026-12-18). Besides the matplotlib figure, export a table to other tools; the house-package exporter comes first.

#### Table outputs design
done when: a design note in `devdocs/` names the targets, what each export covers, and the internal description of the table they read; approved by the owner
- [ ] Scope (owner, 2026-12-18): an export covers structure and cell styling (headers, spans, title rows, notes, footnotes, `Selection.set` properties). Layers (brackets, connection lines, charts in cells, data bars) may be rudimentary or left out: going beyond other tools is why the library is built on matplotlib.
- [ ] The internal description of the table (`TableSpec`, `HeaderLayout`, `RowLayout`, the recorded `set` properties and sizes) stores whatever an export can use.
- [ ] Keep each cell's value next to its formatted text in that description, so an export writes numbers, not only strings (`t.data` holds the values today; the drawn texts sit in the cells). Request from the chartir design (2026-12-18): chartir reads a table as a node next to charts; its list of needs follows from the session "Tables in chartir with mpltablelayers" (`~/Git/chartbridge`).
- [ ] chartir's needs (proposal, not yet approved by the owner; design in `~/Git/chartbridge`, branch `claude/tables-design-2b3eb5`, `devdocs/design-tables.md` section 6, 2026-12-18). chartir reads a table as a Table node; layers are out of scope but must be claimed so they are not read as chart marks:
  - M1 one container per table with the table artist and all layer artists; its `__crawl__` returns a chartir Table (chartbridge imported inside it, optional).
  - M2 per body cell the drawn text and, where known, the format string (`formats`, Styler format), next to `t.data`.
  - M3 per drawn cell the resolved style as data (fill, edges, text colour, font size and family, weight, style, alignment, indent), one record that `Selection.set`, the Styler and the presets write into.
  - M4 spans as data (HeaderLayout spans, span texts) with their drawn rectangles.
  - M5 the `TableSpec` regions documented as stable (header, title, empty, label, body).
  - M6 the row level of each body row; indent unit em.
  - M7 column keys kept as given (holds today).
  - M8 footnotes as data: mark, text, cells.
  - M9 markup runs of each text (bold, italic, super/subscript, line breaks).
  - M10 a gid on the table artist, or `gid=` on `mtl.table`.
  - M11 linking cell axes and shapes to cells: out of scope for now.
  - M12 optional: a writer from a chartir Table back to an mpltablelayers Table.
  - M13 the 0.2 size record readable: each drawn row height and column width (points), font size, indent unit, table box in figure fractions, at the last draw.
- [ ] Candidates: HTML (pandas Styler or great_tables), Excel (openpyxl, merged cells for spans), Plotly `go.Table`/Dash (no multi-level headers), interactive grids (Dash AG Grid, Tabulator: data exploration, a different job). Model: busdayaxis, a small module per library on one shared core.

### First release (0.1)
Goal (owner, 2026-12-18): a first release as fast as possible; minor releases may still break the API. The general-purpose table pieces live here. Decided: a table object built in steps, with `make_table` as a thin wrapper; keep the matplotlib, blume and plottable back ends; 0.1 holds all modules below. The gallery gets one section per module, each showing several configurations and use cases. Interface (owner, 2026-12-18): flat, everything public at the top level with clean names (e.g. `mtl.booktabs`, `mtl.expand_periods`), for discoverability; modules stay internal; the end goal, refactoring towards it is allowed. Design: `devdocs/design-table-object.md` (approved 2026-12-18); layers: `devdocs/brainstorm-layers.md` (accepted 2026-12-18). Name kept: mpltablelayers, tagline "Tables for matplotlib, built from layers".

### Release
