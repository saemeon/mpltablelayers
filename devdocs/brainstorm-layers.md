# Brainstorm: layer objects, and where the package stops

Status: brainstorm for the owner, 2026-12-18. Nothing here is decided or built. The coordinator turns accepted items into ROADMAP items.

Builds on `devdocs/design-table-object.md` (approved 2026-12-18): a `Table` with `.loc` / `.iloc` / `.cells` selections that have `set`, `shade`, `span`, `annotate`, `add_axes`.

Sketches: `devdocs/brainstorm-layers/*.png`, made by `devdocs/brainstorm-layers/sketches.py` with plain `ax.table` and figure-coordinate artists. They show the look, not the API. The HTML version (`brainstorm-layers.html`) has the same text with the sketches inline.

## Sources

| Source | What I read | Mark |
|---|---|---|
| `devdocs/design-table-object.md` | whole note | read |
| `src/mpltablelayers/annotations.py`, `table.py` (`SpanCell`) | whole / lines 90–305 | read |
| plottable `cell.py` (`SubplotCell`), `plots.py` | `SubplotCell`, signatures of `image`, `bar`, `percentile_bars`, `percentile_stars`, `progress_donut` | read |
| The house package `table.py` `add_table_cell_axes` (:358), `_attach_below_chart` (:1611) | both functions | read |
| great_tables reference index (posit-dev.github.io/great-tables/reference/) | index blurbs, via a fetch agent | read (index only) |
| R gt reference index (gt.rstudio.com/reference/) | index blurbs, via a fetch agent | read (index only) |
| flextable reference index (davidgohel.github.io/flextable/reference/) | index blurbs, via a fetch agent | read (index only) |
| kableExtra HTML vignette | page loaded empty | from memory [U] |
| Excel conditional formatting (Microsoft support page) | 404 | from memory [U] |
| Datawrapper tables (academy page) | DNS error | from memory [U] |

What the other tools offer, in short:

- great_tables and gt (read, index): `data_color` (heat colouring from values), `fmt_icon`, `fmt_flag`, `fmt_image`, `fmt_nanoplot` / `cols_nanoplot` (small line, bar and box plots in cells), `tab_footnote` with `opt_footnote_marks`, `tab_source_note`, `tab_spanner` and `tab_spanner_delim`, `tab_style` with `cell_fill` / `cell_text` / `cell_borders`, `opt_row_striping`, `opt_table_outline`, `opt_table_lines`. No data-bar function in either index.
- flextable (read, index): `bg`, `highlight`, border functions (`hline`, `vline`, `border_outer`, `surround` "for highlighting"), `footnote`, `minibar`, `linerange`, `plot_chunk`, `gg_chunk` (a ggplot in a cell), `as_bracket`, themes (`theme_booktabs`, `theme_zebra`, `theme_apa`).
- kableExtra [U]: `column_spec(..., color = spec_color(x))`, `spec_plot` / `spec_hist` / `spec_boxplot` (mini plots in cells), `add_header_above`, `footnote`, `row_spec`, `add_indent`.
- Excel [U]: data bars (gradient or solid, negative axis), colour scales (2 or 3 colours), icon sets (arrows, traffic lights, flags, stars; 3 to 5 classes by threshold), sparklines (line, column, win/loss) in a cell.
- Datawrapper [U]: heatmap colouring per column, bar columns, sparkline columns from several value columns, images and flags, sticky rows.

Common to all of them: every decoration lives inside one cell or is a whole-cell fill. None of them draws one chart across several cells, a bracket at the table edge, or a connector from a cell to a chart. These are what a layer approach on matplotlib can show and the HTML tools cannot. Our derivation, from the index pages above.

## 1. Candidate layers

Anchor kinds: **cell** (one cell), **rect** (a rectangle of cells), **sel** (any selection, applied per cell), **row**, **column**, **header**, **edge** (outside the table, at one side), **outside axes** (another axes in the figure).

Effort: S = a day or less on top of the shared mechanics (section 2); M = a few days; L = more. Gallery value: how well it shows the power of the layer approach (high / medium / low). Back ends: **m** = matplotlib and blume, **p** = plottable (wrapped, design 10 B). On plottable, cell positions are fixed data coordinates, so every rect-anchored layer works there without re-placement.

