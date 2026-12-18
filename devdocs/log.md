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
