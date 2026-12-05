"""Build the installable extension: python build_oxt.py  ->  dist/location-maps-VERSION.oxt"""
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"


def build():
    version = re.search(r'<version value="([^"]+)"', (SRC / "description.xml").read_text("utf8"))[1]
    files = {p.relative_to(SRC).as_posix(): p for p in SRC.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    files.update({f"packs/{p.name}": p for p in (ROOT / "packs").glob("*.geojson.gz")})
    files["LICENSE"] = ROOT.parents[1] / "LICENSE"
    out = ROOT / "dist" / f"location-maps-{version}.oxt"
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(files):
            z.write(files[name], name)
    return out


if __name__ == "__main__":
    path = build()
    print(f"{path} ({path.stat().st_size / 1e3:.0f} kB)")
