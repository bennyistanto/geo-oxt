import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "pythonpath"))
from geofunctions import coords  # noqa: E402
from geofunctions.coords import GeoError, check, parse  # noqa: E402

JAKARTA_LAT = -(6 + 12 / 60 + 30 / 3600)  # 6°12'30" S
JAKARTA_LON = 106 + 49 / 60              # 106°49' E


@pytest.mark.parametrize("text, expected", [
    ("-6.2083", -6.2083),
    ("6,2083", 6.2083),           # decimal comma
    ("  106.8 ", 106.8),
    ("+6.5", 6.5),
    ("0", 0.0),
    ("6°12'30\"S", JAKARTA_LAT),
    ("6° 12' 30\" S", JAKARTA_LAT),
    ("S 6°12'30\"", JAKARTA_LAT),
    ("6º12′30″S", JAKARTA_LAT),    # ordinal sign and primes
    ("6°12'30''S", JAKARTA_LAT),   # two single quotes for seconds
    ("6:12:30 S", JAKARTA_LAT),
    ("6 12 30 S", JAKARTA_LAT),
    ("-6 12 30", JAKARTA_LAT),
    ("6 12 30 S", JAKARTA_LAT),
    ("6 12.5 S", -(6 + 12.5 / 60)),
    ("6°12.5'S", -(6 + 12.5 / 60)),
    ("6°12'30.6\"S", -(6 + 12 / 60 + 30.6 / 3600)),
    ("6°12'30,6\"S", -(6 + 12 / 60 + 30.6 / 3600)),
    ("12'30\" S", -(12 / 60 + 30 / 3600)),   # no degrees: just south of the equator
    ("S6.2083", -6.2083),
    ("6.2083S", -6.2083),
    ("6.2083 s", -6.2083),
    ("6,2083 LS", -6.2083),       # lintang selatan
    ("6.2 LU", 6.2),              # lintang utara
    ("106°49' BT", JAKARTA_LON),  # bujur timur
    ("106°49' BB", -JAKARTA_LON), # bujur barat
    ("106 49 E", JAKARTA_LON),
    ("106°49'W", -JAKARTA_LON),
    ("6.2 South", -6.2),
    ("6.2 selatan", -6.2),
    ("106.8 Timur", 106.8),
    ("−6.2", -6.2),           # minus sign
])
def test_parse_one(text, expected):
    assert parse(text) == pytest.approx(expected, abs=1e-12)


@pytest.mark.parametrize("text", [
    "-6.2, 106.8",
    "-6.2,106.8",
    "-6.2;106.8",
    "-6.2 / 106.8",
    "-6.2 106.8",
    "-6,2; 106,8",
    "6°12'S 106°48'E",
    "6°12'S, 106°48'E",
    "106°48'E 6°12'S",            # letters decide, not the order
    "S 6 12 E 106 48",
    "6°12' S 106°48'",            # the second has no letter: it is the other axis
])
def test_parse_pair(text):
    assert parse(text, "lat") == pytest.approx(-6.2)
    assert parse(text, "lon") == pytest.approx(106.8)


def test_pair_without_letters_is_lat_then_lon():
    assert parse("10 20", "lat") == pytest.approx(10 + 20 / 60)  # one coordinate: degrees and minutes
    assert parse("10.5 20.5", "lat") == 10.5
    assert parse("10.5 20.5", "lon") == 20.5
    assert parse("6°12' 106°48'", "lon") == pytest.approx(106.8)  # units restart, so a new coordinate


@pytest.mark.parametrize("which, axis", [
    ("lat", "lat"), ("Latitude", "lat"), ("y", "lat"), ("lintang", "lat"),
    ("lon", "lon"), ("LNG", "lon"), ("long", "lon"), ("x", "lon"), ("Bujur", "lon"),
    (None, None), ("", None), (" ", None),
])
def test_axis_names(which, axis):
    assert coords.axis_of(which) == axis


def test_numbers_pass_through():
    assert parse(5) == 5.0
    assert parse(-6.25, "lat") == -6.25


