import ast
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "pythonpath"))
from geofunctions import i18n  # noqa: E402

COMPONENT = (ROOT / "src" / "component.py").read_text(encoding="utf-8")


@pytest.mark.parametrize("language, country, code", [
    ("en", "US", "en"), ("id", "ID", "id"), ("id", "", "id"), ("ID", "", "id"), ("pt", "BR", "en"), ("", "", "en"),
])
def test_choose(language, country, code):
    assert i18n.choose(language, country) == code


def test_indonesian_help():
    assert i18n.text("id", "parse.description").startswith("Membaca koordinat")
    assert i18n.text("id", "check.lat") == "lintang"
    assert i18n.text("pt", "check.lat") == "lat"  # no Portuguese file: English


def test_every_language_has_every_text_the_component_asks_for():
    tree = ast.parse(COMPONENT)
    node = next(n.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "FUNCTIONS")
    functions = ast.literal_eval(node)  # {method: (shown name, key, (argument keys))}
    keys = []
    for _, key, args in functions.values():
        keys.append(f"{key}.description")
        for arg in args:
            keys += [f"{key}.{arg}", f"{key}.{arg}.description"]
    assert len(functions) == 72
    for code in ("en", "id"):
        texts = i18n.load(code)
        assert [k for k in keys if not texts.get(k)] == [], code


def test_argument_names_are_one_word():
    for code in ("en", "id"):
        texts = i18n.load(code)
        names = {k: v for k, v in texts.items() if k.count(".") == 1 and not k.endswith(".description")
                 and not k.startswith("extension.")}
        assert [k for k, v in names.items() if not v.replace("_", "").isalnum()] == [], code
