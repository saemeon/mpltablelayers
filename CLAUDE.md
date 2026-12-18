# mpltablelayers

hub: toolkit
kind: library
stage: alpha
naming reference: matplotlib

Styled overlay layers (span cells, background shading, multi-level headers) on top of matplotlib, blume and plottable tables. Docs: Sphinx with sphinx-gallery (`docs/conf.py`).

## Commands
- Tests: `uv run pytest -q`
- Lint: `uv run prek run --all-files` (fails on old files until the ROADMAP item "Clean lint" is done; workers lint their own files with `--files`)
- Docs: `uv run sphinx-build -W --keep-going -b html docs docs/_build/html` (strict; runs every example); view with `python3 -m http.server 8001 --directory docs/_build/html`
- Example PNGs without the docs build: `uv run --with blume --with plottable python examples/run_all.py` (writes `examples/output/`, gitignored)

## Facts
- Read `devdocs/memory.md` before larger tasks: it holds the table API gotchas.
- Gallery examples follow fixed rules (directory, file name, docstring, `# %%` cells): read `devdocs/architecture.md` before you add or change one.
- `blume` and `plottable` are supported back ends but not runtime dependencies: they are in the `doc` dependency group (for their gallery examples), not in `[project] dependencies`.
- Public interface is flat (owner, 2026-12-18): every public name is importable from `mpltablelayers`; modules are internal. Design: `devdocs/design-table-object.md`.
- sphinx-gallery writes `docs/auto_examples/`. Do not edit those files by hand.
- `local/` is untracked: notes on downstream users and the word list of the `local-words` hook. Read it before work for a downstream package; never commit its content.
