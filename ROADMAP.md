# Roadmap
Styled overlay layers (span cells, shading, multi-level headers) for matplotlib, blume and plottable tables.

## In progress
## Todo
- [ ] [Failing ellipse anchor test](#failing-ellipse-anchor-test)
- [ ] [Strict docs build](#strict-docs-build)
## Review
## Ideas
- First PyPI release and a deployed docs site: the README says `pip install mpltablelayers` and links saemeon.github.io/mpltablelayers, but the package is not on PyPI and the docs URL returns 404.

## Topics

### Health

#### Failing ellipse anchor test
done when: `uv run pytest -q` reports 0 failed, and the fix (code or test) is explained in `devdocs/log.md`
- `tests/test_annotations.py::test_cell_ellipse_tracks_anchor`: centre after moving the anchor cell by 0.1 is 0.35, expected `cx_before + 0.05` = 0.05. So `cx_before` is 0 and the after-value is not half the shift. Fails on Python 3.13 and 3.14, matplotlib 3.10.8 and 3.11.2.

#### Strict docs build
done when: `uv run mkdocs build --strict` exits 0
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
