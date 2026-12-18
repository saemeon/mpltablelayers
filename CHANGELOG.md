# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
Before 1.0, a minor release can break the API.

## [Unreleased]

## [0.2.0] - 2026-12-18

### Added

- `t.rows`, `t.loc` and `t.labels` select an empty row by the key it had in
  the index, e.g. `t.rows["_chart"]` or `t.loc[("_", None)]`. A label, or a
  list of labels, selects every drawn row with that key, data rows and empty
  rows, in drawn order. `RowLayout.empty_index` keeps the keys of the empty
  rows.
- `t.loc`, `t.rows` and `t.labels` take what the row position of pandas'
  `.loc` takes: a boolean mask, a function of `t.data` and a `pd.col`
  expression (pandas 3), e.g. `t.loc[pd.col("Q4") > 10, "Q4"]`. In the column
  position, `t.loc` and `t.header` take a function of `t.data`, e.g.
  `t.loc[:, lambda d: d.columns.str.startswith("Q")]`. `t.iloc` calls a
  function with `t.data`, as pandas does.
- `Selection.where(cond)` keeps the selected cells that meet a condition, as
  pandas' `where`: a `pd.col` expression or boolean Series keeps whole rows, a
  boolean DataFrame keeps single cells, a function returns either. Unlike
  pandas, a `pd.col` of a top level of MultiIndex columns raises an error
  instead of selecting nothing.
- Gallery example "Selections by condition".
- In the row position of `t.loc`, `t.rows`, `t.labels` and in `Selection.where`,
  a `pd.col` name is a data column or a row-index level, as `DataFrame.query`
  resolves names, e.g. `t.loc[pd.col("region") == "North"]`. A name that is
  both raises an error. Unnamed levels are `0`, `1`, ....
- In the column position of `t.loc` and in `t.header`, a `pd.col` name is a
  column level, e.g. `t.header[:, pd.col("year") == "2026"]`.
- Set operations on selections of the same table, as on `pandas.Index`: `a | b`,
  `a & b` and `a - b`. The result may have gaps.
- `t.titles[key]` selects title rows by their labels: a label, a list, a mask or
  a function of the labels.
- `t.header` takes the name of a column level for a header row, e.g.
  `t.header["year", :]`, if the header has one row per column level.
- `t.labels[rows, level]` selects the label cells of one row level, by int or
  name: with one label column per level, that column; with one label column,
  the rows whose own label is of that level.
- `Selection.iter_cells()` yields each selected cell as a selection of one cell
  of the same table, in reading order (row by row, from the left).
- Gallery example "Levels and set operations".
- Gallery section "Annotations per cell" in "Selections by condition".
- Each verb's docstring states its natural mode: per cell, per group, or
  switchable with `per=`.
- `map_cells(..., na_action=)`, as pandas' `DataFrame.map`: `"ignore"` (the
  default) skips the cells without a value, `None` makes a layer on them too.
- A test runs each gallery example cell by cell, as sphinx-gallery does, and
  fails if a later `# %%` cell changes a figure saved before (the change would
  not show on the page) or a cell saves an empty figure.
- Tests of brackets, braces and badges on plottable tables.
- Row heights and column widths are kept in em of the table's font size and
  laid out at each draw. Without `bbox`, rows keep their height in points when
  the figure or the axes changes size; with `bbox`, rows stretch to fill the box
  and keep their ratios. A row with a text of several lines (a label, a cell
  text, a header label) grows to fit it.
- `Selection.set(width=...)` fixes the width of whole columns, in em; it stays
  when the figure changes size. `mtl.table(..., label_width=...)` does the same
  for the row-label columns.

- An optional extra `mpltablelayers[styler]` installs jinja2, which pandas
  needs for `df.style`.
- `Selection.set` sets cell properties on any selection, header and title rows
  included: cell keys (`facecolor`, `edgecolor`, `linewidth`, `visible_edges`,
  `pad`, ...), any text property (`color`, `fontweight`, `ha`, `va`, `visible`,
  ...) and `height`, a multiple of the default row height for whole rows.
  `va="top"` and `"bottom"` place a text a quarter of its font size from the
  edge, on matplotlib and blume tables. A text over several cells (a spanning
  header label, a title text) counts as the text of each cell it covers, so
  `set` reaches it without a gid. `visible=False` hides header or label texts.
- `Table.titles` selects the title rows, title texts included, so
  `t.titles.set(height=1.4, ha="left", va="top", pad=0.2)` sets their height,
  alignment and padding. `RowStyle.title_props` takes the same keys.
- `Table.align_below`, `Table.align_beside` and `Table.plot_column`, so every
  public function on a selection or a table is also a method of the same name.
