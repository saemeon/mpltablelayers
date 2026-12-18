"""Every gallery figure is complete when sphinx-gallery saves it.

sphinx-gallery saves and closes the figures at the end of each ``# %%`` cell, so
a layer that a later cell adds to an earlier figure does not show on the page.
This test runs each example cell by cell as sphinx-gallery does (without a docs
build) and fails if a later cell changes a figure saved before, or if a cell
saves an empty figure (e.g. ``plt.tight_layout()`` in a cell without one).
"""

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
import pytest

matplotlib.use("Agg")

ROOT = Path(__file__).parents[1] / "examples"
EXAMPLES = sorted(ROOT.rglob("plot_*.py"))


def _signature(fig):
    """Return the artists of a drawn figure, as a fingerprint of its content."""
    fig.canvas.draw()
    signature = len(fig.findobj())
    return signature


def problems(script: Path) -> list[str]:
    """Run `script` cell by cell and return the figures that lose content."""
    parser = pytest.importorskip(
        "sphinx_gallery.py_source_parser",
        reason="sphinx-gallery is not installed (uv sync --group doc)",
    )
    _, blocks = parser.split_code_and_text_blocks(str(script))
    cells = [block.content for block in blocks if block.type == "code"]
    namespace = {"__name__": "__main__", "__file__": str(script)}
    saved = []  # (cell number, figure, signature when saved)
    found = []
    plt.close("all")
    for number, code in enumerate(cells, start=1):
        exec(compile(code, str(script), "exec"), namespace)
        for num in plt.get_fignums():
            fig = plt.figure(num)
            if not fig.get_children()[1:]:  # only the figure patch
                found.append(f"code cell {number} saves an empty figure")
            saved.append((number, fig, _signature(fig)))
        plt.close("all")
    for number, fig, signature in saved:
        if _signature(fig) != signature:
            found.append(f"a later cell changes the figure of code cell {number}")
    return found


@pytest.mark.parametrize("script", EXAMPLES, ids=lambda p: p.name)
def test_each_figure_is_complete_when_saved(script):
    if "pd.col(" in script.read_text() and not hasattr(pd, "col"):
        pytest.skip(f"{script.name} uses pd.col, which needs pandas 3")
    assert problems(script) == []


SPLIT = '''"""
Split
=====

A figure split over two cells.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

fig, ax = plt.subplots()
t = mtl.table(pd.DataFrame({"a": [1, 2]}), ax=ax)

# %%
# The shade below is lost on the built page.

t.loc[:, "a"].shade()
_ = plt.tight_layout()
'''


def test_problems_finds_a_split_figure(tmp_path):
    script = tmp_path / "plot_split.py"
    script.write_text(SPLIT)
    assert problems(script) == [
        "code cell 2 saves an empty figure",
        "a later cell changes the figure of code cell 1",
    ]


def test_problems_passes_the_same_figure_in_one_cell(tmp_path):
    script = tmp_path / "plot_whole.py"
    script.write_text(
        SPLIT.replace("# %%\n# The shade below is lost on the built page.\n", "")
    )
    assert problems(script) == []
