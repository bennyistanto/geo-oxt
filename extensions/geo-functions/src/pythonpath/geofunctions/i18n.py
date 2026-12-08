"""Texts in the language of Calc's function list, from translations/xx.md (same format as Location Maps).

Nothing here needs LibreOffice.
"""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
# In the extension the files sit beside this module; in the repository they sit in extensions/geo-functions/translations.
FOLDERS = (HERE / "translations", HERE.parents[2] / "translations")
SOURCE = "en"
_cache = {}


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


def choose(language, country=""):
    """The translation file for a LibreOffice locale such as ("id", "ID") or ("pt", "BR"): exact, then the language alone."""
    for code in (f"{language}-{country}" if country else None, language.lower() if language else None):
        if code and (folder() / f"{code}.md").exists():
            return code
    return SOURCE


def text(code, key):
    """The text for key in that language, else in English, else the key itself."""
    return load(code).get(key) or load(SOURCE).get(key) or key
