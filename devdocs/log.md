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
Owner, in the matplotlib coordinator session. mpltablelayers holds the general-purpose table pieces. API: a table object built in steps, with `make_table` as a thin wrapper (option not taken: one `make_table` with many parameters). Back ends: keep matplotlib, blume and plottable (option not taken: matplotlib only). 0.1 holds placement, headers, row labels, layers, charts in cells, alignment with an axes and the Styler reader. The gallery gets one section per module with several configurations.

## [2026-12-18] finding | State of the reference repos
This repo has real spanning header cells (`resolve_header_spans`, `add_hierarchical_header`) and annotations. blume and mpl_table have no spans, MultiIndex, charts in cells or alignment; blume keeps headers outside the data indices (row -1).

## [2026-12-18] finding | Design note for the table object, and interceptor-registry on PyPI
Draft in `devdocs/design-table-object.md`: a pure `TableSpec` from the DataFrame or Styler, back ends (matplotlib and blume share one; plottable wrapped), and a `Table` object with `.loc`/`.iloc`/`.cells` selections; header and row styles as presets. Four open questions in ROADMAP.md. Finding: PyPI has interceptor-registry only up to 0.0.2 (`uv` refuses `>=0.2`), although its repo's CLAUDE.md says v0.2.0 shipped; its git tags end at v0.0.2.

## [2026-12-18] decision | Design direction and fast first release
Owner: the direction of `devdocs/design-table-object.md` is approved. Priority: a first release as fast as possible; minor releases may break the API. Placement by named regions and three selectors `.loc` (data labels), `.iloc` (data positions), `.cells` (drawn positions) (options not taken: matplotlib's shifted ints; blume's row -1). plottable: wrap only in 0.1 (option not taken: build plottable tables from our model). interceptor-registry: release v0.2.0 first and depend on it (option not taken: stay on 0.0.2). Period and datetime header expanders move here as generic helpers. Row indent: open (em proposed).

## [2026-12-18] decision | Row indent in em
Owner: the indent per row level is a multiple of the font size (em), as LaTeX tables (`\hspace{1em}`) and CSS do (options not taken: points; leading spaces).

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

## [2026-12-18] decision | Sphinx instead of mkdocs
Owner: the docs move from mkdocs with mkdocs-gallery to Sphinx with sphinx-gallery (option not taken: keep mkdocs for the first release). Reason: mkdocs-gallery's last release is 0.10.4 (2024-09-30; no push to its repo since; it breaks on Python 3.14 without our `ast_compat` hook), mkdocs' last is 1.6.1 (2024-08-30); sphinx-gallery 0.22.1 is from 2026-09-18 (PyPI, checked 2026-12-18). The docs worker does the switch together with the first gallery.


## [2026-12-18] done | Layout core (first slice)
`table(data, ax=None, **kwargs)` draws a DataFrame (header from the columns, one label column from the index, plain text) with the matplotlib back end and returns a `Table` (`.loc`, `.iloc`, `.cells`, `.header`, `.labels`). A bound `Selection` has `transform` (`BboxTransformTo` on a `TransformedBbox` of a live Bbox in the table's axes coordinates), `get_window_extent(renderer)`, `__call__(renderer)` and `values`. One hook per table updates every live Bbox after `_update_positions`; equal selections share one Bbox, held weakly. Cell fills are drawn by a back-end artist at zorder 0.5, edges and texts by the table at 2.5, so a patch (1) or line (2) without a zorder sits between them. `SpanCell` and `CellEllipse` use the same hook (`_hooks.py`); interceptor-registry is gone from `pyproject.toml` and `uv.lock`.
- Confirmed by the coordinator (2026-12-18): `Selection.values` is a list aligned with `positions`, None outside the body; `Backend` and `MatplotlibBackend` stay private (`_backend.py`); the z-order bands and the layout-trigger artist.
- Not yet reviewed: the live Bbox is in the artist's coordinates, so the transform follows a figure resize without a new layout, and the protocol has `bounds` in those coordinates plus `get_transform` and `layout` (the design note's `bounds(..., renderer)` gave display coordinates).
- Three old tests moved a cell with `set_x` and read the span without a draw; that only worked with per-cell interceptors, and `_update_positions` resets a manual `set_x`. They now change column widths, draw, and check the span.
- Checks: `uv run pytest -q` 258 passed; every new test seen failing once on broken input (hook off, frozen transform, fills off, fill zorder above patches, texts empty, wrong union, no layout in `get_window_extent`, values None); the 13 old gallery PNGs are pixel-identical to 073a77b; `uv run mkdocs build --strict` no WARNING or ERROR.
Behaviour change: a manual `cell.set_x()` without a later layout no longer moves a `SpanCell` or `CellEllipse`; they follow at the next layout (draw, `get_window_extent`, tight layout), which also resets a manual `set_x`. Checked by the coordinator after the merge: `uv run pytest -q` 258 passed; `uv run mkdocs build --strict` no WARNING or ERROR; `uv lock --check` passes; lint on the merged files passes.

## [2026-12-18] decision | Layers API names and units
Coordinator, on the layers worker's questions (owner may rename before 0.1): layer functions live in `layers.py` and take the selection first (`mtl.shade(sel, ...)`); `Selection.shade/span/add_patch/annotate/rule/heat` and `Table.add_note` are one-line delegates with a lazy import, so `grid.py` imports no matplotlib. The per-cell form is `map_cells`, not `map`, so it does not shadow the builtin. `pad` is in points for every new layer; `CellEllipse.padding` stays in table units. Every layer object has `.artists` and `.remove()`.

## [2026-12-18] done | Docs on Sphinx with a first gallery
Merged the docs worker's branch: Sphinx with sphinx-gallery, pydata-sphinx-theme, myst-parser and numpydoc; mkdocs, its config and the `ast_compat` hook removed. Gallery sections: layout core, headers, rows, Styler, layers, integrations (examples moved into section folders); a "What is supported" page; `.github/workflows/docs.yml` builds strictly and deploys to GitHub Pages on push to main (needs Pages source "GitHub Actions" in the repo settings). Old mkdocs output moved to `tmp/` (now gitignored). Checked by the coordinator on main: `uv run sphinx-build -W --keep-going -b html docs docs/_build/html` exit 0, 0 warnings, 18 of 18 examples executed; `uv run pytest -q` 258 passed; `examples/run_all.py` exit 0; lint on the changed files passes.