- Two plot functions for `plot_column`: `cell_winloss` draws a win/loss strip
  (a bar up per win, down per loss, none for a draw) from a sequence of
  results, and `cell_bullet` draws a bullet chart: a value bar, a target mark
  (one for all rows, or per cell as a `(value, target)` pair) and optional
  background ranges.
- `mtl.data_bars` (and `Selection.data_bars`) draws a bar inside each cell, its
  length by the cell's value, on one scale for the whole selection; negative
  values draw left of a zero line, and cells without a number get no bar.
- `mtl.highlight_max`, `highlight_min`, `highlight_between` and
  `highlight_null` (and the `Selection` methods of the same name) shade the
  cells whose value meets a condition, as pandas' `Styler` methods of the same
  name: `axis=0` per column, `1` per row, `None` over the whole selection; ties
  are all shaded. Keyword arguments go to the patch, so `edgecolor=...,
  fill=False` draws an outline.
- `mtl.icons` (and `Selection.icons`) draws an icon in each cell, chosen
  by thresholds; `mtl.delta_arrows` draws ▲ or ▼ by the sign of the value.
- `add_bracket` (and `Selection.add_bracket`): a square bracket or a curly brace
  along one side of a selection, with an optional label, at the selection's edge
  or in the table margin (`outside=True`). Depth and gaps are in points; a
  brace's curls keep their size when the table is resized.
- `add_badge` (and `Selection.add_badge`): small boxed text next to a selection,
  or inside it with a negative `offset`, in points.
- `add_footnote` and `Selection.add_footnote`: a mark (number, letter or
  symbol) right after a cell's drawn text, on body, header or label cells, and
  the notes listed below the table, numbered in reading order; the same note
  keeps one mark.
- `HeaderStyle(vertical_lines="labels")` draws a line left of each header
  cell with a label, in that cell only: no line left of a blank repeat
  (`span="blank"`) and none through an empty cell under a label.
- `add_connection` ends at the cells of another table: `to` takes a selection
  of any table in the same figure, and `to_xy` a point in its coordinates
  (default `(0, 0.5)`, the left middle), e.g.
  `left.loc["Plums", :].add_connection(right.labels["Plums"])`. The line
  follows both tables. Calls to a data point of an axes are unchanged.

### Changed

- Python 3.11 or later and pandas 3.0 or later (was Python 3.10 and any pandas), so
  `pd.col` expressions work for every user.

- A layer that draws only an edge now draws above the cell borders, the spans
  and the header rules, so its colour shows without a negative `pad`: `outline`,
  `rule`, a `highlight_*` with `fill=False` and any `PatchLayer` without fill
  (`fill=False` or a transparent `facecolor`). Filled patches (`shade`, `heat`,
  filled highlights) stay below the cell borders and texts. Give `zorder` for
  the old order.
- `annotate` and `add_badge` take `per=`, as `shade`: one text per block of
  adjacent cells (the default), per cell, or on the box. On a selection with
  gaps the default is now one per block instead of one on the box; use
  `per="box"` for the old result. A rectangular selection draws as before.
- `span` and `add_bracket` raise a `TypeError` that names `per=` when given
  it, instead of an `AttributeError` from matplotlib.
- `shade`, `outline` and `rule` take `per=`: `"block"` (the default) draws one
  shape per rectangular block of adjacent selected cells, `"cell"` one per
  cell, `"box"` one over the box of the selection, gaps included (the old
  behaviour). `outline(per="region")` draws one outline along the outer border
  of the cells, with steps. A rectangular selection is one block, so it looks
  as before; a selection with gaps, e.g. `t.loc[["a", "c"]]`, now gets a shape
  per block instead of one box over the rows between. With several shapes, the
  result is a `LayerGroup`. Title and empty rows do not split a block. `span`
  raises on a selection of several blocks.
- The docs lead with selections (`loc`, `pd.col`, `where`, layers, `set`). The
  pandas Styler moved to a short page, "Import a pandas Styler" (what a table
  reads and leaves out), and its gallery section to the end; the coloured
  header groups example formats with `formats=` and `set`, not a Styler.
- The gallery example on selections with gaps uses `shade(per="cell")`.
- The highlight family (`highlight_max`, `highlight_min`, `highlight_between`,
  `highlight_null`) is `Selection.where` with a condition and one patch per
  cell; the cells it shades are unchanged.

- A row-label cell pads its text by 0.5 em on each side, in the text placement
  and in the fitted width of a label column; `Selection.set(pad=...)` still
  overrides it.
  Before, it kept matplotlib's pad of 10 % of the cell width, so a short label
  touched the cell edges and a long one got a wide margin.
