"""Every gallery example runs when copied alone: no local helpers, no private names."""

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1] / "examples"
EXAMPLES = sorted(ROOT.rglob("plot_*.py"))
LOCAL = {p.stem for p in ROOT.rglob("*.py")}


def problems(source: str) -> list[str]:
    """Return the imports that stop the example from running on its own."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom):
            if node.level:
                found.append(f"relative import from {node.module!r}")
                continue
            names = [node.module or ""]
        elif isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        else:
            continue
        for name in names:
            parts = name.split(".")
            if parts[0] in LOCAL:
                found.append(f"local module {name}")
            elif parts[0] == "mpltablelayers" and len(parts) > 1:
                found.append(f"submodule {name}: use the top-level name")
    return found


@pytest.mark.parametrize("script", EXAMPLES, ids=lambda p: p.name)
def test_example_is_self_contained(script):
    assert problems(script.read_text()) == []


def test_problems_finds_helpers_and_submodules():
    source = (
        "from . import util\nimport run_all\nfrom mpltablelayers._table import table\n"
    )
    assert len(problems(source)) == 3
