# Roadmap
Styled overlay layers (span cells, shading, multi-level headers) for matplotlib, blume and plottable tables.

## In progress
- [ ] [Per cell or per group](#per-cell-or-per-group)
- [ ] [Selection coverage](#selection-coverage)
## Todo
- [ ] [Generic selection engine](#generic-selection-engine)
## Review
## Ideas
- Backends: blume's label pad is `fontsize * 0.7` used as pixels, so it changes with dpi (about 0.5 em at 100 dpi). From the label-pad worker.
- Links: `add_connection` ends only at a data point of an axes; joining two tables needs an `add_column_axes` detour. Let `to` take a selection plus a point in its coordinates. From the gallery worker.
- Layers: `square=True` (selection transform, `PatchLayer`) uses the longer side; an option for the shorter side would keep a circle inside a wide cell. From the gallery worker.
- Rows: select an empty row by its key (e.g. `t.rows["_chart"]`); today only `t.cells[-1, ...]` reaches it, since empty rows are not in `t.data`. From the chart-row worker.
- Core: `set(text=...)` works because `text` is a `Text` property, but `set` does not document it; document it or add a cleaner way to write a label in an empty cell. From the chart-row worker.
- Gallery: `chart_links/plot_0_trend_across_rows.py` could use an empty chart row instead of a labelled "Trend" row. From the chart-row worker.
- Layers: an outline from `highlight_*` or `outline` with `fill=False` sits below the cell borders (zorder 2.5), so it needs a negative `pad` to show; consider a higher default zorder for outlines. From the highlight worker.
- Core: `Selection.values` gives None for header cells and for missing body values alike; a helper for "body cells with values" would save each feature from checking `spec.region`. From the highlight worker.

## Topics

### Release 0.2
Goal (owner, 2026-12-18): new features before the house-package port, which another session does. Each feature is a configuration of the base layers, in its own module, with a gallery example. The coordinator decides new public names (matplotlib/pandas vocabulary) and logs them; the owner reviews them in the gallery before 0.2.
Scope (owner, 2026-12-18): 0.2 also holds the layout control from a house-style wrapper built on 0.1.1 (14 points, items below). The release waits for all of them.

### Uses of the core
Owner (2026-12-18): expand the gallery and build what the ideas need, while 0.2 finishes; the owner reviews the docs later. Names decided by the coordinator (pandas and matplotlib vocabulary), logged.

#### Selection coverage
done when: the extensions below work in the engine only (no verb changes), with tests worked out by hand and a gallery example; builds on "Selections by condition" (merged 2026-12-18)
- [ ] Level expressions on the row side: in `t.loc`, `t.rows`, `t.labels` and `where`, a `pd.col` name refers to a data column or a row-index level name (as `DataFrame.query`); a name that is both raises. Evaluated on `index.to_frame()`; unnamed levels are `0`, `1`, ...
- [ ] Level expressions on the header side: in `t.header` and the column position of `t.loc`, `pd.col` refers to the column level names, evaluated on `columns.to_frame()` (e.g. `t.header[:, pd.col("year") == "2026"]`). Functions keep pandas' meaning (they get `t.data`).
- [ ] Set operations on selections: `|`, `&`, `-`, as on `pandas.Index`; the result may have gaps (`per=` decides the shapes).
- [ ] Title rows by key (`t.titles["Fruit"]`, functions on title labels); header levels by name (`t.header["year", :]`); label cells of one level (`t.labels[rows, level]`).

#### Per cell or per group
done when: each verb's natural mode (per cell or per group) is stated in its docstring and in the name families; `annotate` and `add_badge` take `per=`; group-only verbs raise on `per="cell"`; `Selection.iter_cells()` yields single-cell selections; gallery shows `per=` on annotate
- [ ] `per=` on `annotate` and `add_badge` with the meanings of `shade` (default keeps today's behaviour on a rectangle).
- [ ] `span`, `add_bracket` stay group-only; per-cell verbs (`set`, `heat`, `data_bars`, ...) need no `per=`.
- [ ] `Selection.iter_cells()` (engine; given to the selection coverage worker, as `grid.py` is its file).
- [ ] Owner (2026-12-18): no `sel.each` proxy; `per=` is the one switch, `iter_cells` the plain loop, `map_cells` the shortcut.

#### Generic selection engine
done when: a private subpackage (e.g. `_select/`) holds `TableSpec`, the header and row layouts and all key resolution, imports no matplotlib (a test checks `sys.modules` in a fresh interpreter), and returns a plain cell set that the matplotlib `Selection` wraps; public API and gallery images unchanged
- [ ] Owner (via chartbridge, 2026-12-18): build the engine generic inside mpltablelayers so chartbridge's Table could use it later; extract to a package only later. Estimate sent to chartir: about 1,200 lines of pandas-only code (`_spec.py`, `headers.py`, `rows.py`, key resolution in `grid.py`), mostly moving code.
- [ ] Interface sketch: `TableSpec.from_frame`, `Cells` (positions, `blocks`, `iter_cells`, `|`, `&`, `-`, `where`), selectors `loc`, `iloc`, `rows`, `labels`, `header`, `titles`, `cells`, `body`, and `Indexer` for the `x.loc[...]` syntax. Dependency: pandas.
- [ ] Starts after "Selection coverage" and "Per cell or per group" are merged (both edit `grid.py`).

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
