# Roadmap
Styled overlay layers (span cells, shading, multi-level headers) for matplotlib, blume and plottable tables.

## In progress
## Todo
- [ ] [Placement module](#placement-module)
- [ ] [Header module](#header-module)
- [ ] [Row label module](#row-label-module)
- [ ] [Styler module](#styler-module)
- [ ] [Layout core](#layout-core)
## Review
- [ ] [Failing ellipse anchor test](#failing-ellipse-anchor-test)
- [ ] [Strict docs build](#strict-docs-build)
## Ideas
- First PyPI release and a deployed docs site: the README says `pip install mpltablelayers` and links saemeon.github.io/mpltablelayers, but the package is not on PyPI and the docs URL returns 404.

## Topics

### First release (0.1)
Goal (owner, 2026-12-18): a first release as fast as possible, then snbplt runs on it and its table code shrinks; minor releases may still break the API until snbplt's next release. The general-purpose table pieces live here, and snbplt becomes one configuration of them. Decided: a table object built in steps, with `make_table` as a thin wrapper; design for snbplt now; keep the matplotlib, blume and plottable back ends; 0.1 holds all modules below. The gallery gets one section per module, each showing several configurations and use cases. Interface (owner, 2026-12-18): flat, everything public at the top level with clean names (e.g. `mtl.booktabs`, `mtl.expand_periods`), for discoverability; modules stay internal; the end goal, refactoring towards it is allowed. Design: `devdocs/design-table-object.md` (approved 2026-12-18); layers: `devdocs/brainstorm-layers.md` (accepted 2026-12-18). Name kept: mpltablelayers, tagline "Tables for matplotlib, built from layers". Sources: snbplt `src/snbplt/table.py`, `tablestyle.py` (HEAD bfd9313); the snbplt session's answer of 2026-12-18 is summarised in `devdocs/log.md`.

#### Placement module
done when: `grid` maps pandas keys (labels, tuples, slices, masks) and drawn ints to cells, with inserted rows and columns, tested against hand-built tables; gallery section "Placement"
- [x] Pure part (no matplotlib): `_spec.py` (`TableSpec`, `Region`, `Track`), `grid.py` (`Selection`, `.loc`/`.iloc`/`.cells`/`header`/`labels`), 42 tests (checked by the coordinator 2026-12-18); branch `claude/placement-spec-*`, take only `_spec.py`, `grid.py`, `tests/layouts.py`, `tests/test_spec.py`, `tests/test_grid.py`. Exports wanted: `grid`, `Region`, `TableSpec`, `Track`, `Selection`. At merge: add to `devdocs/memory.md` that in pandas 3 `pd.Index(multiindex)` gives an Index of tuples. Not yet in the spec: texts and styles (back-end phase). `Selection` keeps drawn positions as `positions` (`.cells` is the selector). `one()` says "give the cell by its position (.iloc or .cells)".
- [ ] Drawing part and gallery section, after the matplotlib back end
- Source: snbplt `_int_or_indexpos`, `cell_of`, original/drawn mappings (`table.py:152`, `:1220`, `:1552`)

#### Header module
done when: a column MultiIndex gives header levels, spans and breaks through a style; at least three styles (snbplt-like, booktabs, boxed) and a custom one in the gallery section "Headers"; built-in expanders for Period, datetime, interval and split-text columns, and the break rules `empty_labels` and `frequency` (note 5)
- [x] Pure part (no matplotlib): `headers.py` (`HeaderLayout.from_columns`, `.blanked()`, expanders, break rules, `HeaderStyle` and presets), `periods.py` (`parse`), 45 tests (checked by the coordinator 2026-12-18); take only these two files and `tests/test_headers.py`. Empty labels are `""`; the back end must draw them.
- [ ] Drawing part and gallery section, after the matplotlib back end
- Source: snbplt `_build_header_rows`, `header_breaks`, `_period_levels`; mpltablelayers `resolve_header_spans`, `add_hierarchical_header`

#### Row label module
done when: a row MultiIndex gives indent, parent rows, title rows and empty rows through a style, tested; gallery section "Row labels" with several styles
- [x] Pure part (no matplotlib): `rows.py` (`RowLayout.from_frame`, `RowStyle`, presets `indent`, `titles`, `columns`), 19 tests (checked by the coordinator 2026-12-18); branch `claude/row-layout-b1b25f`, take only `rows.py` and `tests/test_rows.py`
- [ ] Drawing part and gallery section, after the matplotlib back end
- Source: snbplt `tablestyle.row_layout`, `drop_empty_rows`

#### Layout core
done when: a `Selection` exposes `transform` (a `BboxTransformTo` on a live Bbox; (0, 0) bottom left, (1, 1) top right of the selection), `get_window_extent(renderer)` and `__call__(renderer)`, kept up to date by one layout hook per table (`Backend.on_layout`); `ax.annotate(..., xycoords=sel.transform)` and `ConnectionPatch(..., coordsA=sel.transform)` point at cells, tested before and after a figure resize; the matplotlib back end draws the cell fills itself as a back layer, so layers can sit between fill and text
- Principle (owner, 2026-12-18): a generic layout core keeps where each selection sits and exposes it as a transform; every element is a plain matplotlib artist that rides on it, so elements stay simple and users can add their own (design note section 0).
- Replaces the six interceptors per `SpanCell` and `CellEllipse`, and the dependency on interceptor-registry (owner, 2026-12-18): tables we build use a `Table` subclass that overrides `_update_positions`; tables we only wrap get one instance hook from a private `_hooks.py` (about 30 lines); plottable tables need none. Done when also: `interceptor-registry` is gone from `pyproject.toml` and `uv.lock`.
- `Selection.values`: the DataFrame values behind a selection, for value layers.

#### Layers module
done when: on top of the layout core, five base layers (`PatchLayer`, `PathLayer`, `TextLayer`, `AxesLayer`, `LinkLayer`) and a per-cell `map`; in 0.1 these configurations: shade, span, ellipse, circle, box and rounded box via `Selection.add_patch(...)`, rules, heat colouring, a note below the table; `Selection.annotate(text, ...)` as matplotlib's `annotate`; all on matplotlib and blume, shapes also on wrapped plottable tables; gallery section "Layers" shows each method and the same result built from a base layer
- Owner decisions 2026-12-18: brainstorm plan accepted (`devdocs/brainstorm-layers.md` sections 2, 3, 5); cell fills drawn by the back end (z-order option B).
- Later (Backlog after 0.1): data bars, icon sets and delta arrows, row lines and column bars with `x="centers"`, footnote marks with a note list, brackets and braces, swatches and connectors to a chart, badges.
- Source: mpltablelayers `SpanCell`, `annotations.py`, `plottable_compat.py`

#### Charts in cells
done when: an axes can cover a cell or a span of cells (an `AxesLayer` on the layout core) selected by key, by content or by drawn position, and follows layout changes; gallery section "Charts in cells" (sparkline, bar, shared scale)
- Source: snbplt `add_table_cell_axes` (`table.py:358`)

#### Table aligned to an axes
done when: a table can sit below an x axis with column edges in data units (dates too), and next to a y axis with rows matching bars; both follow resizing and limit changes; gallery section "Alignment"
- Source: snbplt `_attach_below_chart` (`table.py:1611`); the y-axis case is new

#### Styler module
done when: a pandas Styler gives colours, bold, italic, text colour, alignment, formats and hidden rows/columns; unknown CSS warns; gallery section "pandas Styler"
- [x] Pure part (no matplotlib): `styler.py` (`read_styler`, `StyledTable`, `CellStyle`, helpers), 79 tests (checked by the coordinator 2026-12-18); take only `styler.py` and `tests/test_styler.py`.
- [ ] Drawing part and gallery section, after the matplotlib back end
- Source: snbplt `tablestyle.read_styler` and helpers (pandas and stdlib only); a test guards the pandas Styler internals

#### snbplt on mpltablelayers
done when: snbplt's `make_snb_table` runs on mpltablelayers and snbplt's pinned table exports (`tests/test_table_exports.py`) and examples are unchanged (owner)

### Health

#### Failing ellipse anchor test
done when: `uv run pytest -q` reports 0 failed, and the fix (code or test) is explained in `devdocs/log.md`
- Fixed on branch `claude/fix-ellipse-test-73bcb2` (55 passed, checked by the coordinator); take only `annotations.py`, `tests/test_annotations.py`, `devdocs/log.md`
- `tests/test_annotations.py::test_cell_ellipse_tracks_anchor`: centre after moving the anchor cell by 0.1 is 0.35, expected `cx_before + 0.05` = 0.05. So `cx_before` is 0 and the after-value is not half the shift. Fails on Python 3.13 and 3.14, matplotlib 3.10.8 and 3.11.2.

#### Strict docs build
done when: `uv run mkdocs build --strict` exits 0
- Passes on branch `claude/strict-docs-build-*` (checked by the coordinator 2026-12-18: no WARNING or ERROR). Take only `mkdocs.yml`, `docs/hooks/ast_compat.py`, `docs/index.md`, `examples/README.md` (renamed from `.rst`), `pyproject.toml` (doc group: blume, plottable), `uv.lock`. At merge: reword CLAUDE.md's line on blume and plottable; add to `devdocs/architecture.md` that each gallery section folder needs a `README.md`. The `ast_compat` hook is needed only on Python 3.14; remove it when mkdocs-gallery drops `ast.Str`.
- mkdocs-gallery aborts: `examples/` needs a `README.md` or `README.txt`; the repo has `README.rst`.
- Further errors may appear after this one is fixed.

#### Clean lint
done when: `uv run prek run --all-files` passes with no changes
- ruff: 4 check errors (E731 in `examples/plot_hierarchical_header_with_logo.py`, E501 in `examples/run_all.py`, I001 in `annotations.py` and `table.py`); 5 files to reformat. Pre-commit pins ruff v0.9.0; the lock has 0.15.6.

### Library standards

#### Library packaging basics
done when: `src/mpltablelayers/py.typed` ships in the wheel, `CHANGELOG.md` exists in keep-a-changelog format, and a smoke test imports every name in `__all__`
- [ ] `py.typed`
- [ ] `CHANGELOG.md`
- [ ] smoke test over `__all__`
