# Design note: the table object

Status: approved by the owner, 2026-12-18, and built. Read it as history where it plans the old helpers: the module table (section 3), `make_table` as a thin one-call wrapper (sections 3, 11, 14, 15) and the functional forms for raw tables (section 8). The entry point is `mtl.table` (`Table`, `Table.wrap`); the public interface is flat, see `devdocs/architecture.md`.

Priority (owner): a first release as fast as possible. Minor releases may still break the API.

Sources, read on 2026-12-18: this repo's `src/mpltablelayers/`, `~/Git/plottable/plottable/`, `~/Git/blume/blume/table.py`, `~/Git/interceptor-registry/src/`.

## 0. Core principle (owner, 2026-12-18)

A generic layout core, and elements that ride on it. The core does one job: it keeps where each selection sits (the layout), live through one layout hook per table, and exposes that as a matplotlib transform (`Selection.transform`; (0, 0) bottom left, (1, 1) top right of the selection). Every element (shade, shape, rule, text, axes, connector) is a plain matplotlib artist placed in that transform. So each element stays small, and a user adds an element of their own with matplotlib alone, for example `ax.add_patch(Rectangle((0, 0.2), 0.5, 0.6, transform=sel.transform))` or `ax.annotate("note", xy=(0.5, 1), xycoords=sel.transform)`. The base layers of `devdocs/brainstorm-layers.md` (section 2.2) are thin helpers on this core, not a second mechanism. Reason: the brainstorm checked on matplotlib 3.11.2 that `annotate` and `ConnectionPatch` accept a Transform, so this one piece makes every matplotlib annotation tool work on cells.

## 1. Goal

mpltablelayers holds the general-purpose table pieces for matplotlib. The gallery shows each piece in several configurations.

## 2. Three layers

```
DataFrame or Styler
   │  pure: pandas and stdlib only, no matplotlib
   ▼
TableSpec ── grid (where each key is drawn), header block, row-label block, texts, styles
   │  back end: builds or wraps the table artist
   ▼
Table ── .loc / .iloc / .cells selections → properties, layers, cell axes; alignment
```

- **TableSpec** is a frozen dataclass. It says what is drawn where, in plain Python. It is testable without a figure, and it is a record of the structure that an export can read.
- **Back end** turns a spec into an artist (matplotlib, blume) or wraps an existing one (plottable), and tells the rest where each drawn cell is.
- **Table** is the public object. It holds the spec, the back end and the artist, and every later call goes through it.

Reason: with a spec, the structure exists once.

## 3. Modules

History: the plan before the build. The modules now are flat files in `src/mpltablelayers/` (`_table.py`, `_backend.py`, `_spec.py`, `layers.py`, ...), with no `backends/` folder, no `table.py` and no `make_table`. Use `mtl.table`.

| Module | Content | Source |
|---|---|---|
| `_spec.py` | `TableSpec`, `Region`, the grid mapping | – |
| `grid.py` | selection: `.loc`, `.iloc`, `.cells`, `Selection` | – |
| `headers.py` | `HeaderLayout` (pure), `HeaderStyle`, presets, break rules | here: `resolve_header_spans`, `add_hierarchical_header` |
| `rows.py` | `RowLayout` (pure), `RowStyle`, presets | – |
| `styler.py` | `read_styler` → `StyledTable` | – |
| `layers.py` | `SpanCell`, shading, `CellEllipse`, arrows | here: `table.py`, `annotations.py`, `plottable_compat.py` |
| `cellaxes.py` | an axes over a cell; plot functions | plottable `SubplotCell`, `plots.py` |
| `align.py` | a table aligned to an axes | – |
| `backends/` | `matplotlib.py` (also blume), `plottable.py` | new |
| `table.py` | `Table`, `table()`, `make_table()` | new; `make_table` replaces today's |

`utils.py`: keep only what the modules use (kwargs filtering, LaTeX detection). The survey found `flatten_list_of_lists`, `filtered_call`, `ExtendedBbox`, `PrintableEnum`, `strip_lang_suffix`, `_patch_method` and `MethodProxy` unused; they go.

## 4. Placement

### 4.1 Regions instead of shifted ints
The drawn grid has named regions. Rows: `header` (one per level), `title`, `empty`, `body`. Columns: `label` (one per label column), `empty`, `body`. The spec maps every data key to its drawn cell, and every drawn cell to its region and data key (or none).

