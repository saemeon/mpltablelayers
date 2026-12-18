# Roadmap
Styled overlay layers (span cells, shading, multi-level headers) for matplotlib, blume and plottable tables.

## In progress
- [ ] [Outlines above cell borders](#outlines-above-cell-borders)
- [ ] [Connections between tables](#connections-between-tables)
- [ ] [Empty rows by key](#empty-rows-by-key)
## Todo
## Review
## Ideas
- Engine: a structural `GridLike` protocol in `_select/` (proposal to chartbridge, 2026-12-18, pending owner review): `index`, `columns`, `drawn_rows`, `drawn_cols` (tracks with `region: str`, `pos: int`), `title_labels`. The engine derives shape, region, data key and the level lookups from these with free functions; TableSpec gains `title_labels`. Lets chartbridge feed the engine without importing mpltablelayers.
- Engine: `Cells.rects()` for the shared block format with chartbridge (proposal, 2026-12-18, pending owner review): (row_start, row_stop, col_start, col_stop) on the drawn grid, 0-based, half-open, exact and disjoint, row-major; unlike `blocks()` it never covers unselected title or empty rows. A host mixin reads only `host.table_spec()` and `host.table_data()`.
- Engine: a second `TableSpec` constructor from a row index, a column index and plain title-row and empty-row lists, for hosts without a DataFrame (e.g. chartbridge). A thin classmethod; the dataclass constructor already takes no DataFrame. Waiting on the owner.
- Backends: blume's label pad is `fontsize * 0.7` used as pixels, so it changes with dpi (about 0.5 em at 100 dpi). From the label-pad worker.
- Layers: `square=True` (selection transform, `PatchLayer`) uses the longer side; an option for the shorter side would keep a circle inside a wide cell. From the gallery worker.
- Core: `set(text=...)` works because `text` is a `Text` property, but `set` does not document it; document it or add a cleaner way to write a label in an empty cell. From the chart-row worker.
- Gallery: `chart_links/plot_0_trend_across_rows.py` could use an empty chart row instead of a labelled "Trend" row. From the chart-row worker.
- Core: `Selection.values` gives None for header cells and for missing body values alike; a helper for "body cells with values" would save each feature from checking `spec.region`. From the highlight worker.

## Topics

### Release 0.2
Goal (owner, 2026-12-18): new features before the house-package port, which another session does. Each feature is a configuration of the base layers, in its own module, with a gallery example. The coordinator decides new public names (matplotlib/pandas vocabulary) and logs them; the owner reviews them in the gallery before 0.2.
Scope (owner, 2026-12-18): 0.2 also holds the layout control from a house-style wrapper built on 0.1.1 (14 points, items below). The release waits for all of them.

### Uses of the core
Owner (2026-12-18): expand the gallery and build what the ideas need, while 0.2 finishes; the owner reviews the docs later. Names decided by the coordinator (pandas and matplotlib vocabulary), logged.

### Ideas before 0.2
Owner (2026-12-18): build three ideas before 0.2; no hurry with the release.

#### Outlines above cell borders
done when: an outline (`outline`, `highlight_*` with `fill=False`, a rule where it applies) is visible over the cell borders without a negative `pad`, existing images unchanged except where an outline was hidden or needed the pad workaround
- [ ] Today patches sit below the cell edges (zorder 2.5), so an outline needs `pad=-3` to show.

#### Connections between tables
done when: `add_connection` can end at a cell of another table (a selection plus a point in its cell coordinates), following both layouts; the rank-change example uses it instead of the `add_column_axes` detour

#### Empty rows by key
done when: `t.rows`, `t.cells`-free selection of an empty row by its key works (e.g. `t.rows["_chart"]`), in the engine only; the chart-row example uses it instead of `t.cells[-1, ...]`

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
  - M14 (2026-12-18, after the engine-and-verbs design) a verb log for `__crawl__`: per applied verb, in order, its name, its properties, `per`, and the cell positions it resolved to at the last draw (never keys). chartir would keep it as an optional list on the Table node, next to the resolved per-cell styles (M3, still the contract); M12 becomes a replay of verbs. Owner to decide.
- [ ] Candidates: HTML (pandas Styler or great_tables), Excel (openpyxl, merged cells for spans), Plotly `go.Table`/Dash (no multi-level headers), interactive grids (Dash AG Grid, Tabulator: data exploration, a different job). Model: busdayaxis, a small module per library on one shared core.

### First release (0.1)
Goal (owner, 2026-12-18): a first release as fast as possible; minor releases may still break the API. The general-purpose table pieces live here. Decided: a table object built in steps, with `make_table` as a thin wrapper; keep the matplotlib, blume and plottable back ends; 0.1 holds all modules below. The gallery gets one section per module, each showing several configurations and use cases. Interface (owner, 2026-12-18): flat, everything public at the top level with clean names (e.g. `mtl.booktabs`, `mtl.expand_periods`), for discoverability; modules stay internal; the end goal, refactoring towards it is allowed. Design: `devdocs/design-table-object.md` (approved 2026-12-18); layers: `devdocs/brainstorm-layers.md` (accepted 2026-12-18). Name kept: mpltablelayers, tagline "Tables for matplotlib, built from layers".

### Release
