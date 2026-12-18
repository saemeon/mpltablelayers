"""Execute every ``plot_*.py`` example and save the resulting figures to ``output/``.

Run from the repo root:

    uv run python examples/run_all.py
"""

from __future__ import annotations

import runpy
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

EXAMPLES_DIR = Path(__file__).parent
OUTPUT_DIR = EXAMPLES_DIR / "output"


def main() -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)
    for png in OUTPUT_DIR.glob("*.png"):
        png.unlink()

    scripts = sorted(
        p for p in EXAMPLES_DIR.rglob("plot_*.py") if p.name != "run_all.py"
    )

    failed: list[tuple[Path, str]] = []
    for script in scripts:
        plt.close("all")
        rel = script.relative_to(EXAMPLES_DIR)
        stem = rel.with_suffix("").as_posix().replace("/", "__")
        print(f"→ {rel}")
        try:
            runpy.run_path(str(script), run_name="__main__")
        except Exception as exc:
            failed.append((rel, f"{type(exc).__name__}: {exc}"))
            print(f"    ✗ {type(exc).__name__}: {exc}")
            plt.close("all")
            continue

        fignums = plt.get_fignums()
        for i, num in enumerate(fignums, start=1):
            fig = plt.figure(num)
            suffix = "" if len(fignums) == 1 else f"_{i:02d}"
            out = OUTPUT_DIR / f"{stem}{suffix}.png"
            fig.savefig(out, dpi=120, bbox_inches="tight")
            print(f"    ↳ {out.relative_to(EXAMPLES_DIR)}")
        plt.close("all")

    if failed:
        print(f"\n{len(failed)} example(s) failed:")
        for rel, msg in failed:
            print(f"  {rel}: {msg}")


if __name__ == "__main__":
    main()
