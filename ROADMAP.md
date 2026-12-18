# Roadmap
Styled overlay layers (span cells, shading, multi-level headers) for matplotlib, blume and plottable tables.

## In progress
## Todo
- [ ] [Type check passes in CI](#type-check-passes-in-ci)
## Review
## Ideas
- Rows: the label column does not grow for long row labels, so they are clipped (e.g. at font size 11); an auto width or a `label_width` in em. From the gallery worker.
- Rows: an empty row `("_", None)` turns whole-number columns to float, so the table shows "412.0"; `mtl.table` could restore the column dtype after dropping empty rows (the gallery uses `dtype="Int64"`). From the gallery worker.
- Headers: without `header=`, a column MultiIndex repeats the top label in every cell; a spanning default (e.g. `plain_header`) would look right out of the box. From the gallery worker.
- Core: no public way to hide header or label texts, and in `t.artist.get_celld()` the label column is 0, not matplotlib's -1; a `t.header.set(visible=False)`-like call or a line in `devdocs/memory.md`. From the gallery worker.
- Docs: `devdocs/design-table-object.md` still describes the old helpers (module table, `make_table` as a thin wrapper); mark it as history or update it to `mtl.table`. From the hard-cut worker.
- Layers: `map_cells` skips cells without a value, so a missing value in a selection stays unshaded; a keyword such as `skip_missing=False` would draw on them too. Public API, so not built. From the layers worker.
- Layers: `sel.transform` is the union box, so one patch on a selection that skips title or empty rows also covers them; a per-cell form (`map_cells`) is the answer, and the gallery should show it. From the placement worker.
- Core: `_styled.apply` sets Styler styles on matplotlib cells directly; once `Selection.set` exists (design note section 7), route it through `.set`, so Styler styles and user `.set` calls work together and are recorded. From the Styler worker.
- Core: column widths in em or points that stay fixed when the figure is resized (today widths are axes fractions, so a row-label column set in em is converted once at build). From the header/row worker.

## Topics

### First release (0.1)
Goal (owner, 2026-12-18): a first release as fast as possible; minor releases may still break the API. The general-purpose table pieces live here. Decided: a table object built in steps, with `make_table` as a thin wrapper; keep the matplotlib, blume and plottable back ends; 0.1 holds all modules below. The gallery gets one section per module, each showing several configurations and use cases. Interface (owner, 2026-12-18): flat, everything public at the top level with clean names (e.g. `mtl.booktabs`, `mtl.expand_periods`), for discoverability; modules stay internal; the end goal, refactoring towards it is allowed. Design: `devdocs/design-table-object.md` (approved 2026-12-18); layers: `devdocs/brainstorm-layers.md` (accepted 2026-12-18). Name kept: mpltablelayers, tagline "Tables for matplotlib, built from layers".

### Release

#### Type check passes in CI
done when: the `typecheck` job of `.github/workflows/lint.yml` (`uv run ty check`) passes on main
- It has failed on most pushes since before 0.1 (69 diagnostics on 31a7bf3, e.g. `index-out-of-bounds` in `periods.py:69` and matplotlib stub mismatches); the prek job passes. Fix real errors, configure `ty` rules or excludes for stub noise.
- Delete the `PYPI_API_TOKEN` secret, no longer used since trusted publishing (owner).
