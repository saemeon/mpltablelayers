# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
Before 1.0, a minor release can break the API.

## [Unreleased]

First release (0.1).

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

[Unreleased]: https://github.com/saemeon/mpltablelayers/commits/main
