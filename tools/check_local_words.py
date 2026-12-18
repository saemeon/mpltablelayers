"""Fail if a file contains a word listed in the local, untracked word list.

The list is ``local/forbidden-words.txt``: one regular expression per line, matched
case-insensitively; blank lines and lines starting with ``#`` are skipped. Without
the list the check passes, so it runs only where the list exists.
"""

import re
import sys
from pathlib import Path

WORDS = Path(__file__).parents[1] / "local" / "forbidden-words.txt"
BASE64 = r"(?<![A-Za-z0-9+/])"  # ignore matches inside base64 runs (embedded images)


def main(paths: list[str]) -> int:
    """Print each hit and return 1 if there is one."""
    if not WORDS.exists():
        return 0
    lines = WORDS.read_text().splitlines()
    words = [w.strip() for w in lines if w.strip() and not w.startswith("#")]
    if not words:
        return 0
    pattern = re.compile(BASE64 + "(?:" + "|".join(words) + ")", re.IGNORECASE)
    found = 0
    for path in paths:
        try:
            text = Path(path).read_text()
        except (UnicodeDecodeError, OSError):
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if pattern.search(line):
                print(f"{path}:{number}: a word from the local list")
                found = 1
    return found


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
