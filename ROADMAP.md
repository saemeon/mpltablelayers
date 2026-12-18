# Roadmap
Styled overlay layers (span cells, shading, multi-level headers) for matplotlib, blume and plottable tables.

## In progress
- [ ] [Data bars and icons](#data-bars-and-icons)
- [ ] [Footnote marks](#footnote-marks)
- [ ] [Brackets and badges](#brackets-and-badges)
- [ ] [Table-to-chart links](#table-to-chart-links)
## Todo
## Review
## Ideas
- Rows: a `label_width=` keyword on `mtl.table` (in em) that fixes the label-column width and turns the fit off; today the fit only grows the column, so it cannot be made narrower. Not in 0.1.1 (coordinator, 2026-12-18). From the first-look worker.
- Core: no public way to hide header or label texts, and in `t.artist.get_celld()` the label column is 0, not matplotlib's -1; a `t.header.set(visible=False)`-like call or a line in `devdocs/memory.md`. From the gallery worker.
- Docs: `devdocs/design-table-object.md` still describes the old helpers (module table, `make_table` as a thin wrapper); mark it as history or update it to `mtl.table`. From the hard-cut worker.
- Layers: `map_cells` skips cells without a value, so a missing value in a selection stays unshaded; a keyword such as `skip_missing=False` would draw on them too. Public API, so not built. From the layers worker.
- Layers: `sel.transform` is the union box, so one patch on a selection that skips title or empty rows also covers them; a per-cell form (`map_cells`) is the answer, and the gallery should show it. From the placement worker.
- Core: `_styled.apply` sets Styler styles on matplotlib cells directly; once `Selection.set` exists (design note section 7), route it through `.set`, so Styler styles and user `.set` calls work together and are recorded. From the Styler worker.
- Core: column widths in em or points that stay fixed when the figure is resized (today widths are axes fractions, so a row-label column set in em is converted once at build). From the header/row worker.

## Topics

### Release 0.2
Goal (owner, 2026-12-18): new features before the house-package port, which another session does. Each feature is a configuration of the base layers, in its own module, with a gallery example. The coordinator decides new public names (matplotlib/pandas vocabulary) and logs them; the owner reviews them in the gallery before 0.2.

#### Data bars and icons
done when: a bar inside each cell of a selection, length by value (shared scale, negative values, NaN skipped); icon sets by thresholds and ▲/▼ delta arrows by sign; tests by drawn bounds; gallery example(s)

#### Footnote marks
done when: a mark (number or symbol) after a cell's text, and the notes listed below the table in mark order; marks stay attached when the table moves or resizes; tests; gallery example

#### Brackets and badges
done when: a bracket or brace on one side of a selection with a label; a small boxed text next to a cell; both follow layout changes; tests; gallery example

#### Table-to-chart links
done when: an axes over a whole row or column with its x or y mapped to the cell centres; a colour key (swatch) in label cells; lines from a cell to a point in a chart axes; tests; gallery example


### First release (0.1)
Goal (owner, 2026-12-18): a first release as fast as possible; minor releases may still break the API. The general-purpose table pieces live here. Decided: a table object built in steps, with `make_table` as a thin wrapper; keep the matplotlib, blume and plottable back ends; 0.1 holds all modules below. The gallery gets one section per module, each showing several configurations and use cases. Interface (owner, 2026-12-18): flat, everything public at the top level with clean names (e.g. `mtl.booktabs`, `mtl.expand_periods`), for discoverability; modules stay internal; the end goal, refactoring towards it is allowed. Design: `devdocs/design-table-object.md` (approved 2026-12-18); layers: `devdocs/brainstorm-layers.md` (accepted 2026-12-18). Name kept: mpltablelayers, tagline "Tables for matplotlib, built from layers".

### Release