## [2026-12-18] decision | Header and row style API
Coordinator, on the header/row worker's questions (owner may rename before 0.1): `table(data, ax=None, *, header=None, header_layout=None, rows=None, **kwargs)`; style and layout stay two values; with a style and no layout, `HeaderLayout.from_columns(columns, expand=expand_auto)`. Glue in a private `_styles.py` (`prepare` before the back end builds, `draw` after). With a `HeaderStyle`, header cells have no cell edges (lines are style artists) and `edges` defaults to "open"; an explicit `edges=` wins. `vertical_lines="groups"`: a line left of each top-level span through all levels; `"all"`: per level, left of each span. Row modes "titles" and "columns" as in design note section 6. `label_space` in em is turned into an axes fraction once at build, so it does not stay fixed on resize.

## [2026-12-18] decision | Inserted columns on table()
Coordinator, on the placement worker's question: `table()` gets a keyword-only `empty_cols=()` forwarded to `TableSpec.from_frame`. It gets no `label_cols`: extra label columns come from the row style (`rows=RowStyle(mode="columns")`), as decided earlier; the placement tests cover them on a Table built from a hand-made spec.

## [2026-12-18] decision | Gallery data and look
Owner: gallery examples use made-up, neutral, varied data; wide tables make poor thumbnails on the 400 x 280 px cards. Rules added to `devdocs/architecture.md` ("Data and look"); all four running workers told; existing examples go to the new item "Gallery polish", after the drawing workers are merged.

## [2026-12-18] decision | Self-contained examples
Owner: every gallery example runs when copied alone: no helper modules from `examples/`, only installed packages and top-level `mpltablelayers` names. Rule in `devdocs/architecture.md`; `tests/test_examples_self_contained.py` checks it (19 passed on main; a copy with `from mpltablelayers.grid import Selection` is caught). All current examples already follow it.

## [2026-12-18] done | Styler drawn
`mtl.table(styler)` draws what `read_styler` reads: background colours as the back end's cell fills, bold, italic, text colour, alignment, the Styler's display text, hidden rows and columns. Logic in private `_styled.py`; core change in `_table.py` only (imports, the `data` type, docstring, read before and apply after `Table(...)`). Behaviour change: `read_styler` warns once per unknown CSS property instead of one joined warning. Checked by the coordinator on main: `uv run pytest -q` 293 passed; strict Sphinx build exit 0, 0 warnings; lint passes on the changed files; the example's figures viewed in the built gallery.

## [2026-12-18] done | Placement on the drawn table
`.loc` (labels, tuples, slices, masks, MultiIndex keys), `.iloc` and `.cells` select the right drawn cells, also with title rows, empty rows and inserted columns (`table(..., empty_cols=)`). Clearer errors for a label slice on unsorted rows and a mask of the wrong length; pandas' `PerformanceWarning` on unsorted lookups is silenced. Merged by hand with the Styler change in `table()`. Checked by the coordinator on main: `uv run pytest -q` 339 passed; strict Sphinx build exit 0, 0 warnings; lint passes on the changed files; a Styler fill lands on the right drawn cell with an empty column inserted.

