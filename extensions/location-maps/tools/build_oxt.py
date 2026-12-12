"""Build the installable extension: python build_oxt.py  ->  dist/location-maps-VERSION.oxt

Translations come from translations/*.md (see translations/README.md). The build puts them in the extension, writes the
menu titles and the description in every language, and reports texts that are missing or keep the wrong {names}.

It also writes update.xml, which LibreOffice reads from the main branch on GitHub to see whether there is a newer version.
Push it together with the release, not before: it points at the release's file.
"""
import re
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
TRANSLATIONS = ROOT / "translations"
sys.path.insert(0, str(SRC / "pythonpath"))
from locationmaps import i18n  # noqa: E402

RELEASES = "https://github.com/bennyistanto/geo-oxt/releases"
MENU_KEYS = ("menu.insert", "menu.settings", "toolbar.insert", "toolbar.settings")


def languages():
    """{code: (head, texts)} of every translation file, English first."""
    out = {}
    for path in sorted(TRANSLATIONS.glob("*.md"), key=lambda p: (p.stem != i18n.SOURCE, p.stem)):
        head, texts = i18n.parse(path.read_text("utf8"))
        if "language" not in head:  # README.md
            continue
        if head.get("language") != path.stem:
            print(f"skipped {path.name}: its 'language:' line must say {path.stem}")
            continue
        out[path.stem] = (head, texts)
    return out


def check(langs):
    """Lines that say how complete each translation is, and what is wrong in it."""
    source = langs[i18n.SOURCE][1]
    report = []
    for code, (head, texts) in langs.items():
        if code == i18n.SOURCE:
            continue
        missing = [k for k in source if not texts.get(k)]
        unknown = [k for k in texts if k not in source]
        broken = [k for k in texts if k in source and i18n.fields(texts[k]) != i18n.fields(source[k])]
        line = f"{code} ({head.get('name', code)}): {len(source) - len(missing)} of {len(source)} texts"
        for label, keys in (("missing, English is used", missing), ("not in en.md, ignored", unknown),
                            ("with other {names} than English, English is used", broken)):
            if keys:
                line += f"\n  {len(keys)} {label}: {', '.join(keys[:8])}{' ...' if len(keys) > 8 else ''}"
        report.append(line)
    return report


def addons(langs):
    """Addons.xcu with the menu and toolbar titles in every language."""
    xml = (SRC / "Addons.xcu").read_text("utf8")
    source = langs[i18n.SOURCE][1]
    key_of = {source[k]: k for k in MENU_KEYS}

    def titles(m):
        key = key_of.get(m[2])
        if key is None:
            raise ValueError(f"Addons.xcu title {m[2]!r} is not one of {MENU_KEYS} in en.md")
        values = "".join(f'<value xml:lang="{code}">{escape(texts[key])}</value>'
                         for code, (_, texts) in langs.items() if code != i18n.SOURCE and texts.get(key))
        return f'{m[1]}<value xml:lang="en-US">{escape(source[key])}</value>{values}</prop>'

    return re.sub(r'(<prop oor:name="Title">)<value xml:lang="en-US">([^<]*)</value></prop>', titles, xml)


def description(langs):
    """description.xml naming every language, and {file name: text} of the descriptions."""
    xml = (SRC / "description.xml").read_text("utf8")
    names = "".join(f'<name lang="{code}">{escape(texts.get("extension.name") or langs[i18n.SOURCE][1]["extension.name"])}</name>'
                    for code, (_, texts) in langs.items())
    texts = {f"description-{code}.txt": t["extension.description"] for code, (_, t) in langs.items() if t.get("extension.description")}
    sources = "".join(f'<src lang="{name[12:-4]}" xlink:href="{name}"/>' for name in texts)
    xml = re.sub(r"<display-name>.*?</display-name>", f"<display-name>{names}</display-name>", xml, flags=re.S)
    xml = re.sub(r"<extension-description>.*?</extension-description>", f"<extension-description>{sources}</extension-description>",
                 xml, flags=re.S)
    return xml, texts


def update_file(version):
    """The answer to LibreOffice's update check: the version on offer, the LibreOffice it needs, and where to get it."""
    xml = (SRC / "description.xml").read_text("utf8")
    head, needs = re.search(r"^.*?<identifier[^>]*/>", xml, re.S)[0], re.search(r"  <dependencies>.*?</dependencies>", xml, re.S)[0]
    tag = f"{RELEASES}/tag/location-maps-{version}"
    return f"""{head}
  <version value="{version}"/>
{needs}
  <update-download>
    <src xlink:href="{RELEASES}/download/location-maps-{version}/location-maps-{version}.oxt"/>
  </update-download>
  <release-notes><src lang="en" xlink:href="{tag}"/></release-notes>
</description>
"""


def build(quiet=False):
    version = re.search(r'<version value="([^"]+)"', (SRC / "description.xml").read_text("utf8"))[1]
    langs = languages()
    files = {p.relative_to(SRC).as_posix(): p for p in SRC.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    files.pop("description-en.txt", None)  # written from en.md below
    files.update({f"packs/{p.name}": p for p in (ROOT / "packs").glob("*.geojson.gz")})
    files.update({f"pythonpath/locationmaps/translations/{code}.md": TRANSLATIONS / f"{code}.md" for code in langs})
    files["LICENSE"] = ROOT.parents[1] / "LICENSE"
    made = {"Addons.xcu": addons(langs)}
    made["description.xml"], descriptions = description(langs)
    made.update(descriptions)
    (ROOT / "update.xml").write_text(update_file(version), encoding="utf8")
    out = ROOT / "dist" / f"location-maps-{version}.oxt"
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(set(files) | set(made)):
            if name in made:
                z.writestr(name, made[name].encode("utf8"))
            else:
                z.write(files[name], name)
    if not quiet:
        print("\n".join(check(langs)))
    return out


if __name__ == "__main__":
    path = build()
    print(f"{path} ({path.stat().st_size / 1e3:.0f} kB)")
