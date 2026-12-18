# mpltablelayers

hub: toolkit
kind: library
stage: alpha
naming reference: matplotlib

Styled overlay layers (span cells, background shading, multi-level headers) on top of matplotlib, blume and plottable tables. Docs: MkDocs Material with the `mkdocs-gallery` plugin.

## Commands
- Tests: `uv run pytest -q`
- Lint: `uv run prek run --all-files`
- Docs: `uv run mkdocs serve` (live preview), `uv run mkdocs build` (static build into `site/`)
- Example PNGs without the docs build: `uv run --with blume --with plottable python examples/run_all.py` (writes `examples/output/`, gitignored)

## Facts
- Read `devdocs/memory.md` before larger tasks: it holds the table API gotchas.
- Gallery examples follow fixed rules (directory, file name, docstring, `# %%` cells): read `devdocs/architecture.md` before you add or change one.
- `blume` and `plottable` are optional runtime dependencies of two examples only. They are deliberately not in `pyproject.toml`; pass them with `--with`.
- The gallery plugin writes `docs/generated/gallery/`. Do not edit those files by hand.
