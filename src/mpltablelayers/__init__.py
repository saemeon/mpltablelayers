# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

from ._spec import Region, TableSpec, Track
from ._table import Table
from ._table import table as _table_function
from ._version import __version__ as __version__
from .align import align_below, align_beside
from .annotations import (
    CellEllipse,
    add_plottable_cell_annotation,
    add_table_arrow_annotation,
    add_table_cell_annotation,
)
from .cellaxes import (
    add_axes,
    cell_bar,
    cell_dot,
    cell_range,
    cell_sparkline,
    plot_column,
)
from .grid import Selection
from .headers import HeaderLayout, HeaderStyle, booktabs, boxed, breaks, expand, grouped
from .headers import plain as plain_header
from .layers import (
    AxesLayer,
    Layer,
    LayerGroup,
    LinkLayer,
    PatchLayer,
    PathLayer,
    TextLayer,
    add_note,
    add_patch,
    annotate,
    heat,
    map_cells,
    rule,
    selection_transform,
    shade,
    span,
)
from .periods import parse as parse_period
from .plottable_compat import add_plottable_multispan_cell
from .rows import RowLayout, RowStyle
from .rows import columns as label_columns
from .rows import indent as indented_rows
from .rows import titles as title_rows
from .styler import CellStyle, StyledTable, read_styler
from .table import (
    HeaderSpan,
    SpanCell,
    add_hierarchical_header,
    add_table_multispan_cell,
    apply_table_cell_property,
    apply_table_col_property,
    apply_table_property,
    apply_table_range_property,
    apply_table_row_property,
    make_table,
    resolve_header_spans,
)

# After the imports: the function shadows the module `table` of the same name.
table = _table_function

# Flat names for the namespaced helpers (owner, 2026-12-18: flat interface).
expand_periods = expand.periods
expand_datetimes = expand.datetimes
expand_intervals = expand.intervals
expand_split = expand.split
expand_auto = expand.auto
breaks_empty_labels = breaks.empty_labels
breaks_frequency = breaks.frequency

__all__ = [
    "AxesLayer",
    "CellStyle",
    "HeaderLayout",
    "HeaderStyle",
    "Layer",
    "LayerGroup",
    "LinkLayer",
    "PatchLayer",
    "PathLayer",
    "Region",
    "RowLayout",
    "RowStyle",
    "Selection",
    "StyledTable",
    "Table",
    "TableSpec",
    "TextLayer",
    "Track",
    "add_axes",
    "add_note",
    "add_patch",
    "align_below",
    "align_beside",
    "annotate",
    "booktabs",
    "cell_bar",
    "cell_dot",
    "cell_range",
    "cell_sparkline",
    "boxed",
    "breaks_empty_labels",
    "breaks_frequency",
    "expand_auto",
    "expand_datetimes",
    "expand_intervals",
    "expand_periods",
    "expand_split",
    "grouped",
    "heat",
    "indented_rows",
    "label_columns",
    "map_cells",
    "parse_period",
    "plain_header",
    "plot_column",
    "read_styler",
    "rule",
    "selection_transform",
    "shade",
    "span",
    "table",
    "title_rows",
    "CellEllipse",
    "HeaderSpan",
    "SpanCell",
    "add_hierarchical_header",
    "add_plottable_cell_annotation",
    "add_plottable_multispan_cell",
    "add_table_arrow_annotation",
    "add_table_cell_annotation",
    "add_table_multispan_cell",
    "apply_table_cell_property",
    "apply_table_col_property",
    "apply_table_property",
    "apply_table_range_property",
    "apply_table_row_property",
    "make_table",
    "resolve_header_spans",
]
