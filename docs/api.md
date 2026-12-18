# API reference

Every public name is importable from `mpltablelayers`.

```{eval-rst}
.. currentmodule:: mpltablelayers
```

## Table

```{eval-rst}
.. autofunction:: table
.. autoclass:: Table
   :members: wrap
```

### Table builder

`make_table(df, ax=None, **kwargs)` builds a styled matplotlib table from a DataFrame.
Its docstring is not yet in numpydoc form, so it is not rendered here: see `help(mpltablelayers.make_table)`.

## Placement

```{eval-rst}
.. autoclass:: TableSpec
.. autoclass:: Region
.. autoclass:: Track
.. autoclass:: Selection
```

## Headers

### Header layout

```{eval-rst}
.. autoclass:: HeaderLayout
   :members: from_columns, blanked, nlevels
.. autoclass:: HeaderSpan
.. autofunction:: parse_period
```

### Expanders and break rules

```{eval-rst}
.. autofunction:: expand_periods
.. autofunction:: expand_datetimes
.. autofunction:: expand_intervals
.. autofunction:: expand_split
.. autofunction:: expand_auto
.. autofunction:: breaks_empty_labels
.. autofunction:: breaks_frequency
```

### Header styles

```{eval-rst}
.. autoclass:: HeaderStyle
```

The presets `plain_header`, `booktabs`, `boxed` and `grouped` are `HeaderStyle` values.

### Drawn headers

```{eval-rst}
.. autofunction:: resolve_header_spans
.. autofunction:: add_hierarchical_header
```

## Row labels

```{eval-rst}
.. autoclass:: RowLayout
   :members: from_frame
.. autoclass:: RowStyle
```

The presets `indented_rows`, `title_rows` and `label_columns` are `RowStyle` values.

## pandas Styler

```{eval-rst}
.. autofunction:: read_styler
.. autoclass:: StyledTable
.. autoclass:: CellStyle
```

## Alignment

```{eval-rst}
.. autofunction:: align_below
.. autofunction:: align_beside
```

## Span cells

```{eval-rst}
.. autofunction:: add_table_multispan_cell
.. autofunction:: add_plottable_multispan_cell
.. autoclass:: SpanCell
```

## Cell annotations

```{eval-rst}
.. autofunction:: add_table_cell_annotation
.. autofunction:: add_table_arrow_annotation
.. autofunction:: add_plottable_cell_annotation
.. autoclass:: CellEllipse
```

## Layers

```{eval-rst}
.. autoclass:: Layer
.. autoclass:: PatchLayer
.. autoclass:: PathLayer
.. autoclass:: TextLayer
.. autoclass:: AxesLayer
.. autoclass:: LinkLayer
.. autoclass:: LayerGroup
.. autofunction:: map_cells
.. autofunction:: shade
.. autofunction:: span
.. autofunction:: add_patch
.. autofunction:: rule
.. autofunction:: heat
.. autofunction:: add_note
.. autofunction:: annotate
.. autofunction:: selection_transform
```

## Charts in cells

`sel.add_axes(pad=0, **kwargs)` is `add_axes(sel, ...)`. `t.plot(col, fn, **kwargs)` is `plot_column(t, col, fn, **kwargs)`.

```{eval-rst}
.. autofunction:: add_axes
.. autofunction:: plot_column
.. autofunction:: cell_bar
.. autofunction:: cell_sparkline
.. autofunction:: cell_dot
.. autofunction:: cell_range
```

## Cell styling

```{eval-rst}
.. autofunction:: apply_table_property
.. autofunction:: apply_table_cell_property
```

`apply_table_row_property`, `apply_table_col_property` and `apply_table_range_property` apply a property dictionary to a row, a column or a range of cells.
Their docstrings are not yet in numpydoc form, so they are not rendered here.
