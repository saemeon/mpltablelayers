"""Selection engine: the table spec, its layouts and key resolution, in pandas only.

Imports no matplotlib; `mpltablelayers.Selection` wraps its `Cells` for drawing.
"""

from .cells import Cell, Cells
from .headers import HeaderLayout
from .keys import Indexer, body, cells, header, iloc, labels, loc, rows, titles
from .rows import RowLayout
from .spec import Region, TableSpec, Track

__all__ = [
    "Cell",
    "Cells",
    "HeaderLayout",
    "Indexer",
    "Region",
    "RowLayout",
    "TableSpec",
    "Track",
    "body",
    "cells",
    "header",
    "iloc",
    "labels",
    "loc",
    "rows",
    "titles",
]
