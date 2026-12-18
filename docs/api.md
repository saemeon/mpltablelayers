# API reference

Every public name is importable from `mpltablelayers`.

```{eval-rst}
.. currentmodule:: mpltablelayers
```

## Table

```{eval-rst}
.. autofunction:: table
.. autoclass:: Table
   :members: loc, iloc, cells, header, labels, add_note, plot_column, plot, align_below, align_beside, wrap
```

Selections take conditions as pandas' `.loc` does: a boolean mask, a function of `t.data`, or in the row position a `pd.col` expression (pandas 3), e.g. `t.loc[pd.col("Q4") > 10, "Q4"]` or `t.loc[:, lambda d: d.columns.str.startswith("Q")]`. A key a selection cannot use raises an error.

Index levels count as names, where pandas has no answer. In the row position, `pd.col` names a data column or a row-index level, as `DataFrame.query` resolves names, e.g. `t.loc[pd.col("region") == "North"]`; a name that is both raises an error. In the column position of `t.loc` and in `t.header`, `pd.col` names a column level, e.g. `t.header[:, pd.col("year") == "2026"]`. Unnamed levels are `0`, `1`, .... `t.header` also takes a column level name for its header row (`t.header["year", :]`), and `t.labels` a row level, by int or name, for its label cells (`t.labels[:, "shop"]`).

## Placement

```{eval-rst}
.. autoclass:: TableSpec
.. autoclass:: Region
.. autoclass:: Track
.. autoclass:: Selection
```

`Selection.set` sets the properties of the selected cells, their texts and their rows: cell edges and fills, text look and alignment, row heights and column widths. Header styles, row styles and a pandas Styler apply their settings through it.

```{eval-rst}
.. automethod:: Selection.set
```

`Selection.where` keeps the selected cells that meet a condition, as pandas' `where`. The result may have gaps; layers then draw one shape per cell.

Selections of the same table combine as `pandas.Index` does: `a | b` (cells of either), `a & b` (cells of both) and `a - b` (cells of `a` not in `b`). The result may have gaps.

```{eval-rst}
.. automethod:: Selection.where
```

`Selection.iter_cells` yields each selected cell as a selection of one cell, in reading order, for a loop over the cells.

```{eval-rst}
.. automethod:: Selection.iter_cells
```

`t.rows[key]` selects whole drawn rows, row-label columns included, by keys as `.loc` takes for the rows. An empty row (a key without drawn label and values, e.g. `"_chart"` or `("_", None)`) is not in `t.data`, but `t.rows`, `t.loc` and `t.labels` reach it by its key.

```{eval-rst}
.. autoproperty:: Table.rows
```

`t.titles` selects the title rows that a row style inserts, title texts included. `t.titles[key]` selects title rows by their labels, e.g. `t.titles["Fruit"]`.

```{eval-rst}
.. autoproperty:: Table.titles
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

## Row labels

```{eval-rst}
.. autoclass:: RowLayout
   :members: from_frame
.. autoclass:: RowStyle
```

The presets `indented_rows`, `title_rows` and `label_columns` are `RowStyle` values.

## Alignment

```{eval-rst}
.. autofunction:: align_below
.. autofunction:: align_beside
```

## Layers

```{eval-rst}
.. autoproperty:: Table.artists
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
.. autofunction:: outline
.. autofunction:: rule
.. autofunction:: heat
.. autofunction:: data_bars
.. autofunction:: icons
.. autofunction:: delta_arrows
.. autofunction:: highlight_max
.. autofunction:: highlight_min
.. autofunction:: highlight_between
.. autofunction:: highlight_null
.. autofunction:: add_note
.. autofunction:: add_footnote
.. autofunction:: annotate
.. autofunction:: add_bracket
.. autofunction:: add_badge
.. autofunction:: selection_transform
```

## Charts in cells

`sel.add_axes(pad=0, *, axis_off=True, **kwargs)` is `add_axes(sel, ...)`. `t.plot(col, fn, **kwargs)` is `plot_column(t, col, fn, **kwargs)`.

```{eval-rst}
.. autofunction:: add_axes
.. autofunction:: plot_column
.. autofunction:: cell_bar
.. autofunction:: cell_sparkline
.. autofunction:: cell_dot
.. autofunction:: cell_range
.. autofunction:: cell_winloss
.. autofunction:: cell_bullet
```

## Links to charts

`sel.add_row_axes(...)`, `sel.add_column_axes(...)`, `sel.add_color_key(...)` and `sel.add_connection(...)` are the functions below with `sel` first.

```{eval-rst}
.. autofunction:: add_row_axes
.. autofunction:: add_column_axes
.. autofunction:: add_color_key
.. autofunction:: add_connection
```

## pandas Styler

An import route for existing pandas styles; see [Import a pandas Styler](styler.md) for what it reads and leaves out.

```{eval-rst}
.. autofunction:: read_styler
.. autoclass:: StyledTable
.. autoclass:: CellStyle
```