- An empty row at the end of the data (no drawn label and no values, e.g.
  `("_", None)` or `""`) is now drawn as an empty row below the last row; before,
  it was left out. Select it with `t.cells[-1, :]`, make it taller with
  `set(height=...)` and draw a chart in it with `add_row_axes`. A header style's
  bottom rule runs below it.
- Drawn output of most tables changes with the sizes laid out at each draw:
  - The row-label columns fit their texts, also under the auto font size, and
    shrink as well as grow; the data columns share the rest of the axes (or
    `bbox`) width. Before, every column got the same share, and with a fixed
    font size the label columns only grew, past the axes or at the cost of the
    data columns.
  - A row is 1.2 em of the table's font size high: 13.2 pt at `fontsize=11`
    (before 12 pt, whatever the font size). Tables with `bbox` keep their row
    heights, which the box sets.
  - With the auto font size, the font size starts from 10 pt at each draw, so
    it grows back when the figure gets wider.
- `pad` (`Selection.set`, `HeaderStyle`, `RowStyle.title_props`) is in em of the
  cell's font size, not a fraction of the cell width. A title text uses it as a
  distance from the cell edge, whatever the column width.
- `set(height=...)` is a least height: a row with a text of several lines is at
  least as high as that text needs.
- `RowStyle.label_space` is added at each draw, to the width the labels need.
- Cell sizes set directly (`cell.set_width`, `cell.set_height`,
  `t.artist.scale`) are replaced at the next draw; use `Selection.set(width=...,
  height=...)`. `t.artist.auto_set_column_width` still works.

- `add_axes`, `add_row_axes` and `add_column_axes` (and their `Selection`
  methods) return an axes with the axis off: no axis lines, ticks, tick labels
  or grid, also under a style that sets them in rcParams. Pass
  `axis_off=False` for a normal axes.
- `align_below` places the table below the tick labels and the label of the x
  axis, and `align_beside` beyond those of the y axis on its side, measured at
  each draw, so long or rotated labels and later layout changes no longer
  overlap the table. `pad` is now the space from the labels (or from the spine
  if the axis has none there), in points.
- `HeaderStyle`, `RowStyle` and the Styler route apply their settings through
  `Selection.set`. `RowStyle.empty_row_height` sets the row to a multiple of the
  default row height.
- `add_patch` is now `outline` (also `Selection.outline`): it draws a shape
  around the cells, while matplotlib's `Axes.add_patch` adds a patch you made.
- With a header style, `mtl.table` breaks the header spans by
  `breaks_frequency` and `breaks_empty_labels` by default, for a DataFrame and a
  Styler: "2025" above quarters stops at a column of the year itself or of
  months. This changes drawn headers. The new keyword `breaks` changes the rules;
  `breaks=[]` turns them off.

### Fixed

- A function key in `t.loc`, `t.iloc`, `t.rows`, `t.header` or `t.labels` was
  called with a frame of cell positions, not the data, so it selected the wrong
  cells or none, silently. A `pd.col` expression in the column position, and one on a
  top level of MultiIndex columns, now raises an error.

- With a pad in em (`set(pad=...)`), the auto font size no longer shrinks a
  table to 1 pt: the required width of such a cell was in pixels, not in table
  coordinates.
- Without `bbox`, rows no longer get squashed when the figure or the axes gets
  lower.
- `set(height=...)` after `align_below` or `align_beside` takes the base row
  height of the table, not that of a moved cell; both functions follow later
  changes of row heights and label widths.

- `vertical_lines="all"` and `"groups"` draw one line per column: before, a
  top-level line and a lower-level line at the same column overlapped and
  looked darker.
- The error for a row key with an empty outer label, e.g. `("", "Row 1")`,
  names the key to write for a plain row above the first title:
  `("Row 1", None)`.
- Styler CSS on a header label that spans several columns (e.g. a text colour
  from `map_index`) now reaches the drawn label; before, it set the empty cell
  texts under it.
- Notes below a table (`add_note`, and the note list of `add_footnote`) stack
  in the order they were added; before, two `add_note(side="below")` calls
  drew over each other.
- `add_row_axes` and `add_column_axes` (also `sel.add_row_axes()`,
  `sel.add_column_axes()`): an axes over cells whose x (y) data positions are the
  cell centres, so a line or bars line up with the columns (rows) of the table.
- `add_color_key` (also `sel.add_color_key()`): a swatch beside each cell in the
  colours of a chart's lines, bars or markers.
- `add_connection` (also `sel.add_connection()`): a line from a cell to a data point of another
  axes, which follows both on resize.

## [0.1.1] - 2026-12-18

### Changed

- A table or layer whose artist is in no axes or figure raises a clear
  `ValueError`; before, it failed later with an `AttributeError` on `None`.
