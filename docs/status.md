# What is supported

mpltablelayers is heading for its first release, 0.1. This page lists each feature with its status. It follows the project roadmap of 2026-12-18.

| Status | Meaning |
|---|---|
| **Available** | Drawn by today's code. The link goes to its example. |
| **Layout available** | Today's code computes the layout (texts, spans, styles). The example draws it with today's functions; the coming `Table` object will draw it itself. |
| **In progress** | Being built now. |
| **Planned for 0.1** | Part of the first release. |
| **Later** | After 0.1. |

## Available

| Feature | Functions | Example |
|---|---|---|
| Shade behind cells | `add_table_multispan_cell` | [Background shading](auto_examples/layers/plot_4_background.rst) |
| Cover cells, e.g. censored values | `add_table_multispan_cell` | [Foreground overlay](auto_examples/layers/plot_5_foreground.rst) |
| Text across several cells | `add_table_multispan_cell` | [Span text](auto_examples/layers/plot_6_span_text.rst) |
| Circle or ellipse around cells | `add_table_cell_annotation`, `CellEllipse` | [Circle cell highlight](auto_examples/layers/plot_9_circle_cell.rst) |
| Arrow from a text to a cell | `add_table_arrow_annotation` | [Point to cell](auto_examples/layers/plot_8_point_to_cell.rst) |
| Mathtext in cells (`$...$`); `make_table` detects LaTeX | matplotlib text, `make_table` | [LaTeX cell content](auto_examples/layers/plot_7_latex_cell.rst) |
| Several layers on one table | all of the above | [Matplotlib table](auto_examples/layers/plot_0_matplotlib_shading.rst), [Life calendar](auto_examples/layers/plot_3_life_calendar.rst) |
| Multi-level header from a column MultiIndex | `add_hierarchical_header`, `resolve_header_spans` | [Hierarchical header](auto_examples/headers/plot_hierarchical_header.rst), [Styled](auto_examples/headers/plot_hierarchical_header_styled.rst), [With logo](auto_examples/headers/plot_hierarchical_header_with_logo.rst) |
| Styles per table, row, column, cell or range | `apply_table_*_property` | [Styled hierarchical header](auto_examples/headers/plot_hierarchical_header_styled.rst) |
| A table from a DataFrame in one call, with title rows, empty rows and span breaks | `make_table` | [Row labels](auto_examples/rows/plot_1_row_layout.rst) |
| blume tables | the same functions | [blume](auto_examples/integrations/plot_1_blume_shading.rst) |
| plottable tables | `add_plottable_multispan_cell`, `add_plottable_cell_annotation` | [plottable](auto_examples/integrations/plot_2_plottable_shading.rst) |

## Layout available, drawing planned for 0.1

| Feature | Functions | Example |
|---|---|---|
| Header levels from `Period` columns (the year above) | `HeaderLayout.from_columns`, `expand_periods` | [Period columns](auto_examples/headers/plot_1_period_columns.rst) |
| Break rules for header spans | `breaks_frequency`, `breaks_empty_labels` | [Period columns](auto_examples/headers/plot_1_period_columns.rst) |
| Header levels from timestamp, interval and text columns | `expand_datetimes`, `expand_intervals`, `expand_split`, `expand_auto` | [Column types](auto_examples/headers/plot_2_column_types.rst) |
| Header styles as values | `HeaderStyle`, `plain_header`, `booktabs`, `boxed`, `grouped` | not yet: the styles need the `Table` object |
| Row labels from a row MultiIndex: indent, parents, titles, empty rows, `"_"` markers | `RowLayout.from_frame` | [Row labels](auto_examples/rows/plot_1_row_layout.rst) |
| Row styles as values | `RowStyle`, `indented_rows`, `title_rows`, `label_columns` | not yet: the styles need the `Table` object |
| Cell styles, formats and hidden rows from a pandas Styler | `read_styler`, `StyledTable`, `CellStyle` | [pandas Styler](auto_examples/styler/plot_1_read_styler.rst) |
| Cells selected by pandas keys (labels, tuples, slices, masks) and by drawn position | `TableSpec`, `Selection` (`.loc`, `.iloc`, `.cells`) | not yet: section "Placement" comes with the `Table` object |

## In progress

| Feature | Notes |
|---|---|
| Layout core | Each selection exposes its place as a matplotlib transform (`Selection.transform`), kept up to date by one layout hook per table. Then `ax.annotate(..., xycoords=sel.transform)` and `ConnectionPatch` point at cells. |
| `Table` object | Built in steps on the layout core; `make_table` becomes a thin wrapper. |

## Planned for 0.1

| Feature | Notes |
|---|---|
| Headers drawn through a style | the presets `plain_header`, `booktabs`, `boxed`, `grouped` and a custom `HeaderStyle` |
| Row labels drawn through a style | the presets `indented_rows`, `title_rows`, `label_columns`; indent in em |
| pandas Styler drawn by the `Table` object | a Styler and explicit calls compose |
| Base layers | `PatchLayer`, `PathLayer`, `TextLayer`, `AxesLayer`, `LinkLayer`, and a per-cell `map` |
| Shapes on a selection | shade, span, ellipse, circle, box and rounded box through `Selection.add_patch` |
| Rules | a line above or below rows, trimmed to its columns (booktabs `cmidrule`) |
| Heat colouring | each cell filled by its value through a colormap |
| Note below the table | e.g. the source |
| Annotations on a selection | `Selection.annotate`, as matplotlib's `annotate` |
| Charts in cells | an axes over a cell or a span of cells; sparklines, bars with a shared scale |
| Table aligned to an axes | column edges below an x axis (dates too), rows beside horizontal bars |
| Selections drawn | `.loc` with tuples, slices and masks; `.iloc` and `.cells` after inserted rows |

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
