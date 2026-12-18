"""The Python code blocks of README.md run, in order, in one namespace."""

import re
from pathlib import Path

import matplotlib.pyplot as plt

README = Path(__file__).resolve().parents[1] / "README.md"


def test_readme_code_runs():
    blocks = re.findall(r"```python\n(.*?)```", README.read_text(), re.S)
    assert len(blocks) == 3
    namespace: dict = {"__name__": "__main__"}
    try:
        for block in blocks:
            exec(block.replace("plt.show()", ""), namespace)
    finally:
        plt.close("all")
