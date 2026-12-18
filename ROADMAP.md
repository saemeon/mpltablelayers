# Roadmap
Styled overlay layers (span cells, shading, multi-level headers) for matplotlib, blume and plottable tables.

## In progress
## Todo
- [ ] [Gallery polish](#gallery-polish)
- [ ] [Clean lint](#clean-lint)
- [ ] [Trusted publishing and first release](#trusted-publishing-and-first-release)
## Review
## Ideas
- Docs: `devdocs/design-table-object.md` still describes the old helpers (module table, `make_table` as a thin wrapper); mark it as history or update it to `mtl.table`. From the hard-cut worker.
- Layers: `map_cells` skips cells without a value, so a missing value in a selection stays unshaded; a keyword such as `skip_missing=False` would draw on them too. Public API, so not built. From the layers worker.
- Layers: `sel.transform` is the union box, so one patch on a selection that skips title or empty rows also covers them; a per-cell form (`map_cells`) is the answer, and the gallery should show it. From the placement worker.
- Core: `_styled.apply` sets Styler styles on matplotlib cells directly; once `Selection.set` exists (design note section 7), route it through `.set`, so Styler styles and user `.set` calls work together and are recorded. From the Styler worker.
- Core: column widths in em or points that stay fixed when the figure is resized (today widths are axes fractions, so a row-label column set in em is converted once at build). From the header/row worker.

## Topics

### First release (0.1)
Goal (owner, 2026-12-18): a first release as fast as possible; minor releases may still break the API. The general-purpose table pieces live here. Decided: a table object built in steps, with `make_table` as a thin wrapper; keep the matplotlib, blume and plottable back ends; 0.1 holds all modules below. The gallery gets one section per module, each showing several configurations and use cases. Interface (owner, 2026-12-18): flat, everything public at the top level with clean names (e.g. `mtl.booktabs`, `mtl.expand_periods`), for discoverability; modules stay internal; the end goal, refactoring towards it is allowed. Design: `devdocs/design-table-object.md` (approved 2026-12-18); layers: `devdocs/brainstorm-layers.md` (accepted 2026-12-18). Name kept: mpltablelayers, tagline "Tables for matplotlib, built from layers".

#### Gallery polish
done when: every gallery example follows the "Data and look" rules in `devdocs/architecture.md` (neutral made-up data, thumbnail figure between 4:3 and 3:2 with a small table, finished look), checked by viewing each page and its card; the scraper crops empty space (e.g. `matplotlib_scraper` with `bbox_inches="tight"`) if that helps; the owner has looked at the gallery (owner)
- Owner, 2026-12-18: some examples do not look good; wide tables give poor square thumbnails.
- Run after the four drawing workers are merged, since they add examples.

### Health

#### Clean lint
done when: `uv run prek run --all-files` passes with no changes
- Owner, 2026-12-18: bump the ruff pin in `.pre-commit-config.yaml` to the lock's version. The repo already runs prek (dev dependency, CONTRIBUTING); fix the CONTRIBUTING link, which points to `saemeon/prek` instead of `j178/prek`.
- ruff: 4 check errors (E731 in `examples/plot_hierarchical_header_with_logo.py`, E501 in `examples/run_all.py`, I001 in `annotations.py` and `table.py`); 5 files to reformat. Pre-commit pins ruff v0.9.0; the lock has 0.15.6.

### Release

#### Trusted publishing and first release
done when: `publish.yml` builds with `fetch-depth: 0`, `uv build` and `twine check`, then publishes with `id-token: write` and no environment (the owner's PyPI pending publisher has none, 2026-12-18) (YAML in the release worker's hand-over); `docs.yml` deploys the docs; the owner has made the PyPI pending publisher and set the Pages source "GitHub Actions" (owner); a `v0.1.0` GitHub release is published (owner) and `pip install mpltablelayers` works
- [ ] `publish.yml` on trusted publishing
- [x] PyPI pending publisher (owner, 2026-12-18)
- [ ] Pages source "GitHub Actions" (owner)
- [ ] `v0.1.0` release and `PYPI_API_TOKEN` deleted (owner)