### 1.1 Axes

| Layer | Draws | Anchor | Inputs | Call | Effort | Value | Back ends |
|---|---|---|---|---|---|---|---|
| Span axes | one plain axes over the rectangle of the selection | rect | `pad` (points), `sharex` / `sharey` | `t.loc["Energy", "2022":"2025"].add_axes()` | S | high | m, p |
| Row line through the cells | one axes over a row, x mapped so that x = i is the centre of the i-th column; draws a line through the numbers | row | values or `None` (the row's own values), `x="centers"` | `t.loc["Energy", :].add_axes(x="centers").plot(vals)` | M | high: no HTML tool does this | m, p |
| Column bar chart | one axes over a column, y mapped to row centres; one bar per row, shared scale by construction | column | values, `y="centers"` | `t.loc[:, "Bar"].add_axes(y="centers").barh(...)` | M | high | m, p |
| Per-cell plot | an axes per cell of a column, `fn(ax, value)` (design 8) | sel | `fn`, `sharex`/`sharey` | `t.plot("Trend", mtl.cellaxes.sparkline)` | M | high | m, p |
| Margin axes | an axes outside the table edge, aligned to the rows (or columns): a bar chart next to the table | edge | `side`, `size` (inches) | `t.add_margin_axes("right", size=1.2)` | M | high | m |
| Image | an image fitted into a cell (flag, logo, photo) | cell | array or path, `fit` | `t.loc["CH", "Flag"].add_image(arr)` | S | medium | m, p |

![axes over a span](brainstorm-layers/axes-over-span.png)
*One axes over a column (bars aligned to rows) and one over a row (a line through the numbers).*

![axes per cell](brainstorm-layers/axes-per-cell.png)
*One axes per cell: sparklines, the design's `t.plot`.*

### 1.2 Shapes

| Layer | Draws | Anchor | Inputs | Call | Effort | Value | Back ends |
|---|---|---|---|---|---|---|---|
| Ellipse, circle | outline around the cells (exists: `CellEllipse`) | rect | `pad`, `circle`, patch kwargs | `sel.add_patch("ellipse")` | S | medium | m, p |
| Box, rounded box | rectangle or `FancyBboxPatch` outline | rect | `boxstyle`, `pad` | `sel.add_patch("round")` | S | medium | m, p |
| Bracket | square bracket on one side of the rectangle, optional label | rect edge | `side`, `text`, `length` (points) | `sel.bracket("right", text="sum")` | S | high: groups and sums | m, p |
| Brace | curly brace on one side, optional label | rect edge | `side`, `text` | `sel.brace("right", text="core")` | M: a brace path that scales with the span | high | m, p |
| Strike | a line through a cell (withdrawn value) | cell | line kwargs | `sel.strike()` | S | low | m, p |

![shapes](brainstorm-layers/shapes.png)

### 1.3 Lines

| Layer | Draws | Anchor | Inputs | Call | Effort | Value | Back ends |
|---|---|---|---|---|---|---|---|
| Rule | a horizontal line above or below the rows of the selection, trimmed to its columns (booktabs `cmidrule`) | row edge | `where` ("above", "below"), `trim` (points) | `t.loc["Rent", :].rule("above", ls="--")` | S | high; the header presets need it anyway | m, p |
| Separator | a vertical line left or right of the columns | column edge | `where` | `t.loc[:, "2025"].rule("left")` | S | medium | m, p |
| Outline | a frame around the table or a block | rect | line kwargs | `t.cells[:, :].add_patch("box")` | S (a box) | low | m, p |
| Connector | a line or arrow from one selection to another | two rects | `arrowstyle`, `connectionstyle` | `sel.connect(t.loc["Food", "2025"], arrowstyle="->")` | S: `ConnectionPatch` with `coordsA=sel.transform` | medium: "moved to", "same as" | m, p |
| Arrow to a cell from text | exists (`add_table_arrow_annotation`) | cell | text, `xytext` | `ax.annotate("note", xy=(.5, 1), xycoords=sel.transform, ...)` | S | medium | m, p |

### 1.4 Fills

| Layer | Draws | Anchor | Inputs | Call | Effort | Value | Back ends |
|---|---|---|---|---|---|---|---|
| Shade | one fill behind a rectangle (exists: `SpanCell`) | rect | facecolor, `pad` | `sel.shade(facecolor="0.95")` | S | medium | m, p |
| Heat colouring | each cell filled by its value through a colormap (gt `data_color`, Excel colour scale) | sel | `cmap`, `norm`, `by` ("all", "row", "column") | `t.loc[:, "2022":"2023"].heat(cmap="RdBu_r", norm=TwoSlopeNorm(0))` | S | high | m, p |
| Data bar | a bar inside each cell, length by value, with a zero line for negatives (Excel data bar) | sel | `norm`, `color`, `negative_color`, `height` (fraction) | `t.loc[:, "2024"].databar()` | M: shared scale, negatives, overlap with the text | high | m, p |
| Hatch | hatch pattern over cells (estimates, provisional values); prints in black and white | sel | `hatch`, colour | `sel.hatch("///")` | S | medium | m, p |
| Gradient | a linear gradient over a rectangle | rect | `cmap`, `direction` | `sel.gradient("Greys", direction="x")` | S | low | m, p |
| Stripes | alternate row fills (zebra) | body rows | two colours | `t.body.stripe(("white", "0.96"))` | S: a shade per second row | low | m, p |

![fills](brainstorm-layers/fills.png)
*Heat colouring (2022, 2023), data bars (2024), hatch (2025), a gradient bar over the header.*

### 1.5 Markers and icons

| Layer | Draws | Anchor | Inputs | Call | Effort | Value | Back ends |
|---|---|---|---|---|---|---|---|
| Delta arrow | ▲ / ▼ by the sign of a change, coloured | sel | values or a comparison column | `t.loc[:, "Δ"].icon(lambda v: "up" if v > 0 else "down")` | S | medium | m, p |
| Icon set | 3 to 5 classes by thresholds (traffic lights, arrows), Excel's icon sets | sel | `thresholds`, `icons` (marker or glyph per class), colours | `sel.icons([0, 1.5], ["o", "o", "o"], colors=[...])` | S | medium | m, p |
| Stars | n of 5 stars (plottable `percentile_stars`) | sel | `n`, colour | `sel.stars(n=5)` | S | low | m, p |
| Marker | any matplotlib marker at the cell centre, size or colour by value (a dot plot in a column) | sel | `marker`, `size`, `color` (value or callable) | `sel.marker("o", size=values)` | S | medium | m, p |
| Flag | a country flag | cell | ISO code | — | — | — | out of scope (assets), use Image |

![markers](brainstorm-layers/markers.png)

### 1.6 Text

| Layer | Draws | Anchor | Inputs | Call | Effort | Value | Back ends |
|---|---|---|---|---|---|---|---|
| Footnote mark | a superscript mark after the cell text; the notes listed below the table in order of first use (gt `tab_footnote`) | cell, header → edge | note text; marks `"abc"` / `"123"` / `"*†‡"` | `t.loc["Services", "2025"].footnote("Provisional.")` | M: place the mark after the text extent, not at the cell corner; numbering | high | m (p: mark only) |
| Note | free text below (or above) the table: source, notes | edge | text, `side` | `t.add_note("Source: ...")` | S | high | m, p |
| Title | title and subtitle above the table (gt `tab_header`) | edge | text | `t.set_title("...")` | S | medium | m, p |
| Badge | small text in a rounded box next to or inside a cell ("new", "rev.") | cell | text, `loc`, box style | `sel.badge("new", loc="right")` | S | medium | m, p |
| Callout | text outside the table with a leader line to the cell; several callouts stacked on one side without overlap | cell → edge | text, `side` | `sel.callout("revised from 1.9", side="right")` | M (one), L (stacking) | high | m, p |

![text](brainstorm-layers/text.png)
*Footnote marks, a badge, a callout, notes below the table.*

### 1.7 Highlights of rows, columns and blocks

All of these are configurations of Shade, Box and Rule; no own layer class.

| Layer | Configuration | Call |
|---|---|---|
| Row highlight | Shade over the row, label cell included | `t.loc["Energy", :].shade("#fff2b3", labels=True)` |
| Column highlight | Shade over the column, header included | `t.loc[:, "2025"].shade("#dde8f5", header=True)` |
| Block outline | Box | `t.loc["Goods":"Services", "2022":"2023"].add_patch("box")` |
| Focus | fade all cells outside the selection (text alpha or colour) | `sel.focus(alpha=0.35)`; needs `Selection.complement()` |
| Total line | Rule above the totals row | `t.loc["Total", :].rule("above")` |

![highlights](brainstorm-layers/highlights.png)

### 1.8 Links between the table and a chart

| Layer | Draws | Anchor | Inputs | Call | Effort | Value | Back ends |
|---|---|---|---|---|---|---|---|
| Colour key | a swatch (square, line or marker) in the label cell, in the series colour of a chart | label cells | colours, or the chart's artists | `t.labels[:].swatch(bars.patches)` | S | high | m, p |
| Connector to a chart | a line from a cell to an artist or a data point in another axes | cell + outside axes | target artist or `(x, y)` with `axes` | `sel.connect_to(bar)` | S: `ConnectionPatch` | high | m, p |
| Shared colour scale | heat layer with the `norm`/`cmap` of a chart; a colourbar for the table | sel + outside axes | `ScalarMappable` | `t.loc[...].heat(mappable=im)`, `fig.colorbar(heatlayer)` | S | medium | m, p |
| Aligned table | table below or beside an axes (design 8: `align.below`, `align.beside`) | outside axes | `col_edges`, `row_centers` | `mtl.align.beside(t, ax)` | in design | high | m |

![link to chart](brainstorm-layers/link-to-chart.png)
*Swatches as colour key and connectors to bars. The rows and bars do not line up here; `align.beside` would fix that, which is why the two belong together.*

## 2. Shared mechanics

### 2.1 What every layer needs

1. **Anchor resolution.** A `Selection` resolves to drawn cells, then to one or more rectangles in display coordinates. A mask selection is not always one rectangle: a layer takes `per="cell" | "rect" | "bbox"` (each cell, each maximal rectangle, the bounding box). Default: `"bbox"` for shapes and axes, `"cell"` for value layers.
2. **Live geometry.** Proposal: a `Selection` (or a frozen anchor made from it) gives
   - `transform`: "selection fraction" coordinates, (0, 0) bottom left, (1, 1) top right, as `ax.transAxes` is for an axes. Built as `BboxTransformTo(bbox)` on a `Bbox` that the layout hook updates. Any matplotlib artist then becomes a layer: `ax.add_patch(Rectangle((0, .2), .5, .6, transform=sel.transform))`, and `ax.annotate("note", xy=(.5, 1), xycoords=sel.transform)` and `ConnectionPatch(..., coordsA=sel.transform)` point at cells.
   - `get_window_extent(renderer) -> Bbox` and `__call__(renderer) -> Bbox`: the callable form is accepted by `annotate` as `xycoords=sel`.
   Checked on matplotlib 3.11.2 (scratch script, 2026-12-18): `Bbox.set_points` moves every point transformed by a `BboxTransformTo` on it; `annotate` accepts a `Transform` or a callable returning a `Bbox` as `xycoords`, but not an object that only has `get_window_extent`; `ConnectionPatch` accepts a `Transform` but not a callable. So `transform` is the form that works everywhere.
   These two are the biggest lever in this brainstorm: one S item that makes every matplotlib annotation tool work on table cells.
3. **Re-placement.** Today each `SpanCell` and `CellEllipse` puts six interceptors on two anchor cells. Proposal: one hook per table (`Backend.on_layout`, after the positions) updates all live bboxes, then all layers. Fewer hooks, one order, and layers that span many cells cost the same as one-cell layers. Axes layers use an axes locator (the house package's `add_table_cell_axes`), which calls the same update.
4. **Z-order.** matplotlib draws the table as one artist: each cell's fill and text together, in `Table.draw`. A layer is either below the whole table or above it; it cannot go between a cell's fill and its text. Below only shows where the cells are transparent (today's gotcha in `devdocs/memory.md`: `edges="open"` removes the fill). Two options:
   - A: named bands: `"back"` (below the table, cells made transparent where a back layer sits) and `"front"` (above). Simple; a back layer forces transparent cells.
   - B: the back end draws cell fills itself as back-band layers and turns the cells' own fill off. Then fills, heat, data bars and shades compose in one order, and text is always on top. More work in the back end (M), but one model.
   I lean to B for the matplotlib back end; it also removes the `visible_edges` gotcha. Open for the owner.
5. **Clipping.** Shapes, callouts and margin axes go outside the table on purpose: no clipping. Value layers inside a cell (data bars, gradients) clip to their cell rectangle. Default per layer kind, overridable with `clip_on`.
6. **Units.** Offsets and paddings in points, sizes inside a cell as fractions of the cell. Matches matplotlib (`offset points`, `transAxes`). The row indent uses em (design 6); a layer `pad` could also accept em. Decide one unit for `pad` across layers.
7. **Values.** Value layers (heat, data bar, icons, markers, per-cell plots) need the data behind the cells: `Selection.values` (the DataFrame values, not the texts).
8. **Removal.** Each layer has `remove()`: removes its artists and its entry in the table's layer list.
9. **Export record.** `Table.history` (design 9) records each layer as kind, data keys, region and parameters. A layer that takes a callable (value → colour) records its result per cell (colour, icon), not the callable. Axes layers record the rectangle and kind `"axes"`; their content is not exportable. The house package's export then reads highlights from shade, heat and highlight layers.
10. **Legend.** Value layers can return legend handles (icon set classes, heat colourbar).

### 2.2 Base layers

Five base layers and one combinator cover every item in section 1:

| Base | Is | Configurations |
|---|---|---|
| `PatchLayer` | a patch fitted to a rectangle (via `sel.transform`) | shade, box, rounded box, ellipse, circle, hatch, gradient, stripes, highlights, outline, data bar (a sub-rectangle), swatch, strike (as a line patch) |
| `PathLayer` | a path along an edge of a rectangle | rule, separator, bracket, brace |
| `TextLayer` | text at an anchor point of a rectangle, offset in points | footnote mark, note, title, badge, icon glyphs (▲ ★), stars |
| `AxesLayer` | an axes over a rectangle, with optional data mapping (`x="centers"`) | span axes, row line, column bars, per-cell plot, image, margin axes |
| `LinkLayer` | a connection between two anchors (cell, artist, data point) | connector, arrow annotation, callout leader, connector to a chart |
| `map` (combinator) | applies a base layer per cell, with parameters from the cell value | heat (facecolor), data bar (width), icon set (glyph and colour), marker (size), per-cell plot |

Heat colouring, for example, is `map(PatchLayer, facecolor=cmap(norm(value)))` per cell. The public methods (`heat`, `databar`, `icons`) are short wrappers, so the gallery can show both: the method, and the same result built from the base layer.

## 3. Where to draw the line

In mpltablelayers:

- Everything whose geometry comes from table cells: the base layers, their configurations of section 1, and the live geometry of section 2.1.
- Value-to-style mapping for cells (heat, data bars, icon sets, markers): small, and every table tool has it.
- A few plot functions for cells (design 8: `bar`, `sparkline`, `dot`, `range`). They are examples of `fn(ax, value)` more than a chart library.
- Notes, footnotes, title: they belong to the table and move with it.
- Links to a chart in the same figure (swatches, connectors, alignment): this is where matplotlib tables beat HTML tables.

Not in mpltablelayers:

- **More chart types in cells.** `add_axes` returns a plain axes; any matplotlib, seaborn or user code draws into it. Reason: each chart type added here is API to keep, and the axes already gives all of them.
- **Label placement and collision avoidance** (stacking many callouts, avoiding overlap with the chart). Reason: a general problem; adjustText and similar packages solve it. We give the anchors (`xycoords=sel.transform`); a simple one-side stack for callouts is the limit.
- **Icon fonts, emoji and flag assets.** Reason: font and asset dependencies, licences. We take glyphs, markers or image arrays from the user.
- **A rule language for conditional formatting** (Excel-like "top 10 %", "above average"). Reason: Python callables and the pandas Styler (design 7) already do it. We take a callable or a Styler.
- **Interactivity** (hover, tooltips, sorting). Reason: matplotlib output is static; mplcursors works on our artists if a user wants it.
- **Other output formats** (HTML, LaTeX, Word). Reason: great_tables, gt and flextable do that well. Only the `TableSpec` and `history` record leave the package, for the house package's export.
- **House styles.** Reason: presets show the parts; a house style (the house package) is a configuration in its own package.

## 4. The name

PyPI checks (2026-12-18). `uv pip index versions <name>` does not exist in the installed uv (it prints the help), so I used the PyPI JSON API (`https://pypi.org/pypi/<name>/json`, 404 = free):

| Name | PyPI | Note |
|---|---|---|
| `mpltablelayers` | free | |
| `tablelayers`, `table-layers`, `tablelayer` | free | |
| `mpltables`, `mpl-tables` | free | |
| `mpltable` | free, but `mpl-table` 0.1.6 exists ("Create custom table using matplotlib") | PyPI may refuse names too similar to an existing one [U]; avoid |
| `tablekit`, `tablestack` | taken | |

Import names: none of the free names is an import name of a package I know [U].

Options:

- **A: keep `mpltablelayers`** (import `mpltablelayers as mtl`).
  - Pro: no rename; says the architecture (the whole table is a spec plus layers, header spans and row titles included); the `mpl` prefix tells matplotlib users where it belongs (mplcursors, mplfinance).
  - Con: long; reads as "add-on to matplotlib's table" while it is now the table engine.
- **B: `mpltables`** (import `mpltables as mt`).
  - Pro: short; says what a user gets: tables for matplotlib.
  - Con: loses "layers", which the owner likes; generic; close to `mpl-table`.
- **C: `tablelayers`** (import `tablelayers as tl`).
  - Pro: short; keeps "layers".
  - Con: loses the matplotlib signal; could be any table tool (data frames, databases).

**Proposal: A.** The design makes the layer idea literal (everything after the spec is a layer on a selection), so the name describes the package better now than before. Use the tagline "Tables for matplotlib, built from layers" in the README and PyPI summary to say that it is the table engine. If the owner wants a rename, do it before the first PyPI upload: nothing is released, so it costs only the repo, the docs URL and the house package's imports now, and much more later.

## 5. First release and later

Fast first release (0.1): the layers that the design already lists, plus the items that give the most for the least.

| In 0.1 | Why |
|---|---|
| Live geometry: `Selection.transform` (and `get_window_extent`, `__call__`) | S; makes every matplotlib annotation, arrow and connector work on cells; replaces several own layers |
| One layout hook per table (2.1 item 3) | the base for all layers; replaces per-cell interceptors |
| Shade, span (exist), ellipse / circle / box via `add_patch` | port of today's code to selections |
| Rule | the header presets (`booktabs`) need it |
| Span axes (`add_axes` over a rectangle) and `t.plot` per cell | the owner's wish; S on top of the house package's locator |
| Heat colouring | S; high gallery value |
| Note below the table | S; every published table has a source |

Later (0.2), by gallery value per effort: data bar; icon set and delta arrows (`map` + `TextLayer`); row line and column bars with `x="centers"` / `y="centers"`; footnote marks with the note list; bracket and brace; swatch and connector to a chart (with `align.beside`); badge.

Later still: callout stacking, margin axes, focus, gradient, stripes, image, z-order option B (unless 0.1 needs it for heat colouring; see 2.1 item 4).

## 6. Feedback for the design and the workers

1. **`Selection.annotate(kind, **props)` (design 4.2) clashes with the naming reference.** In matplotlib, `annotate(text, xy, ...)` writes text with an arrow. A user will expect `sel.annotate("revised", xytext=...)` to do that. Proposal: `sel.annotate(text, ...)` as matplotlib's (a callout), and shapes as `sel.add_patch("ellipse" | "circle" | "box" | "round", ...)`. Affects `grid.py` / `layers.py`.
2. **Add `transform` (and `get_window_extent`, `__call__`) to `Selection`** (2.1 item 2). Cheap if planned now in `grid.py`; it decides how layers are built.
3. **Z-order is per table artist, not per cell** (2.1 item 4). Heat colouring and data bars behind the text need either transparent cells or back-end-drawn fills. The matplotlib back end should choose before the layers are ported.
4. **Value layers need `Selection.values`** (2.1 item 7): the data values, not the cell texts.
5. **The task's check `uv pip index versions` does not exist in the installed uv**; the PyPI JSON API works instead.
