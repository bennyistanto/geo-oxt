"""Translations: the file format, choosing a language, and that every text the code asks for exists in English."""
import re
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "pythonpath"))


class Stand(types.ModuleType):
    """An empty LibreOffice module, so settings.py can be imported to read its tables."""

    def __getattr__(self, name):
        return type(name, (), {})


for _name in ("unohelper", "com", "com.sun", "com.sun.star", "com.sun.star.awt", "com.sun.star.beans"):
    sys.modules.setdefault(_name, Stand(_name))
from locationmaps import i18n, place, settings, style  # noqa: E402

CODE = [ROOT / "src" / "component.py"] + sorted((ROOT / "src" / "pythonpath" / "locationmaps").glob("*.py"))
ENGLISH = i18n.load("en")


@pytest.fixture(autouse=True)
def english_after():
    yield
    i18n.use("en")


def test_parse_reads_keys_paragraphs_and_skips_notes():
    head, texts = i18n.parse("# T\n\nlanguage: xx\nname: Test\n\nintro\n\n## a.b\n> a note\nOne\ntwo\n\nThree\n\n# Section\n\n## c\n{n} pt\n")
    assert head == {"language": "xx", "name": "Test"}
    assert texts == {"a.b": "One two\n\nThree", "c": "{n} pt"}


def used_keys():
    """Keys the code names literally, plus the families it builds from a prefix."""
    text = "\n".join(p.read_text("utf8") for p in CODE)
    keys = set(re.findall(r"""\bt\(\s*["']([a-z_]+\.[a-z_.]+)["']""", text))
    keys |= {k for d in (place.KINDS, place.SYMBOLS, style.SYMBOLOGY, style.SCHEMES, style.METHODS, style.FILLS, style.LABELS,
                         settings.HUES, settings.NODATA, settings.PAPER) for k in d.values()}
    keys |= {v[0] for v in place.MARKER_COLOURS.values()}
    keys |= {f"settings.{name}" for name, _ in settings.FIELDS}
    keys |= {f"chooser.{k}" for k in ("admin", "point", "box", "thematic")} | {f"chooser.{k}.text" for k in ("admin", "point", "box", "thematic")}
    keys |= {f"coord.{m}.{axis}" for m in ("empty", "direction", "degrees", "both", "range") for axis in ("lat", "lon")}
    keys |= {f"hemisphere.{k}" for k in "nsew"} | {f"button.{k}" for k in ("ok", "cancel", "apply", "insert")}
    keys |= {f"location.help.{k}" for k in ("lat", "lon", "point_label", "title", "markers", "note")}
    keys |= {f"settings.help.{k}" for k in ("limits", "middle", "title", "divide")}
    keys |= {f"location.{k}" for k in ("lat", "lon", "point_label", "west", "south", "east", "north", "around", "title", "background",
                                        "scalebar", "north_arrow", "grid", "names")}
    keys |= {"extension.name", "extension.description", "menu.insert", "menu.settings", "toolbar.insert", "toolbar.settings"}
    return keys


def test_no_function_hides_t_behind_a_variable():
    """A local variable named t makes every t("...") in that function call it instead: 'pyuno' object is not callable."""
    import ast
    found = []
    for path in CODE:
        for fn in ast.walk(ast.parse(path.read_text("utf8"))):
            if not isinstance(fn, (ast.FunctionDef, ast.Lambda)):
                continue
            binds, calls, stack = [], False, list(ast.iter_child_nodes(fn))
            while stack:  # this function only, not functions or comprehensions inside it
                n = stack.pop()
                if isinstance(n, (ast.FunctionDef, ast.Lambda, ast.ClassDef, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
                    continue
                if (isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store) and n.id == "t") or (isinstance(n, ast.arg) and n.arg == "t"):
                    binds.append(n.lineno)
                calls |= isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "t"
                stack.extend(ast.iter_child_nodes(n))
            if binds and calls:
                found.append(f"{path.name}:{binds}")
    assert not found


def test_every_text_the_code_uses_is_in_english():
    missing = sorted(k for k in used_keys() if k not in ENGLISH)
    assert not missing


def test_english_has_no_texts_the_code_never_uses():
    text = "\n".join(p.read_text("utf8") for p in CODE)
    quoted = set(re.findall(r"""["']([a-z_]+\.[a-z_.]+)["']""", text))  # also keys kept in tables, such as ROWS
    unused = sorted(set(ENGLISH) - used_keys() - quoted)
    assert not unused


@pytest.mark.parametrize("code", [c for c in i18n.available() if c != "en"])
def test_translations_keep_the_names_in_braces(code):
    texts = i18n.load(code)
    assert not [k for k in texts if k not in ENGLISH], "texts that en.md does not have"
    assert not [k for k in texts if i18n.fields(texts[k]) != i18n.fields(ENGLISH[k])]


def test_indonesian_is_complete():
    assert set(i18n.load("id")) == set(ENGLISH) and all(i18n.load("id").values())


def test_choose_follows_libreoffice_and_falls_back_to_english():
    assert i18n.available()["id"] == "Bahasa Indonesia"
    assert i18n.choose("id") == "id" and i18n.choose("id-ID") == "id" and i18n.choose("id_ID") == "id"
    assert i18n.choose("en-US") == "en" and i18n.choose("fr") == "en" and i18n.choose("") == "en"


def test_texts_in_indonesian_with_english_for_anything_missing():
    i18n.use("id")
    assert i18n.t("legend.up_to", a="10") == "sampai 10" and i18n.t("button.cancel") == "Batal"
    assert i18n.t("no.such.key") == "no.such.key"
    i18n._cache["id"] = {**i18n.load("id"), "legend.range": "{a} sampai {c}"}  # a broken name: English is used
    try:
        assert i18n.t("legend.range", a="1", b="2") == "1 to 2"
    finally:
        del i18n._cache["id"]
    i18n.use("xx")
    assert i18n.language() == "en"


def test_the_environment_variable_overrides_libreoffice(monkeypatch):
    monkeypatch.setenv(i18n.OVERRIDE, "id")
    i18n.follow_office(None)  # LibreOffice is not asked at all
    assert i18n.language() == "id"
    monkeypatch.delenv(i18n.OVERRIDE)
    i18n.follow_office(None)  # without LibreOffice to ask: English
    assert i18n.language() == "en"


def test_indonesian_direction_letters():
    i18n.use("id")
    assert place.parse_coord("6 12 LS", "lat") == pytest.approx(-6.2)
    assert place.parse_coord("106.8 BT", "lon") == pytest.approx(106.8)
    assert place.parse_coord("6.2 S", "lat") == pytest.approx(-6.2)  # English letters keep working
    assert place.degrees(-6.2, "lat", 0.1) == "6°12'LS" and place.degrees(106, "lon") == "106°BT"
    with pytest.raises(ValueError, match="bukan arah untuk lintang"):
        place.parse_coord("6 BT", "lat")
    assert style.labels([10, 20]) == ["sampai 10", "10 sampai 20", "di atas 20"]
    i18n.use("en")
    assert place.degrees(-6.2, "lat", 0.1) == "6°12'S" and style.labels([10]) == ["up to 10", "over 10"]
