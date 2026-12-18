# Memory

Gotchas, quirks and "deliberate, not a bug". Curated: rewrite entries as things change. Under about 100 lines.

## Table API
- **Z-order bands of a table made by `mtl.table`.** The back end draws the cell fills as a separate artist at zorder 0.5, and the table draws its cell edges and texts at 2.5. So a patch (default zorder 1) or a line (2) placed on `sel.transform` without a zorder sits between a cell's fill and its text, and a text (3) sits above both. An invisible artist at zorder -inf runs the table layout first in the axes, so no element draws with last frame's cell positions. The fill no longer depends on `visible_edges`.
- **`cell.visible_edges = ""` removes the fill, not only the border, on a raw matplotlib table.** Matplotlib's `Cell.get_path()` emits only MOVETO codes when no edge is visible, so the rectangle is not closed and not filled. To hide a border but keep the background colour, use `cell.set_linewidth(0); cell.set_edgecolor("none")`. Tables made by `mtl.table` do not have this problem: the back end draws the fills.
- **Elements follow the cells at the next layout, not at once.** The layout hook runs after `Table._update_positions` (each draw, `get_window_extent`, tight layout). A manual `cell.set_x` is undone there; change sizes (`set_width`, `scale`) instead.
- **`mpltablelayers.table` is the function; the module `table.py` has the same name.** `__init__.py` assigns the function after the imports; ruff's import sorter would move an import. mkdocstrings resolves `mpltablelayers.table` to the module, so `docs/api.md` uses `mpltablelayers._table.table`.
- **`add_table_multispan_cell(y0x0=...)` anchors at the bottom-left**, and `height` grows upward (matplotlib draws smaller row indices higher). To cover data rows 3–7, pass `y0x0=(7, col), height=5`, not `y0x0=(3, col), height=5`.
- **`add_table_multispan_cell` defaults to `zorder=-1`** (background shading). For spans that must paint over the cells below (banners, category headers, total rules), pass `zorder=2` or higher. The same applies to `add_hierarchical_header`: add `"zorder": 2` to `default_properties` if the cells below have a fill.

## pandas
- **A label slice on the rows of a drawn table often fails.** The rows keep their drawn order, so a row MultiIndex is rarely sorted, and pandas slices a MultiIndex by labels only if it is sorted (`UnsortedIndexError`). `t.loc` says so; use a list of keys, a mask or `.iloc`. The lookups themselves would warn (`PerformanceWarning`) on each call; `grid` silences that warning.
- **A mask for `t.loc` has one value per row of `t.data`, not of the input frame.** Empty rows such as `("_", None)` are left out of `t.data` (`RowLayout.from_frame`), so a mask built on the input frame is too long. Build it on `t.data`.
- **In pandas 3, `pd.Index(multiindex)` returns an Index of tuples, not the MultiIndex.** `TableSpec` keeps an existing Index unchanged for this reason.

## Docs
- **sphinx-gallery reads example text as reST, not Markdown.** It copies docstrings, `# %%` text cells and `GALLERY_HEADER.rst` into generated `.rst` pages; MyST applies only to `docs/*.md`.
