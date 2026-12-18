"""The selection engine (`mpltablelayers._select`) runs on pandas alone."""

import subprocess
import sys
from pathlib import Path

import mpltablelayers

# The parent package imports matplotlib in its __init__, so an empty stand-in
# takes its place: the engine and everything it imports must load without it.
PROBE = """
import sys, types
parent = types.ModuleType("mpltablelayers")
parent.__path__ = [{path!r}]
sys.modules["mpltablelayers"] = parent
import mpltablelayers._select as engine
import pandas as pd
data = pd.DataFrame({{"Q4": [1, 5]}}, index=["a", "b"])
spec = engine.TableSpec.from_frame(data, rows=engine.RowLayout.from_frame(data))
found = engine.Indexer(spec, engine.loc, data=data)[lambda d: d["Q4"] > 2, "Q4"]
print(found.positions)
print(sorted(m for m in sys.modules if m.split(".")[0] == "matplotlib"))
"""


def test_engine_imports_no_matplotlib():
    path = str(Path(mpltablelayers.__file__).parent)
    result = subprocess.run(
        [sys.executable, "-c", PROBE.format(path=path)],
        capture_output=True,
        text=True,
        check=True,
    )
    positions, loaded = result.stdout.splitlines()
    assert positions == "((1, 1),)"
    assert loaded == "[]"
