# Memory

Gotchas, quirks and "deliberate, not a bug". Curated: rewrite entries as things change. Under about 100 lines.

## Table API
- **Z-order bands of a table made by `mtl.table`.** The back end draws the cell fills as a separate artist at zorder 0.5, and the table draws its cell edges and texts at 2.5. So a patch (default zorder 1) or a line (2) placed on `sel.transform` without a zorder sits between a cell's fill and its text, and a text (3) sits above both. An invisible artist at zorder -inf runs the table layout first in the axes, so no element draws with last frame's cell positions. The fill no longer depends on `visible_edges`.
- **`cell.visible_edges = ""` removes the fill, not only the border, on a raw matplotlib table.** Matplotlib's `Cell.get_path()` emits only MOVETO codes when no edge is visible, so the rectangle is not closed and not filled. To hide a border but keep the background colour, use `cell.set_linewidth(0); cell.set_edgecolor("none")`. Tables made by `mtl.table` do not have this problem: the back end draws the fills.
- **A text over several cells is a separate `Text`, not a cell text.** Header labels over several columns and title texts are `_cellprops.SpanText`s, registered in `Table._span_texts` for every cell they cover. `Selection.set` sends text keys of a covered cell to the span text only; the empty cell text below keeps its old properties. Reach such a text with `set`, not by gid.
- **matplotlib's `Cell` centres its text at each draw, whatever its `va`.** Our cells (`_BackFill`, `_BlumeCell`) move a `"top"`/`"bottom"` text after that; a raw matplotlib table does not.
- **Elements follow the cells at the next layout, not at once.** The layout hook runs after `Table._update_positions` (each draw, `get_window_extent`, tight layout). A manual `cell.set_x` is undone there.

- **Cell sizes are laid out at each draw, from `Table.backend.sizes` (`_sizes.py`).** `cell.set_width`, `set_height` and `t.artist.scale` are replaced at the next draw; change sizes with `Selection.set(width=, height=)`. An em is the table's base font size (`fontsize`, else 10 pt), not the size after the auto shrink, which depends on the widths. Tests that need a grid of equal columns use `tests/sizing.equal_columns`.

## pandas
- **A label slice on the rows of a drawn table often fails.** The rows keep their drawn order, so a row MultiIndex is rarely sorted, and pandas slices a MultiIndex by labels only if it is sorted (`UnsortedIndexError`). `t.loc` says so; use a list of keys, a mask or `.iloc`. The lookups themselves would warn (`PerformanceWarning`) on each call; `grid` silences that warning.
- **A mask for `t.loc` has one value per row of `t.data`, not of the input frame.** Empty rows such as `("_", None)` are left out of `t.data` (`RowLayout.from_frame`), so a mask built on the input frame is too long. Build it on `t.data`. A `""` label without values is an empty row too (in a flat index as well), so a grid of blank cells needs real labels, e.g. `index=range(n)`; a frame of empty rows only raises.
- **In pandas 3, `pd.Index(multiindex)` returns an Index of tuples, not the MultiIndex.** `TableSpec` keeps an existing Index unchanged for this reason.
- **`pd.col` (pandas 3.0+) is a row condition only.** pandas evaluates an `Expression` only where it accepts `lambda df: ...` (`com.apply_if_callable`): `.loc` row position, `[]`, `where`, `mask`, `assign`, `.loc[...] = v`. It fails with an error in the `.loc` column position, `iloc`, `query`, `groupby` and `sort_values`. `pd.col("2025")` on a MultiIndex top level makes `where` return all NaN, silently. `callable(expr)` is True but `expr(df)` builds a new expression instead of evaluating it, `bool(expr)` is True, and `hasattr(expr, <any name>)` is True: check `isinstance(key, pandas.api.typing.Expression)` before any duck typing or callable test. No public way to evaluate it (`_eval_expression` is private). Needs pandas 3, so Python 3.11; on our 3.10 floor pandas 2.3 has no `pd.col`. Check script: `tmp/pdcol_check.py` (2026-12-18).

## Docs
- **sphinx-gallery reads example text as reST, not Markdown.** It copies docstrings, `# %%` text cells and `GALLERY_HEADER.rst` into generated `.rst` pages; MyST applies only to `docs/*.md`.

## Transforms
- **A custom non-affine transform under a `Line2D` keeps the line at its first layout.** Nothing resets its invalid flag, and affine children send only AFFINE_ONLY, so the cached `TransformedPath` goes stale. Fix: `pass_through = True` and FULL invalidation (private matplotlib API; `brackets.py`). Tests on `get_window_extent` or `get_transform().transform()` recompute and miss this: guard such artists with rendered pixels after a resize.
- **With a function scale, matplotlib caches the view box in scaled coordinates.** Stale limits can still draw right until something recomputes them, so a test of a refit scale must set the limits after the resize, not only resize (`links.py`).
