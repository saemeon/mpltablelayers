"""Build devdocs/brainstorm-layers.html from the markdown, with the sketches inlined.

Run: uv run --no-project --with markdown python devdocs/brainstorm-layers/build_html.py
"""

import base64
import re
from pathlib import Path

import markdown

here = Path(__file__).parent
md = (here.parent / "brainstorm-layers.md").read_text()
body = markdown.markdown(md, extensions=["tables", "fenced_code"])


def inline(m):
    data = base64.b64encode((here.parent / m.group(1)).read_bytes()).decode()
    return f'src="data:image/png;base64,{data}"'


body = re.sub(r'src="(brainstorm-layers/[^"]+\.png)"', inline, body)
css = """
body{font:15px/1.5 -apple-system,system-ui,sans-serif;max-width:1100px;
  margin:2em auto;padding:0 1em;color:#222}
table{border-collapse:collapse;font-size:13px;margin:1em 0}
th,td{border-bottom:1px solid #ddd;padding:4px 8px;text-align:left;
  vertical-align:top}
th{border-bottom:2px solid #333}
code{background:#f3f3f3;padding:0 3px;border-radius:3px;font-size:12px}
img{max-width:560px;display:block;margin:1em 0 0}em{color:#555}
h2{margin-top:2em;border-bottom:1px solid #ccc}
"""
head = (
    '<head><meta charset="utf-8"><title>Brainstorm: layers</title>'
    f"<style>{css}</style></head>"
)
html = f'<!DOCTYPE html><html lang="en">{head}<body>{body}</body></html>'
(here.parent / "brainstorm-layers.html").write_text(html)
print(len(html))