@pytest.mark.parametrize("text, which, code", [
    ("", None, "empty"),
    ("   ", None, "empty"),
    (True, None, "empty"),
    ("abc", None, "char"),
    ("6#12", None, "char"),
    ("6°61'S", None, "sixty"),
    ("6°12'60\"S", None, "sixty"),
    ("6.5°12'", None, "fraction"),
    ("6 -12", "lon", None),        # read as a pair: not an error
    ("6°-12'", None, "sign"),
    ("-6 S", None, "sign"),
    ("95 N", None, "range"),
    ("185 E", None, "range"),
    ("6 12 30 106 49 0", "lat", "ambiguous"),
    ("6 12 106 49", "lat", "ambiguous"),
    ("'12", None, "unit"),
    ("6°°", None, "unit"),
    ("S", None, "incomplete"),
    ("6:", None, "incomplete"),
    ("6 S N", None, "incomplete"),
    ("S N 6", None, "hemisphere"),
    (";6", None, "separator"),
    ("6 S", "lon", "axis"),
    ("6 S 7 N", "lat", "axis"),
    ("-6.2, 106.8", None, "pair"),
    ("1, 2, 3", "lat", "many"),
    ("6", "z", "which"),
])
def test_parse_errors(text, which, code):
    if code is None:
        parse(text, which)
        return
    with pytest.raises(GeoError) as err:
        parse(text, which)
    assert err.value.code == code


def test_errors_are_value_errors():
    with pytest.raises(ValueError):
        parse("abc")


@pytest.mark.parametrize("lat, lon, result", [
    (-6.2, 106.8, "ok"),
    (-90, 180, "ok"),
    (90, -180, "ok"),
    ("6°12'30\"S", "106°49'E", "ok"),
    ("-6,2", "106,8", "ok"),
    (None, 106.8, "empty"),
    (-6.2, "", "empty"),
    ("  ", None, "empty"),
    ("abc", 106.8, "unreadable"),
    (True, 106.8, "unreadable"),
    (math.nan, 106.8, "unreadable"),
    (-6.2, math.inf, "unreadable"),
    ("-6.2, 106.8", 106.8, "unreadable"),  # a pair in one cell
    ("6 E", 106.8, "unreadable"),          # a longitude in the latitude column
    (0, 0, "zero"),
    ("0", "0.0", "zero"),
    (0, 106.8, "zero"),
    (-6.2, 0.0, "zero"),
    (106.8, -6.2, "swapped"),
    (-106.8, 89.9, "swapped"),
    ("106°49'E", "6°12'S", "swapped"),     # the letters say so, even though the values fit
    (95, 120, "lat range"),
    (200, 10, "lat range"),
    (-6.2, 250, "lon 0-360"),
    (-6.2, 360, "lon 0-360"),
    (-6.2, 400, "lon range"),
    (-6.2, -200, "lon range"),
    (12.5, 12.5, "same"),
])
def test_check(lat, lon, result):
    assert check(lat, lon) == result


def test_many_written_forms():
    """Random positions written in each form read back to the same value."""
    import random
    rnd = random.Random(7)
    forms = [
        lambda d, m, s, h: f"{d}°{m}'{s}\"{h}",
        lambda d, m, s, h: f"{h} {d}° {m}′ {s}″",
        lambda d, m, s, h: f"{d}:{m}:{s} {h}",
        lambda d, m, s, h: f"{d} {m} {s}{h}",
        lambda d, m, s, h: f"{d}º{m}'{s}''{h}",
    ]
    for _ in range(500):
        axis = rnd.choice(("lat", "lon"))
        d = rnd.randint(0, 89 if axis == "lat" else 179)
        m, s = rnd.randint(0, 59), round(rnd.uniform(0, 59.99), 2)
        h = rnd.choice(("N", "S", "LU", "LS") if axis == "lat" else ("E", "W", "BT", "BB"))
        want = (d + m / 60 + s / 3600) * (-1 if h in ("S", "LS", "W", "BB") else 1)
        for form in forms:
            text = form(d, m, s, h)
            assert parse(text, axis) == pytest.approx(want, abs=1e-12), text
            assert parse(text.replace(".", ","), axis) == pytest.approx(want, abs=1e-12), text
