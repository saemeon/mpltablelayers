# What is supported

mpltablelayers is heading for its first release, 0.1. This page lists each feature with its status. It follows the project roadmap of 2026-12-18.

| Status | Meaning |
|---|---|
| **Available** | Drawn by today's code. The link goes to its example. |
| **Later** | After 0.1. |

## Available

| Feature | Functions | Example |
|---|---|---|
| A table object from a DataFrame | `table`, `Table` | [A table from a DataFrame](auto_examples/tables/plot_0_first_table.rst) |
| Cells selected by pandas keys (labels, tuples, slices, masks) and by drawn position, also with inserted rows and columns | `.loc`, `.iloc`, `.cells`, `Selection`, `empty_cols` | [Three selectors](auto_examples/selections/plot_0_three_selectors.rst) |
| Cells selected by condition, as pandas: functions of the data, `pd.col` expressions, `where`; layers draw one shape per block, cell, box or region | `.loc`, `.rows`, `.header`, `Selection.where`, `per=` | [Selections by condition](auto_examples/selections/plot_4_conditions.rst) |
| Each selection as a matplotlib transform: any artist, `annotate` or `ConnectionPatch` on cells | `Selection.transform` | [Cells as coordinates](auto_examples/selections/plot_2_cells_as_coordinates.rst) |
| Header styles: presets and your own | `HeaderStyle`, `plain_header`, `booktabs`, `boxed`, `grouped` | [Header presets](auto_examples/headers/plot_0_header_presets.rst) |
| Row styles: indent in em, title rows, one column per level | `RowStyle`, `indented_rows`, `title_rows`, `label_columns` | [Row presets](auto_examples/rows/plot_0_row_presets.rst) |
| Import from a pandas Styler: fills, bold, italic, colours, alignment, formats, hidden rows ([what it reads](styler.md)) | `table(styler)`, `read_styler` | [Draw a Styler](auto_examples/styler/plot_0_draw_styler.rst) |
| Charts in cells: an axes over a cell or a span; sparklines, bars with a shared scale | `add_axes`, `plot_column`, `cell_bar`, `cell_sparkline`, `cell_dot`, `cell_range` | [Sparklines](auto_examples/charts_in_cells/plot_0_sparklines.rst) |
| Layers on a selection: shade, span, outlines (box, round, ellipse, circle), rules, heat colouring, notes, annotations | `shade`, `span`, `outline`, `rule`, `heat`, `add_note`, `annotate` | [Layers on a table](auto_examples/layers/plot_0_configurations.rst), [Heat](auto_examples/layers/plot_1_heat.rst), [Life calendar](auto_examples/layers/plot_life_calendar.rst) |
| Base layers and own layers, one per cell with `map_cells` | `PatchLayer`, `PathLayer`, `TextLayer`, `AxesLayer`, `LinkLayer`, `map_cells`, `selection_transform` | [Base layers](auto_examples/layers/plot_2_base_layers.rst), [Own layer](auto_examples/layers/plot_3_own_layer.rst) |
| Display text per column, whole rows, the artists a table added | `formats=`, `Table.rows`, `Table.artists` | [Formats and artists](auto_examples/tables/plot_1_formats_and_artists.rst) |
| Mathtext in cells (`$...$`) | matplotlib text | [Mathtext in cells](auto_examples/tables/plot_2_mathtext.rst) |
| Colours per header group: a span with its own fill over each top-level group | `Table.header`, `span` | [Coloured header groups](auto_examples/headers/plot_3_coloured_groups.rst) |
| blume tables, with styles and every layer | `table(..., backend="blume")` | [blume](auto_examples/integrations/plot_1_blume_layers.rst) |
| plottable tables: selections and every layer but `span` | `Table.wrap` | [plottable](auto_examples/integrations/plot_2_plottable_layers.rst) |
| Table aligned to an axes: column edges below an x axis (dates too), rows beside horizontal bars | `align_below`, `align_beside` | [Below a time series](auto_examples/alignment/plot_0_table_below_time_series.rst), [Beside bars](auto_examples/alignment/plot_1_labels_beside_bars.rst) |

## Header and row layouts

| Feature | Functions | Example |
|---|---|---|
| Header levels from `Period` columns (the year above) | `HeaderLayout.from_columns`, `expand_periods` | [Period columns](auto_examples/headers/plot_1_period_columns.rst) |
| Break rules for header spans | `breaks_frequency`, `breaks_empty_labels` | [Period columns](auto_examples/headers/plot_1_period_columns.rst) |
| Header levels from timestamp, interval and text columns | `expand_datetimes`, `expand_intervals`, `expand_split`, `expand_auto` | [Column types](auto_examples/headers/plot_2_column_types.rst) |
| Row labels from a row MultiIndex: indent, parents, titles, empty rows, `"_"` markers | `RowLayout.from_frame` | [Row labels](auto_examples/rows/plot_1_row_layout.rst) |

## Later

| Feature | Notes |
|---|---|
| Data bars | a bar inside each cell, length by value |
| Icon sets and delta arrows | classes by thresholds, ▲ / ▼ by sign |
| Row line and column bars | an axes over a row or column, mapped to the cell centres |
| Footnote marks | marks after the cell text, notes listed below the table |
| Brackets and braces | on one side of a selection, with a label |
| Colour key and connectors to a chart | swatches in label cells, lines from a cell to a chart |
| Badges | small boxed text next to a cell |
| Callouts, margin axes, focus, gradients, stripes, images | after 0.2 |
