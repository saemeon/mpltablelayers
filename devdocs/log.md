# Log

Append-only. Format: `## [YYYY-MM-DD] decision|done|finding|revisit | title`.

## [2026-12-18] decision | Migrate to the owner's repo conventions
Labels: `hub: toolkit`, `kind: library`, `stage: alpha`, `naming reference: matplotlib` (owner, via the matplotlib coordinator session). Alpha because the README and the publish workflow plan a PyPI release, but nothing is released yet.
- CLAUDE.md rewritten from 113 to 20 lines. Gallery rules moved to `devdocs/architecture.md`; API gotchas moved to `devdocs/memory.md`. Text copied from busdayaxis (`bushours`, `weekmask`, `holidays`, `set_xscale` "Core code" rule) dropped as stale: it does not apply to this package.
- Added ROADMAP.md, `devdocs/`, `.claude/settings.json` (auto memory off), `MANIFEST.in` (keeps CLAUDE.md, ROADMAP.md, `devdocs/` and `.claude/` out of the sdist).
- No file deleted. No auto memory existed.

## [2026-12-18] decision | Python 3.10 floor and dependency groups
`interceptor-registry` 0.0.2 needs Python 3.10 or later, so uv could not resolve `requires-python >=3.9`, and `uv.lock` had no entry for it. CI ran `uv sync --group test` and `--group dev`, but only optional extras existed. Changed: `requires-python >=3.10`, ruff target `py310`, CI matrix without 3.9, extras `test`/`doc`/`dev` moved to `[dependency-groups]` in the pytemplate shape (`dev` includes `test` and `doc`, so `uv run` gets pytest by default), relocked. CONTRIBUTING.md updated to `uv sync`.

## [2026-12-18] finding | Baseline checks at migration
- `uv run pytest -q`: 53 passed, 1 failed (`test_cell_ellipse_tracks_anchor`). Same result on Python 3.14.7 / matplotlib 3.10.8 / pandas 3.0.1 (locked) and on Python 3.13.15 / matplotlib 3.11.2 / pandas 3.1.2 (ad hoc), so the failure does not depend on these versions.
- `mkdocs build --strict` aborts: mkdocs-gallery wants `examples/README.md` or `.txt`; the repo has `README.rst`. The docs URL returns 404.
- ruff: 4 check errors and 5 files to reformat, the same before and after the migration (ruff 0.9.0 and 0.15.6).

## [2026-12-18] decision | Scope of the first release
Owner, in the matplotlib coordinator session. mpltablelayers holds the general-purpose table pieces, and snbplt becomes one configuration of them. API: a table object built in steps, with `make_table` as a thin wrapper (option not taken: one `make_table` with many parameters). snbplt: design for it now (options not taken: switch only after 0.1; never). Back ends: keep matplotlib, blume and plottable (option not taken: matplotlib only). 0.1 holds placement, headers, row labels, layers, charts in cells, alignment with an axes and the Styler reader. The gallery gets one section per module with several configurations.

## [2026-12-18] finding | State of the table code in snbplt and the reference repos
`make_table` here is an older copy of snbplt's `make_snb_table` (same parameters and key mapping). snbplt has since added: the Styler reader (`tablestyle.py`, pandas and stdlib only), the row MultiIndex layout (`row_layout`), span breaks by rule (`header_breaks`), `cell_of`, charts in cells (`add_table_cell_axes`) and a table below an axes (`_attach_below_chart`). This repo has real spanning header cells (`resolve_header_spans`, `add_hierarchical_header`) and annotations, which snbplt lacks. The snbplt session (2026-12-18) proposes to keep in snbplt: house style, Period semantics (`column_period`, `_period_levels`, the frequency break), `TableRecord`, the export; snbplt needs hooks for a record in original positions, a callback after properties are applied, a public `cell_of`, and the `_update_positions` interceptor. snbplt is stable: `make_snb_table` must keep working, checked by its pinned exports. blume and mpl_table have no spans, MultiIndex, charts in cells or alignment; blume keeps headers outside the data indices (row -1).

## [2026-12-18] finding | Design note for the table object, and interceptor-registry on PyPI
Draft in `devdocs/design-table-object.md`: a pure `TableSpec` from the DataFrame or Styler, back ends (matplotlib and blume share one; plottable wrapped), and a `Table` object with `.loc`/`.iloc`/`.cells` selections; header and row styles as presets; the snbplt mapping of `make_snb_table` parameters. Four open questions in ROADMAP.md. Finding: PyPI has interceptor-registry only up to 0.0.2 (`uv` refuses `>=0.2`), although its repo's CLAUDE.md says v0.2.0 shipped; its git tags end at v0.0.2.

## [2026-12-18] decision | Design direction and fast first release
Owner: the direction of `devdocs/design-table-object.md` is approved. Priority: a first release as fast as possible, then snbplt runs on it and its table code shrinks; minor releases may break the API until snbplt's next release. Placement by named regions and three selectors `.loc` (data labels), `.iloc` (data positions), `.cells` (drawn positions) (options not taken: matplotlib's shifted ints; blume's row -1). plottable: wrap only in 0.1 (option not taken: build plottable tables from our model). interceptor-registry: release v0.2.0 first and depend on it (option not taken: stay on 0.0.2). Period and datetime header expanders move here as generic helpers, not snbplt hooks. Row indent: open (em proposed).

