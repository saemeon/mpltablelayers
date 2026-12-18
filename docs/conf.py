"""Sphinx configuration for the mpltablelayers documentation."""

from importlib.metadata import version as _version

project = "mpltablelayers"
author = "Simon Niederberger"
copyright = "2026, Simon Niederberger"
release = _version("mpltablelayers")
version = ".".join(release.split(".")[:2])

extensions = [
    "myst_parser",
    "numpydoc",
    "sphinx.ext.autodoc",
    "sphinx_gallery.gen_gallery",
]

source_suffix = {".rst": "restructuredtext", ".md": "markdown"}
exclude_patterns = ["_build"]

# API pages: numpydoc renders the docstrings; members are listed by hand in api.md
autodoc_typehints = "none"
numpydoc_show_class_members = False
numpydoc_xref_param_type = False

sphinx_gallery_conf = {
    "examples_dirs": "../examples",
    "gallery_dirs": "auto_examples",
    "filename_pattern": r"/plot_",
    # run_all.py renders every example to PNG; it is not an example
    "ignore_pattern": r"run_all\.py|__init__\.py",
    "within_subsection_order": "FileNameSortKey",
    "download_all_examples": False,
    # a call's return value as the last line of a cell is not printed
    "capture_repr": (),
}

html_theme = "pydata_sphinx_theme"
html_title = "mpltablelayers"
html_theme_options = {
    "github_url": "https://github.com/saemeon/mpltablelayers",
    "navbar_align": "left",
    "show_toc_level": 2,
}
html_static_path = []
