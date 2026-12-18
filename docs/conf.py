"""Sphinx configuration for the mpltablelayers documentation."""

import logging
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
    "sphinx_llm.txt",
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
        "../examples/layers",
        "../examples/charts_in_cells",
        "../examples/alignment",
        "../examples/chart_links",
        "../examples/integrations",
        "../examples/styler",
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

# llms.txt (llmstxt.org): an index and a Markdown copy of each page for agents;
# llms-full.txt holds all pages in one file
llms_txt_full_build = True
llms_txt_exclude = ["sg_execution_times", "**/sg_execution_times", "genindex", "search"]
llms_txt_description = "Tables for matplotlib, built from layers"
llms_txt_details = (
    "Install with `pip install mpltablelayers` and import it as "
    "`import mpltablelayers as mtl`. `mtl.table(df, ax=ax)` draws a pandas "
    "DataFrame and returns a `Table`. `t.loc`, `t.iloc`, `t.cells`, `t.rows`, "
    "`t.header` and `t.labels` select cells as a `Selection`, with pandas keys: "
    "labels, positions, masks, functions of `t.data` and `pd.col` expressions. "
    "`sel.where(cond)` keeps the cells that meet a condition, and `sel.set(...)` "
    "sets their look. Every element on the table is a plain matplotlib artist on "
    "`Selection.transform`; `shade`, `outline` and `rule` take `per=` (block, "
    "cell, box). Every public function whose first argument is a selection or a "
    "table is also a method of the same name: `mtl.shade(sel)` is `sel.shade()`. "
    "`mtl.table(styler)` imports an existing pandas Styler. The API page lists "
    "every public name; the gallery shows each feature as runnable code."
)


class _MarkdownNodeFilter(logging.Filter):
    """Drop "unknown node type" warnings of the Markdown copy for llms.txt.

    sphinx-llm builds the Markdown pages with sphinx-markdown-builder, which skips
    nodes it cannot write (gallery images, abbreviations, numpydoc classifiers)
    with a warning. The HTML build is unaffected, so the strict build drops only
    these.
    """

    def filter(self, record):
        return "unknown node type" not in record.getMessage()


def setup(app):
    logging.getLogger("sphinx.sphinx.util.docutils").addFilter(_MarkdownNodeFilter())
