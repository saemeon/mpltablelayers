# Roadmap
Styled overlay layers (span cells, shading, multi-level headers) for matplotlib, blume and plottable tables.

## In progress
## Todo
- [ ] [First-look fixes for 0.1.1](#first-look-fixes-for-011)
- [ ] [Type check passes in CI](#type-check-passes-in-ci) (owner)
## Review
## Ideas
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

#### First-look fixes for 0.1.1
done when: each fix has a regression test seen failing first, the gallery drops its workarounds for it, and CHANGELOG "Unreleased" lists it
- [ ] The row-label column grows to fit long labels (no clipping at the table's font size), with a way to set its width if the user wants
- [ ] An empty row (`("_", None)` or `""`) keeps whole-number columns as integers, so no "412.0"; the gallery's `dtype="Int64"` workaround goes
- [ ] A column MultiIndex without `header=` spans its upper levels instead of repeating the label in every cell (default style, e.g. `plain_header`)
- Owner, 2026-12-18: these three first, before the house-package port. From the gallery worker.

#### Type check passes in CI
done when: the `typecheck` job of `.github/workflows/lint.yml` (`uv run ty check`) passes on main
- [x] `uv run ty check` passes locally (was 69 errors; no real bug; 6 `ty: ignore` where the matplotlib stubs are wrong); checked by the coordinator 2026-12-18. CI "Checks" passed on 91a70da.
- [ ] Delete the `PYPI_API_TOKEN` secret, no longer used since trusted publishing (owner).
