# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

from ._select.headers import (
    HeaderLayout,
    HeaderSpan,
    HeaderStyle,
    booktabs,
    boxed,
    breaks,
    expand,
    grouped,
)
from ._select.headers import plain as plain_header
from ._select.periods import parse as parse_period
from ._select.rows import RowLayout, RowStyle
from ._select.rows import columns as label_columns
from ._select.rows import indent as indented_rows
from ._select.rows import titles as title_rows
from ._select.spec import Region, TableSpec, Track
from ._table import Table, table
from ._version import __version__ as __version__
from .align import align_below, align_beside
from .brackets import add_badge, add_bracket
from .cellaxes import (
    add_axes,
    cell_bar,
    cell_bullet,
    cell_dot,
    cell_range,
    cell_sparkline,
    cell_winloss,
    plot_column,
)
from .cellmarks import data_bars, delta_arrows, icons
from .footnotes import add_footnote
from .grid import Selection
from .highlight import (
    highlight_between,
    highlight_max,
    highlight_min,
    highlight_null,
)
from .layers import (
    AxesLayer,
    Layer,
    LayerGroup,
    LinkLayer,
    PatchLayer,
    PathLayer,
    TextLayer,
    add_note,
    annotate,
    heat,
    map_cells,
    outline,
    rule,
    selection_transform,
    shade,
    span,
)
from .links import add_color_key, add_column_axes, add_connection, add_row_axes
from .styler import CellStyle, StyledTable, read_styler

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
    "HeaderSpan",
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
    "add_badge",
    "add_bracket",
    "add_color_key",
    "add_column_axes",
    "add_connection",
    "add_footnote",
    "add_note",
    "add_row_axes",
    "align_below",
    "align_beside",
    "annotate",
    "booktabs",
    "boxed",
    "breaks_empty_labels",
    "breaks_frequency",
    "cell_bar",
    "cell_bullet",
    "cell_dot",
    "cell_range",
    "cell_sparkline",
    "cell_winloss",
    "data_bars",
    "delta_arrows",
    "expand_auto",
    "expand_datetimes",
    "expand_intervals",
    "expand_periods",
    "expand_split",
    "grouped",
    "heat",
    "highlight_between",
    "highlight_max",
    "highlight_min",
    "highlight_null",
    "icons",
    "indented_rows",
    "label_columns",
    "map_cells",
    "outline",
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
]
