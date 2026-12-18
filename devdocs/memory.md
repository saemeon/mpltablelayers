# Memory

Gotchas, quirks and "deliberate, not a bug". Curated: rewrite entries as things change. Under about 100 lines.

## Table API
- **`cell.visible_edges = ""` removes the fill, not only the border.** Matplotlib's `Cell.get_path()` emits only MOVETO codes when no edge is visible, so the rectangle is not closed and not filled. To hide a border but keep the background colour, use `cell.set_linewidth(0); cell.set_edgecolor("none")`.
- **`add_table_multispan_cell(y0x0=...)` anchors at the bottom-left**, and `height` grows upward (matplotlib draws smaller row indices higher). To cover data rows 3–7, pass `y0x0=(7, col), height=5`, not `y0x0=(3, col), height=5`.
- **`add_table_multispan_cell` defaults to `zorder=-1`** (background shading). For spans that must paint over the cells below (banners, category headers, total rules), pass `zorder=2` or higher. The same applies to `add_hierarchical_header`: add `"zorder": 2` to `default_properties` if the cells below have a fill.