- With a fixed font size, the row-label columns of `mtl.table` grow to fit their
  labels, indents included; before, long labels such as "Mountain bikes" were
  clipped. A column only grows; with the auto font size, nothing changes.
- An empty row such as `("_", None)` no longer turns whole-number columns into
  floats: a float column whose missing values were all in empty rows and whose
  other values are whole numbers is drawn, and kept in `Table.data`, as int64.
  Before, the table showed "412.0".
- `mtl.table` without `header=` draws a header of several levels (a column
  MultiIndex) as `boxed`, with the cell edges of the back end, so each upper
  label spans its columns once; before, it repeated in every cell. Its header
  texts are centred, and the top-left corner cell has no box. Flat columns look
  as before.

## [0.1.0] - 2026-12-18

First release.

### Added

- `mtl.table` draws a DataFrame or a pandas Styler as a matplotlib table and
  returns a `Table` object.
- Selections: `Table.loc` (data labels), `Table.iloc` (data positions) and
  `Table.cells` (drawn positions) give a `Selection`. A selection has a live
  `transform`, so plain matplotlib artists follow the cells.
- Header styles: multi-level headers from a column MultiIndex, with the presets
  `plain_header`, `booktabs`, `boxed` and `grouped`, header expanders for
  Period, datetime, interval and split-text columns (`expand_*`), and break
  rules (`breaks_*`).
- Row styles: row labels from the index, as an indent in em (`indented_rows`),
  as title rows (`title_rows`) or as label columns (`label_columns`).
- Styler reader: `read_styler` and `mtl.table(styler)` take background colours,
  bold, italic, text colour, alignment, display text and hidden rows and
  columns from a pandas Styler.
- Layers: `shade`, `span`, `add_patch`, `rule`, `heat`, `annotate`, `add_note`
  and `map_cells`, built on the base layers `PatchLayer`, `PathLayer`,
  `TextLayer`, `AxesLayer` and `LinkLayer`.
- Back ends: `mtl.table(..., backend="blume")` draws a blume table, and
  `Table.wrap` puts selections and layers (all but `span`) on a plottable table.
- Charts in cells: `add_axes` puts an axes over a cell or a span of cells, and
  `plot_column` draws one chart per cell of a column with a shared scale
  (`cell_bar`, `cell_sparkline`, `cell_dot`, `cell_range`).
- Alignment: `align_below` places a table under an x axis with column edges in
  data units (dates too); `align_beside` places it next to horizontal bars.
- `Table.rows` selects whole drawn rows by the keys of the index, row-label
  columns included.
- `mtl.table(..., formats=)` sets the display text of each data column with a
  format string or a callable. For the columns it names, it wins over a Styler's
  formats. Missing values stay empty.
- `Table.artists` lists the artists that header styles, row styles and layers
  added, in drawing order (by zorder, then in the order added). Removed artists
  are left out; each access gives a new list.
- `mtl.__version__`.
- Type information (`py.typed`).

### Changed

- Every public name is importable from the top level (`import mpltablelayers as
  mtl`); modules are internal.
- Licence: MIT.
- Python 3.10 or later.

### Removed

- The overlay helpers from before the table object, replaced by `mtl.table`,
  header and row styles and layers: `make_table`, `add_hierarchical_header`,
  `resolve_header_spans`, `apply_table_property`, `apply_table_cell_property`,
  `apply_table_row_property`, `apply_table_col_property`,
  `apply_table_range_property`, `add_table_multispan_cell`,
  `add_table_cell_annotation`, `add_table_arrow_annotation`,
  `add_plottable_multispan_cell`, `add_plottable_cell_annotation`, `SpanCell`
  and `CellEllipse`. `HeaderSpan` is now the span type of `HeaderLayout`.
- The dependency on interceptor-registry.

### Fixed

- `mtl.table(..., fontsize=)` turns the auto font size off, as `ax.table`
  users expect; before, one long text shrank every cell.
- `span` draws below the rules of a header style, so a span over a `booktabs`
  header keeps the top rule visible.
- A frame whose rows are all empty rows (e.g. repeated `""` labels without
  values) raises a clear error; before, its rows were left out of `Table.data`.
- `RowLayout.from_frame` reads `pd.NA` as a filler, so an empty row such as
  `("_", None)` works in a frame with nullable dtypes (e.g. `Int64`).
- `Table.loc[:, col]` and `Table.plot(col, ...)` work on a table whose rows
  have a MultiIndex; before, pandas 3 raised `InvalidIndexError`.

[Unreleased]: https://github.com/saemeon/mpltablelayers/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/saemeon/mpltablelayers/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/saemeon/mpltablelayers/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/saemeon/mpltablelayers/releases/tag/v0.1.0
