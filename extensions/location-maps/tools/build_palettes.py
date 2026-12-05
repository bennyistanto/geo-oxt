"""Turn ColorBrewer's own scheme list into src/pythonpath/locationmaps/palettes.json.

    python build_palettes.py colorbrewer_schemes.js

Source: https://github.com/axismaps/colorbrewer, commit 7d135fc. The file is read as text, never run.
"""
import json
import re
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "src" / "pythonpath" / "locationmaps" / "palettes.json"
SINGLE = {"Blues", "Greens", "Greys", "Oranges", "Purples", "Reds"}  # the "single hue" group in colorbrewer.js

out = {}
for name, body in re.findall(r"^(\w+):\s*\{(.*?'properties'.*)$", Path(sys.argv[1]).read_text("utf8"), re.M):
    kind = re.search(r"'type':\s*'(\w+)'", body)[1]
    blind = [int(x) for x in re.search(r"'blind':\s*\[([^\]]*)\]", body)[1].split(",")]
    sizes = {}
    for n, colours in re.findall(r"(\d+):\s*\[((?:\s*'rgb\([^)]*\)',?)+)\s*\]", body):
        rgb = [tuple(map(int, c)) for c in re.findall(r"rgb\((\d+),\s*(\d+),\s*(\d+)\)", colours)]
        assert len(rgb) == int(n), (name, n)
        sizes[n] = ["%02x%02x%02x" % c for c in rgb]
    assert sorted(map(int, sizes)) == list(range(3, 3 + len(sizes))), name
    flags = dict(enumerate(blind * len(sizes) if len(blind) == 1 else blind, 3))  # a missing flag counts as not safe, as on the website
    safe = [n for n in map(int, sizes) if flags.get(n) == 1]
    out[name] = {"type": kind, "single": name in SINGLE, "safe": safe, "colours": sizes}
OUT.write_text(json.dumps(out, separators=(",", ":")) + "\n", encoding="utf8", newline="\n")
print(len(out), "palettes", {t: sum(p["type"] == t for p in out.values()) for t in ("seq", "div", "qual")}, f"{OUT.stat().st_size / 1e3:.0f} kB")
