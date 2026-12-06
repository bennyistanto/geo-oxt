"""Texts in the user's language.

Each language is one Markdown file, translations/xx.md, written for translators (see translations/README.md). The
extension follows the language LibreOffice shows its own menus in, and uses English for anything not translated.
Nothing here needs LibreOffice, except reading which language it uses.
"""
import os
import re
import string
from pathlib import Path

OVERRIDE = "LOCATIONMAPS_LANGUAGE"
HERE = Path(__file__).resolve().parent
# In the extension the files sit beside this module; in the repository they sit in extensions/location-maps/translations.
FOLDERS = (HERE / "translations", HERE.parents[2] / "translations")
SOURCE = "en"
_cache = {}
_language = SOURCE


def folder():
    return next((f for f in FOLDERS if (f / f"{SOURCE}.md").exists()), FOLDERS[0])


def parse(text):
    """({setting: value}, {key: text}) from the content of a translation file."""
    head, texts, key, lines = {}, {}, None, []

    def done():
        if key is not None:
            paragraphs = re.split(r"\n\s*\n", "\n".join(lines).strip())
            texts[key] = "\n\n".join(" ".join(x.strip() for x in p.splitlines()) for p in paragraphs if p.strip())

    for line in text.splitlines():
        if line.startswith("## "):
            done()
            key, lines = line[3:].strip(), []
        elif line.startswith("# "):  # a section title ends the text above it
            done()
            key, lines = None, []
        elif key is None:
            m = re.fullmatch(r"(language|name):\s*(\S.*)", line.strip())
            if m:
                head[m[1]] = m[2].strip()
        elif not line.startswith(">"):
            lines.append(line)
    done()
    return head, texts


def load(code):
    """{key: text} of one language, or {} when there is no file for it."""
    if code not in _cache:
        path = folder() / f"{code}.md"
        _cache[code] = parse(path.read_text("utf8"))[1] if path.exists() else {}
    return _cache[code]


def available():
    """{code: name of the language in itself} of every translation file."""
    out = {}
    for path in sorted(folder().glob("*.md")):
        head, _ = parse(path.read_text("utf8"))
        if head.get("language") == path.stem:
            out[path.stem] = head.get("name", path.stem)
    return out


def choose(locale):
    """The file to use for a LibreOffice language such as "id", "pt-BR" or "en-US": exact, then the language alone."""
    have = available()
    locale = (locale or "").replace("_", "-")
    for code in (locale, locale.split("-")[0].lower()):
        if code in have:
            return code
    return SOURCE


def use(code):
    global _language
    _language = code if code in available() else SOURCE


def language():
    return _language


def t(key, **values):
    """The text for key in the language in use, else in English, else the key itself. Fills in {values}."""
    text = load(_language).get(key) or load(SOURCE).get(key) or key
    if values:
        try:
            return text.format(**values)
        except (KeyError, IndexError, ValueError):  # a translation with a broken {name}: fall back to English
            return (load(SOURCE).get(key) or key).format(**values)
    return text


def fields(text):
    """The {names} in a text, to check that a translation keeps them."""
    return {f for _, f, _, _ in string.Formatter().parse(text) if f}


def office_locale(ctx):
    """The language LibreOffice shows its menus in.

    LibreOffice writes that language to ooLocale when it starts. UILocale is the choice in Tools > Options > Language
    Settings > Languages; LibreOffice empties it when that language is not installed, so it is only a fallback.
    """
    provider = ctx.ServiceManager.createInstanceWithContext("com.sun.star.configuration.ConfigurationProvider", ctx)
    from com.sun.star.beans import PropertyValue  # only here, so the rest works without LibreOffice
    for path, name in (("/org.openoffice.Setup/L10N", "ooLocale"), ("/org.openoffice.Office.Linguistic/General", "UILocale")):
        p = PropertyValue()
        p.Name, p.Value = "nodepath", path
        try:
            value = provider.createInstanceWithArguments("com.sun.star.configuration.ConfigurationAccess", (p,)).getByName(name)
        except Exception:
            continue
        if value:
            return value
    return SOURCE


def follow_office(ctx):
    """Use the language LibreOffice shows its menus in. Called at the start of every command.

    The environment variable LOCATIONMAPS_LANGUAGE, such as id, overrides it: a translator can see a translation without
    installing LibreOffice in that language.
    """
    try:
        use(choose(os.environ.get(OVERRIDE) or office_locale(ctx)))
    except Exception:
        use(SOURCE)
