# Roadmap
Styled overlay layers (span cells, shading, multi-level headers) for matplotlib, blume and plottable tables.

## In progress
- [ ] [Selection.set](#selectionset)
## Todo
- [ ] [Sizes in points at draw](#sizes-in-points-at-draw)
- [ ] [Header style options](#header-style-options)
- [ ] [Title row options](#title-row-options)
## Review
## Ideas
- Rows: an empty row at the end of the data is dropped, so it cannot hold a chart row under the table (the natural use of `add_row_axes`); today a labelled row with blank `formats` does it. From the chart-links worker.
- Gallery: a test that each example's built page has one image per figure; splitting one figure over several `# %%` cells silently loses later layers. From the chart-links worker.
- Layers: brackets and badges are tested on matplotlib only, not on plottable. From the brackets worker.
- Docs: `devdocs/design-table-object.md` still describes the old helpers (module table, `make_table` as a thin wrapper); mark it as history or update it to `mtl.table`. From the hard-cut worker.
- Layers: `map_cells` skips cells without a value, so a missing value in a selection stays unshaded; a keyword such as `skip_missing=False` would draw on them too. Public API, so not built. From the layers worker.
- Layers: `sel.transform` is the union box, so one patch on a selection that skips title or empty rows also covers them; a per-cell form (`map_cells`) is the answer, and the gallery should show it. From the placement worker.

## Topics

### Release 0.2
Goal (owner, 2026-12-18): new features before the house-package port, which another session does. Each feature is a configuration of the base layers, in its own module, with a gallery example. The coordinator decides new public names (matplotlib/pandas vocabulary) and logs them; the owner reviews them in the gallery before 0.2.
Scope (owner, 2026-12-18): 0.2 also holds the layout control from a house-style wrapper built on 0.1.1 (14 points, items below). The release waits for all of them.

#### Selection.set
done when: `Selection.set` sets cell properties (height, vertical alignment, edge width, visible edges, text properties) on any selection, header and title rows included; `HeaderStyle`, `RowStyle` and the Styler route apply theirs through it; a design note approved by the owner comes first
- [ ] `Selection.set` as the one public way to set cell properties (owner, 2026-12-18: one general method, not a keyword per need); styles only collect settings. Design note section 7 has a first sketch.
- [ ] Route the Styler styles through `Selection.set` (was an idea).
- [ ] Covers the idea "a public way to hide header or label texts".

#### Sizes in points at draw
done when: row heights and column widths are kept in points or em and laid out at each draw; a pixel test after a resize and after an axes height change passes
- [ ] Row heights in points, laid out at draw; today they are axes fractions from `_approx_text_height` at build, so a later axes height change squashes the rows (point 14).
- [ ] A row with multi-line label or cell texts grows; the wrapper scales such rows by 1 + 0.75 * (lines - 1) (point 9).
- [ ] Data columns share the axes width, with the label columns on top; today each drawn column gets 1/n, label columns counted in (point 1).
- [ ] The label-column fit also shrinks, or `label_width=` (em) fixes it; today it only grows (point 2; was an idea).
- [ ] Column widths in em or points that stay fixed on resize (was an idea).

#### Header style options
done when: header row height, vertical alignment, edge width and the lines left of labels are set through `Selection.set`, with a gallery example
- [ ] Header row height and vertical alignment; the wrapper scales header cells by 1.4 and sets `va="bottom"` (point 3).
- [ ] With `span="blank"`, one vertical line left of each label and none left of a blank repeat; `vertical_lines="groups"`/`"all"` draw elsewhere, and double with `span="spancell"` (point 4).
- [ ] An edge width for the cell edges; `rule_width` covers only the rules (point 5).

#### Title row options
done when: title row height, title alignment and padding are set with `Selection.set` on the title rows (or a `RowStyle` setting that calls it); the `mode` docstring says when "titles" differs from "indent"
- [ ] Title row height and text padding (point 6); title alignment, e.g. flush left and top; today the text is centred with a fixed 2 pt offset and the wrapper moves each text with gid `mtl-title-text` (point 11).
- [ ] Docstring: "titles" differs from "indent" only for a first-level label with a row of its own (`("A", None)`): it gets the title look and its children one indent step less. Indexes without such rows draw the same (checked by the coordinator, 2026-12-18).

### First release (0.1)
Goal (owner, 2026-12-18): a first release as fast as possible; minor releases may still break the API. The general-purpose table pieces live here. Decided: a table object built in steps, with `make_table` as a thin wrapper; keep the matplotlib, blume and plottable back ends; 0.1 holds all modules below. The gallery gets one section per module, each showing several configurations and use cases. Interface (owner, 2026-12-18): flat, everything public at the top level with clean names (e.g. `mtl.booktabs`, `mtl.expand_periods`), for discoverability; modules stay internal; the end goal, refactoring towards it is allowed. Design: `devdocs/design-table-object.md` (approved 2026-12-18); layers: `devdocs/brainstorm-layers.md` (accepted 2026-12-18). Name kept: mpltablelayers, tagline "Tables for matplotlib, built from layers".

### Release