## [2026-12-18] decision | Row indent in em
Owner: the indent per row level is a multiple of the font size (em), as LaTeX tables (`\hspace{1em}`) and CSS do (options not taken: points; leading spaces). The snbplt preset keeps its 4 spaces, so its pinned exports do not change.

## [2026-12-18] done | Design note for the table object
`devdocs/design-table-object.md` approved by the owner, with five decisions (placement by regions and `.loc`/`.iloc`/`.cells`, plottable wrap only in 0.1, interceptor-registry v0.2.0 first, generic Period/datetime/interval header expanders, indent in em). The module items of "First release (0.1)" follow it.

## [2026-12-18] decision | Flat public interface
Owner: everything public is reachable from the top level with clean names (e.g. `mtl.booktabs`, `mtl.expand_periods`), not through module paths, for discoverability. It is the end goal; refactoring towards it later is allowed. Workers' requests for module exports (`from . import grid`) are mapped to flat names at merge.


## [2026-12-18] done | Failing ellipse anchor test
Cause: `CellEllipse.__init__` did not call `update_bounds`. The ellipse kept its placeholder bounds (centre (0, 0), 1 x 1) until a cell interceptor fired. A table moves its cells only at draw time, so an ellipse added to an already drawn table had wrong bounds until the next draw or a manual cell move. The drawn output was correct, because the table repositions its cells before the figure draws the ellipse; `get_center()` and `xycoords=ellipse` before a draw were wrong.
- Code fix: `__init__` now calls `update_bounds()` after it registers the interceptors.
- The test was also wrong: it expected the centre to move by half the shift (+0.05). The region is one cell, so `set_x` moves both edges by 0.1 and the centre by 0.1. Hand calculation: cell (1, 0) spans x in [0, 0.5], centre 0.25 before, 0.35 after. The test now asserts 0.35.
- Regression test `test_cell_ellipse_bounds_set_on_construction` (centre x 0.25, width 0.5 + 2 * 0.1 = 0.7): fails on the old code (`0 == 0.25`), passes on the new code. `uv run pytest -q`: 55 passed, 0 failed.

## [2026-12-18] decision | Layout core with elements that ride on it
Owner: the core keeps where each selection sits, live through one layout hook per table, and exposes it as a transform (`Selection.transform`); every element is a plain matplotlib artist in that transform, so elements stay small and users add their own with matplotlib alone. Written as section 0 of `devdocs/design-table-object.md`; new ROADMAP item "Layout core".

## [2026-12-18] decision | Layers for 0.1, z-order, name
Owner, on `devdocs/brainstorm-layers.md`: the plan is accepted: five base layers (`PatchLayer`, `PathLayer`, `TextLayer`, `AxesLayer`, `LinkLayer`) plus a per-cell `map`; in 0.1 shade, span, shapes via `add_patch`, rules, axes over a span of cells, per-cell plots, heat colouring and a note below the table; data bars, icon sets, brackets, connectors to a chart and badges later. The matplotlib back end draws the cell fills itself as a back layer, so layers can sit between fill and text (option not taken: require transparent cells). `Selection.annotate(text, ...)` follows matplotlib; shapes go through `add_patch`. Name kept: mpltablelayers, tagline "Tables for matplotlib, built from layers" (options not taken: mpltables, tablelayers; all free on PyPI, 2026-12-18).

## [2026-12-18] done | Pure parts of placement, headers, row labels and Styler merged
In-scope files of six worker branches copied into main (uncommitted): `_spec.py`, `grid.py`, `headers.py`, `periods.py`, `rows.py`, `styler.py` with their tests; the ellipse fix; the strict docs build (blume and plottable in the `doc` group, `docs/hooks/ast_compat.py`, `examples/README.md`). Flat exports added to `__init__.py` with provisional names (`expand_periods`, `breaks_frequency`, `plain_header`, `indented_rows`, `title_rows`, `label_columns`, `parse_period`, ...). Checks: `uv run pytest -q` 240 passed; `uv run prek run --files` on the merged files passes; `uv run mkdocs build --strict` builds with no WARNING or ERROR. `table.py` got a format-only change from a lint run (import order, line breaks); it stays until "Clean lint".

## [2026-12-18] decision | No dependency on interceptor-registry
Owner: replace interceptor-registry with a small private hook (option not taken: keep the package; reverses the earlier decision to release its v0.2.0 first). Reason: with the layout core, the table needs one hook after its cells are placed, not interceptors per cell; the package is about 1040 lines, mostly async, generator and context-manager support we do not use. Built tables override `_update_positions` in a `Table` subclass; wrapped tables get one instance hook from `_hooks.py`. Part of the ROADMAP item "Layout core".

## [2026-12-18] done | Strict docs build
`uv run mkdocs build --strict` builds with no WARNING or ERROR (Python 3.14.7, mkdocs 1.6.1, mkdocs-gallery 0.10.4), checked by the coordinator in the worker's worktree and again after the merge (commit 073a77b). Changes: `examples/README.rst` renamed to `.md` (mkdocs-gallery needs `.md` or `.txt`); blume and plottable in the `doc` group, so their examples build; `docs/hooks/ast_compat.py` restores `ast.Str` on Python 3.14 for mkdocs-gallery.

## [2026-12-18] decision | MIT licence
Owner: mpltablelayers is MIT-licensed (was BSD-3-Clause), as interceptor-registry is. Changed: `LICENSE`, `license = "MIT"` in `pyproject.toml`, the header of `__init__.py`. Nothing was released under the old licence.
