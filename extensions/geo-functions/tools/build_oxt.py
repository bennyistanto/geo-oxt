"""Build the installable extension: python tools/build_oxt.py  ->  dist/geo-functions-VERSION.oxt

The function list in idl/XGeoFunctions.idl is compiled to src/GeoFunctions.rdb with unoidl-write from the LibreOffice
SDK whenever the IDL is newer. Without the SDK the committed .rdb is used. Translations come from translations/*.md.
"""
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
IDL = ROOT / "idl" / "XGeoFunctions.idl"
RDB = SRC / "GeoFunctions.rdb"
TRANSLATIONS = ROOT / "translations"
OFFICE = Path(os.environ.get("LIBREOFFICE", r"C:\Program Files\LibreOffice"))
sys.path.insert(0, str(SRC / "pythonpath"))
from geofunctions import i18n  # noqa: E402


def compile_idl():
    """Compile the IDL when it is newer than the .rdb. Returns what was done."""
    if RDB.exists() and RDB.stat().st_mtime >= IDL.stat().st_mtime:
        return "GeoFunctions.rdb is up to date"
    tool = OFFICE / "sdk" / "bin" / "unoidl-write.exe"
    if not tool.exists():
        if RDB.exists():
            return f"GeoFunctions.rdb is older than the IDL, but {tool} is missing: using it as it is"
        raise SystemExit(f"Need {tool} (the LibreOffice SDK) to compile {IDL.name}")
    program = OFFICE / "program"
    env = dict(os.environ, PATH=f"{program}{os.pathsep}{os.environ.get('PATH', '')}")
    subprocess.run([str(tool), str(program / "types.rdb"), str(program / "types" / "offapi.rdb"), str(IDL), str(RDB)],
                   check=True, env=env)
    return "compiled GeoFunctions.rdb"


def languages():
    """{code: texts} of every translation file, English first."""
    out = {}
    for path in sorted(TRANSLATIONS.glob("*.md"), key=lambda p: (p.stem != i18n.SOURCE, p.stem)):
        head, texts = i18n.parse(path.read_text("utf8"))
        if head.get("language") == path.stem:
            out[path.stem] = texts
    return out


def check(langs):
    source = langs[i18n.SOURCE]
    lines = []
    for code, texts in langs.items():
        if code != i18n.SOURCE:
            missing = [k for k in source if not texts.get(k)]
            lines.append(f"{code}: {len(source) - len(missing)} of {len(source)} texts"
                         + (f", missing (English is used): {', '.join(missing)}" if missing else ""))
    return lines


def description(langs):
    """description.xml naming every language, and {file name: text} of the descriptions."""
    xml = (SRC / "description.xml").read_text("utf8")
    english = langs[i18n.SOURCE]["extension.name"]
    names = "".join(f'<name lang="{code}">{escape(t.get("extension.name") or english)}</name>' for code, t in langs.items())
    texts = {f"description-{code}.txt": t["extension.description"] for code, t in langs.items() if t.get("extension.description")}
    sources = "".join(f'<src lang="{name[12:-4]}" xlink:href="{name}"/>' for name in texts)
    xml = re.sub(r"<display-name>.*?</display-name>", f"<display-name>{names}</display-name>", xml, flags=re.S)
    xml = re.sub(r"<extension-description>.*?</extension-description>",
                 f"<extension-description>{sources}</extension-description>", xml, flags=re.S)
    return xml, texts


def build(quiet=False):
    note = compile_idl()
    version = re.search(r'<version value="([^"]+)"', (SRC / "description.xml").read_text("utf8"))[1]
    langs = languages()
    files = {p.relative_to(SRC).as_posix(): p for p in SRC.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    files.update({f"pythonpath/geofunctions/translations/{code}.md": TRANSLATIONS / f"{code}.md" for code in langs})
    files["LICENSE"] = ROOT.parents[1] / "LICENSE"
    made = {}
    made["description.xml"], texts = description(langs)
    made.update(texts)
    out = ROOT / "dist" / f"geo-functions-{version}.oxt"
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(set(files) | set(made)):
            if name in made:
                z.writestr(name, made[name].encode("utf8"))
            else:
                z.write(files[name], name)
    if not quiet:
        print(note)
        print("\n".join(check(langs)))
    return out


if __name__ == "__main__":
    path = build()
    print(f"{path} ({path.stat().st_size / 1e3:.0f} kB)")
