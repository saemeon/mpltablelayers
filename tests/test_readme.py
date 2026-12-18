"""The Python code blocks of README.md run, in order, in one namespace."""

import re
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import pytest

README = Path(__file__).resolve().parents[1] / "README.md"


@pytest.mark.skipif(
    not hasattr(pd, "col"), reason="the quick start uses pd.col, which needs pandas 3"
)
def test_readme_code_runs():
    blocks = re.findall(r"```python\n(.*?)```", README.read_text(), re.S)
    assert len(blocks) == 3
    namespace: dict = {"__name__": "__main__"}
    try:
        for block in blocks:
            exec(block.replace("plt.show()", ""), namespace)
    finally:
        plt.close("all")