- Option A (matplotlib): header rows are drawn rows 0..n-1, data rows follow; negative ints address header rows, col -1 the label column.
- Option B (blume): header rows outside the data indices (row -1).
- Option C: regions, and drawn ints only in one place (`.cells`).
- **Decided (owner): C.** Data positions then never shift when a title or empty row is inserted, and no negative-int convention is needed.

### 4.2 Three selectors, as pandas has
```python
t.loc["Services", "2025"]          # data labels (any pandas key: tuple, slice, list, mask)
t.iloc[3, 0]                       # data positions, as in the DataFrame
t.cells[5, 1]                      # drawn positions, header and inserted rows included
t.header[0, "2025"]                # header level 0 above column "2025"
t.labels["Services"]               # the row-label cell(s) of a row
```
Each returns a `Selection`: a set of drawn cells plus the data keys behind them. Its methods: `set(**props)`, `shade(**props)` (a layer behind), `span(**props)` (one cell over the rectangle), `add_patch(kind, **props)` (`"ellipse"`, `"circle"`, `"box"`, `"round"`), `annotate(text, ...)` (as matplotlib's), `add_axes(pad=)`, `transform` (section 0), `values` (the DataFrame values), `positions` (the drawn positions).

- The rule "an int is a drawn position" is `.cells`. `.loc` follows pandas: ints are labels if the index holds ints.
- A key drawn more than once (repeated row keys, see 4.3) selects all its cells; `Selection.one()` raises if there is not exactly one.
- `Selection.set` takes the property dict of today (`text_props`, `pad`, `height_scaling`, `visible_edges`, `custom_modifiers`, any `Cell.set` keyword).

### 4.3 Repeated keys and empty rows
Repeated row keys, the `"_"` marker label that is not drawn, empty rows standing in the data (`("_", None)` without values), fillers None/NaN/"" (section 6). These are rules of `rows.py`; the spec records them.

## 5. Headers

`headers.py` has a pure part and a drawing part.

- **`HeaderLayout.from_columns(columns, *, expand=None, breaks=None, spanning=True)`** → levels × columns texts and `HeaderSpan`s.
  - `expand(columns) -> MultiIndex`: turns flat columns into levels. The data keys stay as they are; only the drawn header changes.
  - `breaks(columns) -> list[int]`: where an upper-level span breaks, on top of the parent rule (a parent change always breaks). Explicit keys (`break_header_span`) stay as a list.
- **Built-in expanders** (owner, 2026-12-18: generic helpers for typical column types):
  - `expand.periods(fmt=None)`: `pd.Period` columns. Quarters and months get the year above (`("2025", "Q1")`, `("2025", "Jan")`), weeks and days likewise with their own format; a year stays one level (`("2025", "")`); another label keeps its text on the upper level (`("Weights", "")`).
  - `expand.datetimes(levels=("year", "month"), fmt=None)`: `Timestamp` columns, the same with chosen calendar levels (year / quarter / month / day).
  - `expand.intervals(fmt="{left}–{right}")`: `pd.Interval` columns (bins) as one label each; with `group=` a level above (e.g. the decade).
  - `expand.split(sep)`: text labels such as `"Prices | Goods"` into levels.
  - `expand.auto`: picks one of the above from the column types; the default of `headers.*` presets.
- **Built-in break rules**: `breaks.empty_labels` (an empty upper label never spans), `breaks.frequency` (a span breaks where the period frequency changes: "2025" above quarters and "2025" above months are two cells).
- **Period labels from text**: `periods.parse(label)` reads a Period from a Period or from text ("2025", "Q1" below "2025", "Jan").
- **`HeaderStyle`** (dataclass): how spans are drawn (`"spancell"`: one real cell; `"blank"`: repeated labels left empty), rules (a line under each spanner, trimmed at its ends as booktabs' `cmidrule`; a line under the header), vertical lines between groups, alignment per level, bold levels, padding, extra space below the header.
- **Presets**: `headers.plain` (one line under the header), `headers.booktabs` (top, mid and bottom rules, trimmed spanner rules, no vertical lines), `headers.boxed` (every span boxed), `headers.grouped` (vertical lines between top-level groups). Each is a `HeaderStyle` value; `dataclasses.replace(headers.booktabs, bold_levels=[0])` makes a custom one.

## 6. Row labels

- **`RowLayout.from_index(index)`**: each level is an indent step; an outer label with its own row is a parent; a first-level label without its own row is a title; `"_"` markers; empty rows. Pure.
- **`RowStyle`**: indent per level (open, see below), parent rows bold or not, title rows as full-width spans with their own properties, height of empty rows, `label_space` (extra width).
- **Indent unit** (owner leans to points, asked how other libraries do it). From memory, not checked against their docs [U]: LaTeX tables indent with `\hspace{1em}` (kableExtra's `add_indent`, booktabs practice); R's gt (`tab_stub_indent`, levels 1 to 5) and HTML tables use CSS `padding-left`, in px or em; Excel indents in character widths; pandas Styler and matplotlib's table have no indent (users add spaces or `pad`). **Decided (owner): em**, a multiple of the font size: like points it does not depend on the glyphs, and unlike points it scales with the font size.
- **Presets**: `rows.indent` (the rules above), `rows.titles` (first level as title rows, the rest indented), `rows.columns` (one label column per level, outer labels as vertical spans, as in a pivot table).

## 7. Styler

`styler.read_styler(styler) -> StyledTable`, with its helpers (`css_color`, `rectangles`, the decimals helpers, the markup runs `<strong>`, `<em>`, `<sup>`, `<sub>`, `<br/>`). `column_period` and the frequency break move to `periods` and `headers` (section 5). The table applies a `StyledTable` through selections after the structure, so a Styler and explicit `.loc[...].set` calls compose. Unknown CSS warns. A test guards the pandas Styler internals it reads (`_compute`, `ctx`, `ctx_index`, `ctx_columns`, `_display_funcs*`).

## 8. Layers, cell axes, alignment

- History: the first point below describes the old helpers; layers now take a `Selection` (`mtl.shade`, `mtl.span`, ...).
- **Layers**: `SpanCell` and `CellEllipse` stay as they are and get their anchor cells from a `Selection`. The functional forms (`add_table_multispan_cell`, `add_table_cell_annotation`, `add_table_arrow_annotation`) stay for raw matplotlib tables; they call the same code.
- **Cell axes**: `t.loc[row, col].add_axes(pad=)` returns a plain axes that follows its cell. Column form, as plottable's `ColumnDefinition.plot_fn`: `t.plot(col, fn, **kw)` calls `fn(ax, value, **kw)` for each body cell of the column, with a shared scale by default. Plot functions in `cellaxes`: `bar`, `sparkline`, `dot`, `range` (low-high with a marker); plottable's `percentile_bars`, `progress_donut`, `image` are references, not copied.
- **Alignment**: `align.below(t, ax, col_edges=None, pad=)` (row heights fixed in inches, column edges in data units, dates allowed) and `align.beside(t, ax, row_centers=None, side="left")` (new: row centres in data units of the y axis, e.g. bar positions, so each label row sits next to its bar). Both re-place the table each time matplotlib positions it.

## 10. Back ends

```python
class Backend(Protocol):
    artist: Artist
    def build(self, spec: TableSpec, texts, ax: Axes, **kwargs) -> Artist: ...
    def cell(self, row: int, col: int) -> Artist: ...           # drawn position
    def bounds(self, row: int, col: int) -> Bbox: ...           # in the coordinates of get_transform()
    def get_transform(self) -> Transform: ...                   # cell coordinates to display
    def layout(self, renderer) -> None: ...                     # place the cells now, run the callbacks
    def on_layout(self, func: Callable) -> None: ...            # run after the cells are placed
```

- `bounds` is in the table's own coordinates, not in display coordinates (coordinator, 2026-12-18). Reason: a selection keeps its box in these coordinates and its `transform` is `BboxTransformTo(TransformedBbox(box, get_transform()))`, so it follows a figure resize without a new layout. `layout` is what `Selection.get_window_extent(renderer)` calls first. `build` takes the drawn text of each cell, since the spec holds no texts yet. `Backend` and `MatplotlibBackend` are private (`_backend.py`) until blume and plottable use them.
- **matplotlib** and **blume**: one implementation; blume's `Table` is a fork of matplotlib's with the same `get_celld`, `_update_positions` and `_offset`. `build` adds one cell per drawn position to a `Table` subclass whose `_update_positions` runs the layout callbacks; a wrapped table gets one instance hook from `_hooks.py` (section 12).
- **plottable**: plottable draws its own rectangles in data coordinates, has one header group level (`ColumnDefinition.group`) and its own column definitions. Two options:
  - A: `build` translates a spec into a plottable `Table` (headers beyond one group level drawn as our span layers).
  - B: wrap only: `Table.wrap(plottable_table, data=df)` gives selections, layers and cell axes on a table plottable built; headers and row-label styles are not applied.
  - **Decided (owner): B for 0.1**, A later if needed. Reason: plottable's strength is its own column definitions; translating our header and row model into it doubles the work for little gain, and today's plottable support is layers only.
- blume: `build` uses `blume.table.table`; its auto font size and padding stay blume's.

## 11. API shape

```python
import mpltablelayers as mtl

t = mtl.table(df, ax=ax, headers=mtl.headers.booktabs, rows=mtl.rows.indent)
t.loc["Services", :].set(facecolor="0.95")
t.loc[:, ("2025", "Q4")].shade(facecolor="#fde8d8")
t.plot("Trend", mtl.cellaxes.sparkline)
mtl.align.below(t, chart_ax, col_edges=edges)

t = mtl.make_table(df, ax=ax, bold_header_levels=[0], cell_properties=[...])  # one call
```

History: `make_table` was not kept; `mtl.table` is the one call. The module paths above read as their flat names (`mtl.booktabs`, `mtl.sparkline`, `mtl.align_below`).

- **Flat interface** (owner, 2026-12-18, the end goal): every public name is reachable from the top level, with clean names, for discoverability: `mtl.table`, `mtl.Table`, `mtl.booktabs`, `mtl.boxed`, `mtl.expand_periods`, `mtl.breaks_frequency`, `mtl.sparkline`, `mtl.align_below`. The modules of section 3 are internal (`_headers.py` and so on, or kept as is and re-exported); the module paths used in this note (`headers.booktabs`, `expand.periods`) read as their flat names. Name clashes between modules are resolved by a prefix that names the kind (`expand_`, `breaks_`, `align_`).
- Naming reference matplotlib: `table()` as `ax.table()`, class `Table`, `set`, `add_*`. Our `Table` is not a matplotlib `Artist`; it holds one (`t.artist`).
- Stage alpha, nothing released: today's API is changed without deprecation. `make_table` keeps the parameters that map onto the table object, and drops the rest.

## 12. interceptor-registry

Dropped (owner, 2026-12-18; replaces the earlier decision to release v0.2.0 first). The layout core (section 0) needs one hook per table, not interceptors per cell. Tables we build use a `Table` subclass that overrides `_update_positions`; tables we only wrap get one instance hook from a private `_hooks.py`; plottable tables do not move their cells and need none. interceptor-registry (about 1040 lines, with async, generator and context-manager support we do not use) stays a package of its own.

## 13. Private APIs carried
- matplotlib (and blume): `Table._update_positions`, `Table._offset`. A test pins both names on the locked and the latest matplotlib.
- pandas: the Styler internals of section 7, pinned by a test.

## 14. Gallery sections

| Section | Examples |
|---|---|
| Placement | `.loc` with tuples, slices and masks; `.iloc` vs `.cells` after inserted rows |
| Headers | the four presets side by side; a custom style; Period, datetime and interval columns with the built-in expanders |
| Row labels | indent, title rows, pivot-style label columns; repeated keys with `"_"` |
| Layers | shading, spans, ellipse and arrow annotations; on blume and plottable tables |
| Charts in cells | sparklines per row, bars with a shared scale, a range plot |
| Alignment | a table below a bar chart by category and by dates; labels beside horizontal bars |
| pandas Styler | background gradient, bold maxima, formats, hidden rows |
| One-call tables | `make_table` and a custom style built from the presets (history: `make_table` was not kept; see `mtl.table`) |

## 15. Order of work
1. `_spec.py` and `grid.py` (everything depends on them), with `rows.py` and `headers.py` pure parts.
2. matplotlib back end and `table()`; drawing parts of headers and rows; presets.
3. `layers.py` on selections; `styler.py`; `cellaxes.py`; `align.py`.
4. blume and plottable back ends; `make_table` (history: not kept; see `mtl.table`).

## 16. Open questions for the owner
None.