## [2026-12-18] done | Header and row styles drawn
`mtl.table(df, header=..., header_layout=..., rows=...)` draws header styles (presets plain, booktabs, boxed, grouped) and row styles (indent in em, titles, columns) as plain artists on `Selection.transform`. Merged by hand: one `table()` now takes `header`, `header_layout`, `rows`, `empty_cols` and a Styler. Change from the accepted proposal: in `label_columns` an outer label is a cell text in the first row of its run (as in pandas' sparsified index), not centred over the run. The row-labels example is now drawn with `indented_rows` instead of `make_table`. Checked by the coordinator on main: `uv run pytest -q` 372 passed; strict Sphinx build exit 0, 0 warnings; lint passes on the changed files; gallery pages viewed.

## [2026-12-18] done | Layers on matplotlib tables
`layers.py`: `PatchLayer`, `PathLayer`, `TextLayer`, `AxesLayer`, `LinkLayer`, `LayerGroup`, `map_cells`, and the configurations `shade`, `span`, `add_patch`, `rule`, `heat`, `annotate`, `add_note`, each a plain matplotlib artist on `Selection.transform`; `Selection` gets one-line delegates and `Table` gets `add_note`. `map_cells` draws one layer per drawn cell, so a selection that skips title rows leaves them clear. Old `SpanCell`/`CellEllipse` unchanged. Not yet checked on blume or wrapped plottable tables. Checked by the coordinator on main: `uv run pytest -q` 412 passed; strict Sphinx build exit 0, 0 warnings; lint passes on the changed files; two gallery pages viewed.

## [2026-12-18] decision | Notes on downstream users stay local
Owner: notes and rules about downstream packages that use mpltablelayers are not on GitHub. They live in the untracked folder `local/`. The committed hook `local-words` (`tools/check_local_words.py`) fails on any word from the untracked list `local/forbidden-words.txt`, and passes where the list is missing, as in CI. Checked: a planted word fails the check, clean files and a missing list pass, and the hook passes on all files.

## [2026-12-18] decision | Charts in cells API
Coordinator, on the charts worker's proposal (owner may rename before 0.1): flat plot functions `cell_bar`, `cell_sparkline`, `cell_dot`, `cell_range` in a new `cellaxes.py`, each turns the axis off; `mtl.add_axes(sel, pad=0, **kw)` and `Selection.add_axes(...)` return a plain axes built on `AxesLayer`; `Table.plot(col, fn, *, sharex=True, sharey=True, pad=0, keep_text=False, **kw)` gives one axes per body cell of a data column, shares the scale through matplotlib's `sharex`/`sharey`, skips missing values and blanks the covered texts unless `keep_text=True`.

## [2026-12-18] decision | Alignment API
Coordinator, on the alignment worker's proposal (owner may rename before 0.1): flat `align_below(t, ax, col_edges=None, pad=4)` and `align_beside(t, ax, row_centers=None, side="left", pad=4)`. Without edges or centres, data columns sit on 0..n-1 as `ax.bar` on categories, body rows as `ax.barh`; dates and category strings go through the axis' units at each layout. `pad` is in points from the axes edge, not from the tick labels. Row heights (and column widths beside) are fixed in inches as read at the call. Both return None; a second call on the same table replaces the first. No core change: the aligner is one more layout hook.

## [2026-12-18] done | Layers on blume and plottable, charts in cells, alignment, packaging basics
Merged four worker branches on main: `table(..., backend="blume")` and `Table.wrap` for plottable (every layer but `span`); `cellaxes.py` (`add_axes`, `plot_column`, `cell_bar`, `cell_sparkline`, `cell_dot`, `cell_range`); `align.py` (`align_below`, `align_beside`); `py.typed`, `CHANGELOG.md`, `tests/test_public_api.py`, README, `__version__`, the tagline as package description. The two layers gallery sections are one. Checks by the coordinator: `uv run pytest -q` 562 passed; strict Sphinx build exit 0, 29 of 29 examples, no warnings; prek on the changed files passes; sparklines, alignment and plottable pages viewed.

## [2026-12-18] done | Styler, placement, header and row label modules
Closed after review by the coordinator (tests and strict build at each merge, see the entries above); the owner looks at their gallery sections at the end of Gallery polish.

## [2026-12-18] decision | Scope and autonomy for 0.1
Owner: the coordinator merges and commits checked worker results without asking; it stops for undecided public API and for anything outward (push, release, PyPI). Hard cut: all old helpers go (`make_table`, `add_hierarchical_header`, `apply_table_*`, `add_table_*`, `add_plottable_*`, `SpanCell`, `CellEllipse`); no downstream user imports them. Into 0.1: the small fixes, `t.rows[key]`, `table(..., formats=)` and `t.artists` (names as proposed). Gallery polish with a free hand; the owner looks at the end. `publish.yml` moves to trusted publishing; the pre-commit ruff pin follows the lock.

## [2026-12-18] done | Hard cut of the old helpers
Removed `table.py`, `annotations.py`, `plottable_compat.py` and `utils.py` (only `table.py` used `utils.py`) with their 15 public names and seven test files. Span resolution, shading, spans, outlines and arrows have tests on the new API (`test_headers.py`, `test_layers.py`), so no test was ported. `HeaderSpan` stays public, now the span type of `HeaderLayout` (`headers.py`); the old one had the same fields. `mtl.table` is imported directly: no module `table` shadows it any more. `_hooks.on_layout` no longer wraps a raw matplotlib table, since only the back-end tables (which call `run_hooks`) reach it; it raises `TypeError` for any other table (`tests/test_hooks.py`). Gallery "Headers": the two layout examples draw with `mtl.table(..., header_layout=)`; `plot_hierarchical_header.py` removed (the header presets example shows a MultiIndex header); the styled and logo examples merged into `plot_3_coloured_groups.py` (a span per header group, a Styler, stripes, a total rule, a circle, a note).

## [2026-12-18] decision | HeaderSpan stays public
Coordinator, on the hard-cut worker's question: `HeaderSpan` stays in `__all__`, now from `headers.py`, since it is the type of `HeaderLayout.spans`; same fields as the old export. Checks of the merged hard cut by the coordinator: `uv run pytest -q` 491 passed; strict Sphinx build exit 0, 27 of 27 examples; no removed name left in `src`, `tests`, `examples`, `docs` or README; the coloured-groups page viewed.

## [2026-12-18] decision | formats, artists and keep_text
Coordinator, on the table-additions worker's proposals: `table(..., formats=)` wins over a Styler's own formats, for the columns it names only; the formatter is not called on a missing value, which stays empty. `t.artists` is a new list on each access, sorted by zorder and stable on the order added (matplotlib's drawing order); removed artists are left out. `plot_column` keeps `keep_text=False`, so a list column under a chart shows no text without extra code.

## [2026-12-18] done | Small fixes and table additions for 0.1
Merged two worker branches. Fixes: `fontsize=` turns auto size off; `span` draws below the header-style rules; a frame of empty rows only raises a clear error (`""` stays an empty-row filler by design); `pd.NA` is a filler; `t.loc[:, col]` on a row MultiIndex (pandas 3 `InvalidIndexError`); API entries for the `Table` selectors. Additions: `t.rows[key]`, `table(..., formats=)`, `t.artists`, example `layers/plot_6_rows_formats_artists.py`. Checks by the coordinator: `uv run pytest -q` 523 passed; strict Sphinx build exit 0, 28 of 28 examples; prek on the changed files passes; the new example viewed.

## [2026-12-18] done | Clean lint and trusted publishing
`uv run prek run --all-files` passes with no changes (ruff pin v0.9.0 → v0.15.6, as in the lock; one long line in `examples/run_all.py`; CONTRIBUTING links `j178/prek`). `publish.yml` builds with `fetch-depth: 0`, `uv build` and `twine check`, then publishes by trusted publishing with no environment, as the owner's PyPI publisher has none; it passes the GitHub workflow schema (`check-jsonschema`); the first real run is the `v0.1.0` release. pytest 523 passed.

## [2026-12-18] done | Gallery polish (worker part)
Merged: 27 examples in 9 sections in tour order (a first table, selections, headers, row labels, Styler, layers, charts in cells, alignment, other back ends); `docs/_scraper.py` saves figures with `bbox_inches="tight"` for clean cards; one look (font 11, shade `#e3eef8`, accents `#4a7ab5`, `#c0504d`); section intros and `docs/status.md` links current; rules in `devdocs/architecture.md`. Checks by the coordinator: `uv run pytest -q` 522 passed; strict Sphinx build exit 0, 27 of 27 examples; `uv run prek run --all-files` passes; gallery index viewed. Open: the owner's look.

## [2026-12-18] done | Gallery polish
The owner looked at the gallery: ready for 0.1.

## [2026-12-18] done | First release 0.1.0
`main` pushed by the owner; the coordinator published the GitHub release `v0.1.0` with `gh release create` (notes from the CHANGELOG). The "Publish Package" workflow passed by trusted publishing (42 s); `uv pip install mpltablelayers` in a fresh Python 3.12 environment gives version 0.1.0 with 53 public names; saemeon.github.io/mpltablelayers answers 200. Open: the CI `typecheck` job fails (69 `ty` diagnostics, failing before 0.1 too).

## [2026-12-18] done | ty check passes
`uv run ty check` exits 0 (was 69 errors). Annotations fixed at the source (`Backend.cell -> Cell`, a typed `artist` property, read-only protocol members in `_spec.py`); private `get_axes`/`get_figure` helpers in `_backend.py` raise a clear `ValueError` when an artist has no axes or figure; six `ty: ignore` comments where matplotlib's stubs are wrong (private methods, `Literal` alignments, `get_fontsize`) and one where ty cannot narrow a tuple by `len()`. No real bug found. Checks by the coordinator: ty "All checks passed!"; pytest 522 passed; prek passes; strict Sphinx build 27 of 27. CHANGELOG now has a `0.1.0` section and a new Unreleased one.

## [2026-12-18] decision | No covered values in examples
Owner: covering cells to hide values (a black box, a span) is bad practice, since in PDF and SVG the covered text stays in the file and can be copied. The library allows it, but no example does it; the `span` docstring has a Notes section that says to leave the value out of the data (`formats=`) instead. Checked: no example hides values today.

## [2026-12-18] decision | First-look fixes: no new names
Coordinator, on the first-look worker's proposals: label columns grow to fit their texts at each layout when the font size is fixed, with no new keyword (`label_width=` stays an Idea); after empty rows are dropped, a float column whose missing values were all in empty rows and whose values are whole becomes int64, in `t.data` too; a column MultiIndex without `header=` uses `boxed` with the back end's closed edges (texts centred, no corner box); flat columns unchanged.

## [2026-12-18] done | First-look fixes for 0.1.1
Merged: label columns grow to fit with a fixed font size; whole-number columns stay int64 after empty rows are dropped (also in `t.data`); a column MultiIndex without `header=` draws `boxed` spans with closed edges. 12 regression tests in `tests/test_first_look.py`, each seen failing by the worker; existing grid tests updated to "1" instead of "1.0" and span texts. Checks by the coordinator: pytest 537 passed; ty passes; `prek run --all-files` exit 0; strict Sphinx build 27 of 27; the row-labels page shows "412" without `Int64`.

## [2026-12-18] done | Type check passes in CI
CI "Checks" passed on 91a70da. The repo has no `PYPI_API_TOKEN` secret (no Actions secrets at all), so nothing was left to delete on GitHub.

## [2026-12-18] done | Release 0.1.1
Coordinator published `v0.1.1` with `gh release create` on 9971136 (notes from the dated CHANGELOG section). The publish workflow passed; PyPI lists 0.1.0 and 0.1.1, and `uv pip install mpltablelayers==0.1.1` in a fresh environment gives version 0.1.1.

## [2026-12-18] decision | Scope of 0.2
Owner: 0.2 features come before the house-package port (another session does the port): data bars and icons, footnote marks, brackets and badges, table-to-chart links. The coordinator decides new public names, following matplotlib and pandas vocabulary, and logs each; the owner reviews them in the gallery before 0.2.

## [2026-12-18] decision | Names for data bars and icons
Coordinator, on the worker's proposal: `data_bars(sel, *, vmin, vmax, color, negative_color, height, pad, zero_line)` (Excel's term; shared scale from min(0, min) to max(0, max), NaN skipped, bars below the text); `add_icons(sel, thresholds, icons, *, colors, loc, offset)` with classes as `np.digitize`; `delta_arrows(sel, *, up, down, colors, loc)` by sign, nothing at 0 or NaN. Three functions, not one, because arrows by sign need no thresholds and no mark at 0. Each returns a `LayerGroup`; `Selection` delegates; module `cellmarks.py`.

## [2026-12-18] decision | Footnote names and note stacking
Coordinator, on the footnote worker's proposal: `add_footnote(selection, text, *, marks=None, **props)` with `marks` "numbers", "letters", "symbols" or a sequence; numbering in reading order of the first marked cell (as gt); the same text reuses its mark; the note list is one Text per table, `layer.notes`; module `footnotes.py`. Notes below a table (each `add_note(side="below")` and the footnote list) stack in the order added; before, two notes overlapped.

## [2026-12-18] decision | Names for table-to-chart links
Coordinator, on the worker's proposal: `add_row_axes(sel, pad=0, **kw)` (x = i at the centre of the i-th column, exact for unequal widths) and `add_column_axes(sel, pad=0, **kw)` (y = i the i-th row from the top); `add_color_key(sel, colors, *, kind, side, size, pad)` with colours or artists; `add_connection(sel, to, axes, xy=(1, 0.5), **kw)`, renamed from the proposed `connect`, which is too generic in a flat namespace. `Selection` delegates; module `links.py`; `cellaxes.add_axes` unchanged.

## [2026-12-18] decision | Names for brackets and badges
Coordinator, on the worker's proposal: `add_bracket(selection, side="right", text=None, *, kind="square"|"curly", outside=False, pad, depth, labelpad, textprops, **props)` returning a `LayerGroup`; `add_badge(selection, text, *, side="right", offset=2, **props)` returning a `TextLayer` (a negative offset puts it inside the cell). `side` takes left, right, above, below, as `rule` and `add_note`. `Selection` delegates; module `brackets.py`; one Line2D on a transform from `Selection.transform`, with depth in points.

## [2026-12-18] decision | Every function on a selection or table is also a method
Owner: a public function whose first parameter is a selection or a table has a method of the same name (one-line delegate). Rule in `devdocs/architecture.md`; `tests/test_public_api.py::test_function_has_a_method` checks it (failed on `align_below`, `align_beside`, `plot_column` before the fix). Added `Table.align_below`, `Table.align_beside`, `Table.plot_column`; `Table.plot` stays as the short form. Exceptions: `selection_transform`, `map_cells`.

## [2026-12-18] done | Data bars and icons
Merged `cellmarks.py` (`data_bars`, `add_icons`, `delta_arrows`, with `Selection` methods), 27 tests in `tests/test_cellmarks.py` on matplotlib and blume, example `layers/plot_5_data_bars_icons.py`; a scratch `tests/_tmp_t.py` of the worker went to `tmp/`. Checks by the coordinator: pytest 582 passed; ty passes; prek passes; strict Sphinx build 28 of 28; the example page viewed.

## [2026-12-18] done | llms.txt for agents
The docs build writes `llms.txt`, `llms-full.txt` and a Markdown copy of each page with sphinx-llm 1.2.0 (`sphinx_llm.txt`; `sphinx-llms-txt` is deprecated in its favour). llms.txt is the llmstxt.org proposal (v2.1), served from the site root by GitHub Pages. Timing pages, genindex and search are excluded; `llms_txt_details` gives the core API in a paragraph. A logging filter in `conf.py` drops only the Markdown builder's "unknown node type" warnings, so the strict build stays strict otherwise. Checks: strict build exit 0, 28 of 28 examples; llms.txt lists 42 pages; llms-full.txt 145 kB.

## [2026-12-18] done | Brackets and badges
Merged `brackets.py` (`add_bracket`, `add_badge`, with `Selection` methods), 26 tests incl. rendered pixels after a resize, example `layers/plot_brackets_badges.py`; two transform gotchas in `devdocs/memory.md`. Checks by the coordinator: pytest 613 passed; ty passes; prek passes; strict Sphinx build 29 of 29; the example page viewed.

## [2026-12-18] done | Footnote marks
Merged `footnotes.py` (`add_footnote` and `Selection.add_footnote`), 51 tests incl. rendered pixels after a resize, example `layers/plot_5_footnotes.py`; notes below a table now stack in the order added (fix in `layers.add_note`). At merge, a loop variable `layers` that shadowed the module was renamed (ruff F402). Checks by the coordinator: pytest 667 passed; ty passes; prek passes; strict Sphinx build 30 of 30; the example page viewed.

## [2026-12-18] done | Table-to-chart links
Merged `links.py` (`add_row_axes`, `add_column_axes`, `add_color_key`, `add_connection`, each with a `Selection` method), tests incl. rendered pixels after a resize and after a column width change, two examples in the new gallery section `chart_links`. The worker found and fixed the stale-transform bug of `devdocs/memory.md` in the row axes (`pass_through = True` on the scale transform). Checks by the coordinator: pytest 696 passed; ty passes; prek passes; strict Sphinx build 32 of 32; both example pages viewed. All four 0.2 features are now on main; next is the owner review of the new names in the gallery.

## [2026-12-18] decision | Name families; add_patch is outline, add_icons is icons
Owner agreed after a review of all 66 public names: names form families by their first word (`add_*` adds a separate object; a plain verb draws on the box of the cells; a plural noun draws one mark per cell by its value; `align_*`, `cell_*`, `expand_*`, `breaks_*`). Two names broke it: `add_patch` (draws a shape around the cells, unlike matplotlib's `Axes.add_patch`, which adds a given patch) is now `outline`, a hard cut (alpha); `add_icons` (new in 0.2) is now `icons`, and its parameter `icons` is now `glyphs`. Presets (`plain_header` and the row presets) are left as they are. Rule in `devdocs/architecture.md`. Checks: pytest 696 passed; ty passes; prek passes; strict Sphinx build 32 of 32.

## [2026-12-18] done | README with an example and "Under the hood"
The README now has badges, a figure at the top (two header levels, indented rows, shaded rows, data bars, an outline, a footnote, a bracket, a note), its code under "Example", "What it provides" by name family, and "Under the hood" (selection transform, plain artists). Modelled on the busdayaxis README. `tools/readme_figure.py` draws `docs/assets/showcase.png` from the README code; `tests/test_readme.py` runs every README code block (seen failing with `add_patch`). Checks: pytest 697 passed; ty passes; prek passes.

## [2026-12-18] decision | Triage of the wrapper feedback (14 points)
A house-style wrapper on 0.1.1 sent 14 friction points. Grouped into six backlog items under the new topic "Layout control" in ROADMAP.md: sizes in points at draw (points 1, 2, 9, 14), header style options (3, 4, 5), header breaks by default (7, with a Q!), title row options (6, 11), alignment below the tick labels (8), small fixes (10, 12, 13, with a Q). The ideas `label_width=` and "column widths in em" merged into "Sizes in points at draw". Checked: `RowStyle(mode="titles")` differs from "indent" only for a first-level label with its own row; noted as a docstring task.

## [2026-12-18] decision | README example: short code
Owner: the README figure must come from simple code that shows how little a rich table needs. The example is now 5 data lines, one `mtl.table` call and five one-line layers (data bars, outline, footnote, bracket, note); the row MultiIndex is `from_product`, so the title rows come from the index, and the row shading is gone. Checks: README test passes; prek passes; figure redrawn with `tools/readme_figure.py`.

## [2026-12-18] decision | Layout control: three answers; scope stays
Owner answers on the wrapper feedback: header breaks on by default when `mtl.table` expands columns, with a `breaks=` keyword; cell properties get one general `Selection.set` (styles apply theirs through it, Styler styles too) instead of a keyword per need; `add_axes` gets `frameless=True`. The owner first put "Layout control" into the 0.2 scope, then withdrew it as a mistake: it stays its own topic, in the backlog.

## [2026-12-18] decision | Cell axes frameless by default
Owner: an axes from `add_axes`, `add_row_axes` or `add_column_axes` has no frame, ticks or face by default, like the `cell_*` charts; `frameless=False` opts out for a normal axes. No custom Axes subclass (other code and styling libraries expect a plain axes). Replaces the opt-in `frameless=True` decided earlier today. A change to 0.1 behaviour, allowed in alpha.

## [2026-12-18] decision | Cell axes option: axis_off=True
Owner: the option is `axis_off=True` by default, `axis_off=False` for a normal axes. "frameless" was the wrong word: in matplotlib the frame (`frameon`) is the axes patch, while the option turns the axis off (`set_axis_off`). Considered: `axis=True` to opt in; the owner preferred `axis_off`.

## [2026-12-18] decision | Layout control is part of 0.2
Owner: steps 5 to 11 (all layout control items) belong to 0.2; the release waits for them. `Selection.set` is split out as its own item (it is the base of the header and title row options) and absorbs the idea of hiding header or label texts. Order: header breaks, small fixes, alignment and the `Selection.set` design start now; sizes in points after `Selection.set` merges (both touch the core); header style and title row options build on `Selection.set`.

## [2026-12-18] decision | Selection.set design approved
Owner approved `devdocs/design-selection-set.md` (in the worker's worktree) with all proposals: `sel.set(**props) -> Selection`, method only, matplotlib keys and aliases, each key with one fixed target (patch keys to the cell, text keys to the text; `visible=False` hides texts), a span-text registry replaces gid lookups, styles and the Styler apply through it, last call wins; flat keys; `height` as a multiple of the default row height; record only what a layout re-applies (row heights, span text position and size); warn once on `fontsize` with auto font size; vertical pad fixed at 0.25 em. On plottable, height, va, pad and visible_edges raise NotImplementedError.

## [2026-12-18] done | Header breaks by default
With a header style, `mtl.table` applies `breaks_frequency` and `breaks_empty_labels` when it expands columns, for a DataFrame and a Styler; `breaks=` changes them, `breaks=[]` turns them off. Accepted worker choices: the default applies only with a header style (a plain MultiIndex keeps its spans); `breaks` with `header_layout` raises ValueError; the default list stays private. Check by hand: Period columns 2025Q3, 2025Q4, 2025, 2026Q1, 2026Q2 give "2025" over 0-1, "2025" over 2, "2026" over 3-4.

## [2026-12-18] done | Small fixes from the wrapper feedback
Optional extra `mpltablelayers[styler]` (jinja2), named in the README, docs and the `table` docstring; no ImportError, since pandas fails at `df.style` before mpltablelayers runs. The error for an empty outer row label says to write `("Row 1", None)`. `add_axes`, `add_row_axes`, `add_column_axes` take `axis_off=True` by default; `axis_off=False` for a normal axes.

## [2026-12-18] done | Alignment below the tick labels
`align_below` and `align_beside` measure the axis' tight box (tick labels, axis label, offset text) at each draw; `pad` counts from there, or from the spine when the axis has no labels on that side. The x axis label is included, so the table sits below it. Four tests failed on the old code (table top 186.1 px against 55.0 px expected).

Checks by the coordinator after merging all three: pytest 715 passed; ty passes; prek passes; strict Sphinx build 32 of 32; the period-columns and trend-across-rows pages viewed.

## [2026-12-18] done | Selection.set
`sel.set(**props) -> Selection` as approved (`devdocs/design-selection-set.md`): `_cellprops.py` routes keys to cell or text, records row heights (`Table._row_heights`) and span texts (`Table._span_texts`, replacing gid lookups); va top/bottom in matplotlib and blume cells with a 0.25 em pad; header style, row style and the Styler apply through `set`. Example `selections/plot_3_set_properties.py`. Fixed on the way: Styler CSS on a spanning header label reaches the label. Checks by the coordinator: pytest 743 passed (27 new tests failed before, incl. rendered pixels after a resize); ty passes; prek passes; strict Sphinx build 33 of 33; all 131 existing gallery images identical before and after (pixel compare); new example viewed. Feedback taken into the roadmap: `t.titles` selector (title row options), the height base after `align_below` (sizes in points).

## [2026-12-18] done | Header style options
Header row height, vertical alignment and edge width go through `Selection.set` (`t.header[:].set(height=1.4, va="bottom")`, `t.cells[:, :].set(linewidth=...)`); no new `HeaderStyle` fields (owner: one general `set`). New value `vertical_lines="labels"` (name decided by the coordinator): one line left of each header label, none left of a blank repeat, with both span kinds. Fixed: "all" and "groups" drew two overlapping lines in one column. Example `headers/plot_4_header_options.py`.

## [2026-12-18] done | Title row options
`Table.titles` (a property; title rows have no data keys) selects the title rows with their title texts, so `t.titles.set(height=, ha=, va=, pad=)` styles them; `RowStyle.title_props` takes the same keys. The `mode` docstring says when "titles" differs from "indent". The fixed 2 pt offset was already gone with `Selection.set`. Example `rows/plot_3_title_rows.py`; `selections/plot_3_set_properties.py` uses `t.titles`.

Checks by the coordinator after merging both: pytest 766 passed; ty passes; prek passes; strict Sphinx build 35 of 35; 134 existing gallery images identical before and after (pixel compare); both new examples viewed.

## [2026-12-18] decision | Sizes in points at draw: design approved
Owner approved `devdocs/design-sizes-at-draw.md` (worker worktree): one size record per table, turned into cell sizes at each draw; em = the base font size (`fontsize=`, else 10 pt); rows 1.2 em. Choices: F1 keep both modes (with `bbox=` rows fill the box, without it rows keep points); G1 the larger of a set height and the text height wins; labels always fit their texts, also shrinking and under the auto font size (A1), plus a `label_width=` keyword in em on `mtl.table` (L2), sharing one implementation with `set(width=)`; P1 `pad` in em (hard cut); no `row_height=` keyword. Expected output changes: rows 12 to 13.2 pt with `fontsize`, label and data widths, multi-line rows, title pads.

## [2026-12-18] decision | Other table outputs: scope
Owner: after 0.2, design exports of a table to other tools (house-package exporter first; HTML, Excel and dashboard tables as candidates). An export covers structure and cell styling; layers may be rudimentary or left out, since going beyond other tools is the reason for a matplotlib base. The internal description of the table stores whatever an export can use. Backlog item "Table outputs design".

## [2026-12-18] decision | Uses of the core: four items, names
Owner: expand the gallery and build what the ideas need, during 0.2. All six ideas became items: a chart row under the table (empty last row kept), an ideas cleanup, a highlight family, more gallery examples. Names decided by the coordinator: `highlight_max`, `highlight_min`, `highlight_between`, `highlight_null` with `axis=` (pandas `Styler`); `map_cells(..., na_action=)` with `"ignore"` as default (pandas `DataFrame.map`); `cell_winloss`, `cell_bullet` (the `cell_*` family).

## [2026-12-18] done | Chart row under the table
An empty row at the end of the data (`("_", None)`, `""`, `"_chart"`) is kept and drawn below the last row, so it can hold a chart; example `chart_links/plot_2_chart_row.py` draws monthly totals as bars with `add_row_axes` in a row made 3 times taller with `set(height=3)`. Changed: a header style's bottom rule now runs below such a row (CHANGELOG says so).

## [2026-12-18] done | Ideas cleanup
`tests/test_examples_cells.py` runs each example cell by cell as sphinx-gallery does and fails when a later cell changes a saved figure or a cell saves an empty one (depends on sphinx-gallery's private `split_code_and_text_blocks`, 2 return values in 0.22; skips without sphinx-gallery). Brackets and badges tested on plottable (4 tests, no code change needed). `devdocs/design-table-object.md` marked as history where it plans the old helpers. `map_cells(..., na_action="ignore")`, `None` draws on cells without a value. `layers/plot_4_selection_gaps.py` already shows one shade per cell.

## [2026-12-18] done | Highlight family
`highlight.py`: `highlight_max`, `highlight_min`, `highlight_between`, `highlight_null` (pandas `Styler` names, `axis=` as pandas; `highlight_null` has no axis, as in pandas); one `PatchLayer` per cell; numbers only (text cells take no part); example `layers/plot_6_highlights.py`; the family is in the name families. Open: the default colour, light yellow `#fbe7a1`, for the owner.

Checks by the coordinator after merging all three: pytest 858 passed; ty passes; prek passes; strict Sphinx build 37 of 37; 141 existing gallery images identical before and after; the chart-row and highlight pages viewed.

## [2026-12-18] decision | Highlight default colour
Owner: highlights default to the light shade `#e3eef8` of the gallery look, not the yellow `#fbe7a1` the worker proposed.

## [2026-12-18] done | Sizes in points at draw, merged (one point open)
Merged from the sizes worker: `_sizes.py` lays out rows and columns in points at each draw; labels fit their texts, `label_width=`, `set(width=)` in em, `pad` in em, `Table._sizes` (font size, indent, each row and column in points, table box in figure fractions) for exports. Coordinator checks: pytest 880 passed (after giving the chart-row fixture `equal_columns`); ty and prek pass; strict build 38 of 38; 35 gallery images identical, 54 changed, mostly narrower label columns and wider data columns; chart row, first table, highlights and brackets pairs viewed. Open: label cells keep matplotlib's pad of 10 % of the width, so one-letter labels touch the edges.

## [2026-12-18] done | More gallery examples
Eight new examples: zebra stripes (rows/), correlation circles, confusion matrix, weekly timetable (layers/), schedule and rank change (chart_links/), small multiples (tables/), win/loss and bullet (charts_in_cells/); new cell charts `cell_winloss` and `cell_bullet` with 5 tests. Coordinator checks: pytest 903 passed; ty and prek pass; strict build 46 of 46, 0 warnings; 91 existing images identical; all 9 new images viewed. For the owner: spacing in the rank change, win/loss proportions, light heat colours, timetable colours.

## [2026-12-18] decision | Selections by condition: an idea for after 0.2
Owner asked about queries in selections and a Polars-like expression API. Recorded as an idea with two options (pandas mask/callable in `loc` plus `where`, or expressions); decide after 0.2.

## [2026-12-18] done | Sizes in points at draw: label margin
Label cells pad their text by `LABEL_PAD_EM = 0.5` (header corner cells too), in placement and in the fitted width; `set(pad=)` overrides it; blume keeps its own pad. Fixed: with a pad in em, `get_required_width` returned pixels where matplotlib's auto font size expects table coordinates, so auto font size fell to 1 pt (also for any `set(pad=)`). 6 new tests, 9 old expected values recomputed by hand. Coordinator checks: pytest 909 passed; ty and prek pass; strict build 46 of 46; 68 of 100 images changed, 6 pairs viewed (labels 0.5 em from the edge, layouts unchanged). This closes the item.

## [2026-12-18] decision | Selections by condition mirror pandas
Owner: support conditions in selections by mirroring pandas (masks, functions, `pd.col` expressions, `where`), not a Polars expression API; the redundancy is no worse than pandas' own. Phase 1 (loc with functions and expressions, errors instead of silent empty selections) can go into 0.2. Header cells are reached by functions on column labels, as pandas allows in the column position.

## [2026-12-18] decision | Shapes on selections with gaps; Styler a minor route
Owner: layers on a selection with gaps should offer shape options. Names decided by the coordinator: `per="cell" | "block" | "box"`, default "block" (a rectangular selection keeps its one shape), plus "region" for `outline` (one blocky outline along the cells). The docs lead with selections; the Styler becomes a minor import route, kept apart in `styler.py` (reading) and `_styled.py` (applying through `Selection.set`).

## [2026-12-18] decision | Selection engine and verbs; selection coverage
Owner: the package is a selection engine plus verbs; expression and function keys are the way forward. Written into `devdocs/architecture.md` as load-bearing. New item "Selection coverage": `pd.col` on row-index levels (as `query`) and on header levels (`columns.to_frame()`), set operations `|`, `&`, `-` (as `pandas.Index`), title keys, header levels by name, label cells of one level. Checked by the coordinator: `index.to_frame()` and `columns.to_frame()` evaluate `pd.col` on level names, unnamed levels as `0`, `1`.

## [2026-12-18] done | Selections by condition
`t.loc`, `t.rows`, `t.labels`, `t.iloc` and `t.header` take pandas keys: masks, functions of `t.data` (before: a function saw a frame of positions and could select WRONG cells), `pd.col` in the row position (pandas 3; a `pd.col` in the column position raises `TypeError`, on a MultiIndex top level `ValueError`). `Selection.where(cond)` as pandas' `where`. `shade`, `outline`, `rule` take `per="block" | "cell" | "box"`, `outline` also `"region"`; blocks in reading order, a rectangle is one block; `heat` has no `per` (one colour per cell anyway). Highlight family is `where` plus a shade. Docs lead with selections; `docs/styler.md` is the Styler's one page; `headers/plot_3_coloured_groups` no longer uses a Styler. README quick start and the new example use `pd.col`, so they skip on Python 3.10 (pandas 2.3). Coordinator checks: pytest 1016 passed; ty and prek pass; strict build 47 of 47; 99 of 100 images identical, `layers/plot_4_selection_gaps` changed on purpose; the 4 new figures viewed.

## [2026-12-18] decision | Per cell or per group
Owner: verbs differ in acting per cell or per group. `per=` stays the one switch and goes on every verb where both make sense (`annotate`, `add_badge`); each verb states its natural mode; `Selection.iter_cells()` is the plain loop; no `sel.each` proxy.

## [2026-12-18] done | Selection coverage
`pd.col` names a data column or a row-index level on the row side (as `query`; a name that is both raises), and a column level name on the header side (`columns.to_frame()`); set operations `|`, `&`, `-` on selections of one table; `t.titles[key]`; header levels by name; `t.labels[rows, level]`; `Selection.iter_cells()` in reading order. Example `selections/plot_5_levels_and_set_operations.py`.

## [2026-12-18] done | Per cell or per group
`annotate` and `add_badge` take `per=` (default "block", through shade's `_split`); on a selection with gaps `annotate` now gives one text per block (`per="box"` keeps the old result). `span` and `add_bracket` raise `TypeError` on `per=`. Every verb's docstring states its natural mode (the coordinator added the sentence to `Selection.set`); the three modes are listed in `devdocs/architecture.md`. Coordinator checks after merging both: pytest 1083 passed; ty and prek pass; strict build 48 of 48; 104 existing images identical; 3 new figures viewed.

## [2026-12-18] done | Generic selection engine
`src/mpltablelayers/_select/`: `spec.py`, `headers.py`, `rows.py`, `periods.py` (moved), `cells.py` (`Cells`: positions, blocks, `iter_cells`, `|`, `&`, `-`, `where`), `pdcol.py`, `keys.py` (selectors `loc`, `iloc`, `rows`, `labels`, `header`, `cells`, `titles`, `body`; `Indexer(spec, select, data=None, wrap=None)`). Imports pandas and numpy only and nothing from the parent package; `grid.Selection` subclasses `Cells` and adds the table, transform and verbs. `tests/test_select_engine.py` stubs the parent package in a fresh interpreter and asserts no matplotlib module is loaded; the coordinator saw it fail on a planted `import matplotlib.pyplot`. Coordinator checks: pytest 1084 passed; ty and prek pass; strict build 48 of 48; 107 gallery images identical. Public API unchanged.

## [2026-12-18] done | Outlines above cell borders
`OUTLINE_ZORDER = 2.7` (`_backend.py`): a `PatchLayer` without `zorder` and with a transparent face (`outline`, `highlight_*` with `fill=False`) and `rule` draw above cell edges and texts (2.5), spans (2.55) and header rules (2.6), below layer texts (3). Outlines cannot sit between cell edges and cell texts: the table draws both in one artist. Bands listed in `devdocs/memory.md`. `pad` workarounds removed except two that do more (dashed grey `highlight_null`; the `per=` comparison). 10 pixel tests (5 layers on matplotlib and blume) failed on the old code.

## [2026-12-18] done | Connections between tables
`add_connection(selection, to, axes=None, xy=(1, 0.5), *, to_xy=(0, 0.5), **kwargs)`: `to` is a data point with `axes`, or a selection of any table in the figure; a selection with `axes` or a point without raises `TypeError`; `to_xy` is ignored with a data point. The rank-change example connects the two tables directly. Coordinator checks after merging both: pytest 1099 passed; ty and prek pass; strict build 48 of 48; 107 images compared, 8 changed as the outlines worker listed (outlines on borders); 3 pairs viewed.

## [2026-12-18] done | Empty rows by key
`RowLayout.empty_index` keeps the keys of dropped empty rows; a label, tuple (full or partial) or list in `t.rows`, `t.loc` and `t.labels` selects every drawn row with that key, data and empty rows together, as pandas does for a repeated key; slices, masks, functions and `pd.col` stay data rows only. `values` gives None on empty-row cells; `where` drops them. The chart-row example uses `"_chart"` instead of `t.cells[-1, ...]`. Owner: `where` on a selection without body cells keeps raising (as for title rows), not an empty selection. Coordinator checks: pytest 1114 passed; ty, prek and the engine import guard pass; strict build 48 of 48; 107 images identical.

## [2026-12-18] decision | Python 3.11 and pandas 3 floors; 0.2.0 dated
Owner: Python 3.11 minimum. The coordinator also set `pandas>=3.0`, so `pd.col` (README quick start, two examples) works for every user; pandas 3 itself needs Python 3.11. Classifiers, CI matrix and ruff `target-version` follow; ruff's UP042 made `Region` an `enum.StrEnum`. CHANGELOG dated as 0.2.0 (2026-12-18), owner releases as `v0.2.0`. Checks: pytest 1114 passed on Python 3.14 and on 3.11; ty and prek pass; strict build 48 of 48; 107 images identical.
