"""Draw the figure at the top of README.md from the code of its "Example" section.

Run after the example changes: ``uv run python tools/readme_figure.py``. Writes
``docs/assets/showcase.png``, which the README links on GitHub.
"""

import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
section = (ROOT / "README.md").read_text().split("## Example\n", 1)[1]
code = re.search(r"```python\n(.*?)```", section, re.S).group(1)
exec(code.replace("plt.show()", ""), {"__name__": "__main__"})
plt.gcf().savefig(ROOT / "docs/assets/showcase.png", dpi=150, bbox_inches="tight")
