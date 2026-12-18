# Roadmap
Styled overlay layers (span cells, shading, multi-level headers) for matplotlib, blume and plottable tables.

## In progress
- [ ] [Layers module](#layers-module)
## Todo
- [ ] [Gallery polish](#gallery-polish)
## Review
- [ ] [Styler module](#styler-module)
- [ ] [Placement module](#placement-module)
- [ ] [Header module](#header-module)
- [ ] [Row label module](#row-label-module)
## Ideas
- Layers: `map_cells` skips cells without a value, so a missing value in a selection stays unshaded; a keyword such as `skip_missing=False` would draw on them too. Public API, so not built. From the layers worker.
- Core: a `Table.artists` list (or a dict per style) for the artists that styles and layers add, so users can restyle or remove them; today the header/row styles tag them with gids. From the header/row worker.
- Core: `table(..., fontsize=)` should turn matplotlib's auto font size off, as `ax.table` users expect; today auto size shrinks every cell to fit the longest label of a narrow label column. From the header/row worker.
- Rows: `RowLayout.from_frame` does not take `pd.NA` as a filler, so an `Int64` frame with an empty row `("_", None)` raises instead of drawing an empty row. From the placement worker.
- Layers: `sel.transform` is the union box, so one patch on a selection that skips title or empty rows also covers them; a per-cell form (`map_cells`) is the answer, and the gallery should show it. From the placement worker.
- Core: `_styled.apply` sets Styler styles on matplotlib cells directly; once `Selection.set` exists (design note section 7), route it through `.set`, so Styler styles and user `.set` calls work together and are recorded. From the Styler worker.
- Core: column widths in em or points that stay fixed when the figure is resized (today widths are axes fractions, so a row-label column set in em is converted once at build). From the header/row worker.
- First PyPI release and a deployed docs site: the README says `pip install mpltablelayers` and links saemeon.github.io/mpltablelayers, but the package is not on PyPI and the docs URL returns 404.

## Topics

### First release (0.1)
Goal (owner, 2026-12-18): a first release as fast as possible, then the house package runs on it and its table code shrinks; minor releases may still break the API until the house package's next release. The general-purpose table pieces live here, and the house package becomes one configuration of them. Decided: a table object built in steps, with `make_table` as a thin wrapper; design for the house package now; keep the matplotlib, blume and plottable back ends; 0.1 holds all modules below. The gallery gets one section per module, each showing several configurations and use cases. Interface (owner, 2026-12-18): flat, everything public at the top level with clean names (e.g. `mtl.booktabs`, `mtl.expand_periods`), for discoverability; modules stay internal; the end goal, refactoring towards it is allowed. Design: `devdocs/design-table-object.md` (approved 2026-12-18); layers: `devdocs/brainstorm-layers.md` (accepted 2026-12-18). Name kept: mpltablelayers, tagline "Tables for matplotlib, built from layers". Sources: the house package's `table.py`, `tablestyle.py` (HEAD bfd9313); the house package session's answer of 2026-12-18 is summarised in `devdocs/log.md`.

#### Placement module
done when: `grid` maps pandas keys (labels, tuples, slices, masks) and drawn ints to cells, with inserted rows and columns, tested against hand-built tables; gallery section "Placement"
- [x] Pure part (no matplotlib): `_spec.py` (`TableSpec`, `Region`, `Track`), `grid.py` (`Selection`, `.loc`/`.iloc`/`.cells`/`header`/`labels`), 42 tests (checked by the coordinator 2026-12-18); branch `claude/placement-spec-*`, take only `_spec.py`, `grid.py`, `tests/layouts.py`, `tests/test_spec.py`, `tests/test_grid.py`. Exports wanted: `grid`, `Region`, `TableSpec`, `Track`, `Selection`. At merge: add to `devdocs/memory.md` that in pandas 3 `pd.Index(multiindex)` gives an Index of tuples. Not yet in the spec: texts and styles (back-end phase). `Selection` keeps drawn positions as `positions` (`.cells` is the selector). `one()` says "give the cell by its position (.iloc or .cells)".
- [x] Drawing part and gallery section: `.loc`/`.iloc`/`.cells` on drawn tables with inserted rows and columns, `table(..., empty_cols=)`, 44 tests by drawn bounds, `examples/placement/`; checked by the coordinator 2026-12-18
- Source: The house package `_int_or_indexpos`, `cell_of`, original/drawn mappings (`table.py:152`, `:1220`, `:1552`)

#### Header module
done when: a column MultiIndex gives header levels, spans and breaks through a style; at least three styles (house-style, booktabs, boxed) and a custom one in the gallery section "Headers"; built-in expanders for Period, datetime, interval and split-text columns, and the break rules `empty_labels` and `frequency` (note 5)
- [x] Pure part (no matplotlib): `headers.py` (`HeaderLayout.from_columns`, `.blanked()`, expanders, break rules, `HeaderStyle` and presets), `periods.py` (`parse`), 45 tests (checked by the coordinator 2026-12-18); take only these two files and `tests/test_headers.py`. Empty labels are `""`; the back end must draw them.
- [x] Drawing part and gallery section: `table(..., header=, header_layout=, rows=)`, private `_styles.py`, presets drawn as artists on `Selection.transform`, gallery sections `examples/header_styles/` and `examples/row_styles/`; checked by the coordinator 2026-12-18
- Source: The house package `_build_header_rows`, `header_breaks`, `_period_levels`; mpltablelayers `resolve_header_spans`, `add_hierarchical_header`

#### Row label module
done when: a row MultiIndex gives indent, parent rows, title rows and empty rows through a style, tested; gallery section "Row labels" with several styles
- [x] Pure part (no matplotlib): `rows.py` (`RowLayout.from_frame`, `RowStyle`, presets `indent`, `titles`, `columns`), 19 tests (checked by the coordinator 2026-12-18); branch `claude/row-layout-b1b25f`, take only `rows.py` and `tests/test_rows.py`
- [x] Drawing part and gallery section: `table(..., header=, header_layout=, rows=)`, private `_styles.py`, presets drawn as artists on `Selection.transform`, gallery sections `examples/header_styles/` and `examples/row_styles/`; checked by the coordinator 2026-12-18
- Source: The house package `tablestyle.row_layout`, `drop_empty_rows`

#### Layers module
done when: on top of the layout core, five base layers (`PatchLayer`, `PathLayer`, `TextLayer`, `AxesLayer`, `LinkLayer`) and a per-cell `map`; in 0.1 these configurations: shade, span, ellipse, circle, box and rounded box via `Selection.add_patch(...)`, rules, heat colouring, a note below the table; `Selection.annotate(text, ...)` as matplotlib's `annotate`; all on matplotlib and blume, shapes also on wrapped plottable tables; gallery section "Layers" shows each method and the same result built from a base layer
- [x] On matplotlib tables from `mtl.table`: `layers.py` with the five base layers, `LayerGroup`, `map_cells` (named so, not `map`), the 0.1 configurations, `Selection` delegates and `Table.add_note`; gallery section `examples/layers_core/`; 412 tests and strict Sphinx build checked by the coordinator 2026-12-18
- [ ] On blume tables, and shapes on wrapped plottable tables (not checked yet)
- [ ] One gallery section: today "Layers" (old `examples/layers/`) and "Layers on a table" (`examples/layers_core/`) sit side by side
- Owner decisions 2026-12-18: brainstorm plan accepted (`devdocs/brainstorm-layers.md` sections 2, 3, 5); cell fills drawn by the back end (z-order option B).
- Later (Backlog after 0.1): data bars, icon sets and delta arrows, row lines and column bars with `x="centers"`, footnote marks with a note list, brackets and braces, swatches and connectors to a chart, badges.
- Source: mpltablelayers `SpanCell`, `annotations.py`, `plottable_compat.py`

#### Charts in cells
done when: an axes can cover a cell or a span of cells (an `AxesLayer` on the layout core) selected by key, by content or by drawn position, and follows layout changes; gallery section "Charts in cells" (sparkline, bar, shared scale)
- Source: The house package `add_table_cell_axes` (`table.py:358`)

#### Table aligned to an axes
done when: a table can sit below an x axis with column edges in data units (dates too), and next to a y axis with rows matching bars; both follow resizing and limit changes; gallery section "Alignment"
- Source: The house package `_attach_below_chart` (`table.py:1611`); the y-axis case is new

#### Styler module
done when: a pandas Styler gives colours, bold, italic, text colour, alignment, formats and hidden rows/columns; unknown CSS warns; gallery section "pandas Styler"
- [x] Pure part (no matplotlib): `styler.py` (`read_styler`, `StyledTable`, `CellStyle`, helpers), 79 tests (checked by the coordinator 2026-12-18); take only `styler.py` and `tests/test_styler.py`.
- [x] Drawing part and gallery section: `table()` accepts a Styler; private `_styled.py` applies fills, font weight and style, text colour, alignment, display text and hidden rows/columns; example `examples/styler/plot_2_draw_styler.py`; 293 tests and strict Sphinx build checked by the coordinator 2026-12-18
- Source: The house package `tablestyle.read_styler` and helpers (pandas and stdlib only); a test guards the pandas Styler internals

#### Gallery polish
done when: every gallery example follows the "Data and look" rules in `devdocs/architecture.md` (neutral made-up data, thumbnail figure between 4:3 and 3:2 with a small table, finished look), checked by viewing each page and its card; the scraper crops empty space (e.g. `matplotlib_scraper` with `bbox_inches="tight"`) if that helps; the owner has looked at the gallery (owner)
- Owner, 2026-12-18: some examples do not look good; wide tables give poor square thumbnails.
- Run after the four drawing workers are merged, since they add examples.

#### The house package on mpltablelayers
done when: The house package's the house table function runs on mpltablelayers and the house package's pinned table exports (`tests/test_table_exports.py`) and examples are unchanged (owner)
- Owner, 2026-12-18: the part of the interface the house package uses is a stable surface: small and simple (`mtl.table(...)`, header and row styles, the period expander and break rules, the selectors), guarded by contract tests, changed only with a deprecation; the rest may still break before its next release. List the surface in `devdocs/` when the port starts.

### Health

#### Clean lint
done when: `uv run prek run --all-files` passes with no changes
- ruff: 4 check errors (E731 in `examples/plot_hierarchical_header_with_logo.py`, E501 in `examples/run_all.py`, I001 in `annotations.py` and `table.py`); 5 files to reformat. Pre-commit pins ruff v0.9.0; the lock has 0.15.6.

### Library standards

#### Library packaging basics
done when: `src/mpltablelayers/py.typed` ships in the wheel, `CHANGELOG.md` exists in keep-a-changelog format, and a smoke test imports every name in `__all__`
- [ ] `py.typed`
- [ ] `CHANGELOG.md`
- [ ] smoke test over `__all__`
