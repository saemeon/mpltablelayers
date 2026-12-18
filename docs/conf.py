"""Sphinx configuration for the mpltablelayers documentation."""

import sys
from importlib.metadata import version as _version
from pathlib import Path

# _scraper.py sits next to this file
sys.path.insert(0, str(Path(__file__).parent))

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
    # the sections read as a tour: a table, selections, styles, layers, charts,
    # alignment, other back ends
    "subsection_order": [
        "../examples/tables",
        "../examples/selections",
        "../examples/headers",
        "../examples/rows",
        "../examples/styler",
        "../examples/layers",
        "../examples/charts_in_cells",
        "../examples/alignment",
        "../examples/integrations",
    ],
    "within_subsection_order": "FileNameSortKey",
    # figures saved with a tight box, so the cards show little empty space
    "image_scrapers": ("_scraper.tight_scraper",),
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
