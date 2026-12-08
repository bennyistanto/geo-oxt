"""Read coordinates typed as text, and check latitude/longitude pairs.

Plain Python, no UNO imports, so it can be tested without LibreOffice.

parse("6°12'30\" S")          -> -6.208333...
parse("S 6 12 30")            -> -6.208333...
parse("6,2083 LS")            -> -6.2083     (decimal comma, Indonesian LS = south)
parse("-6.2, 106.8", "lon")   -> 106.8       (a pair: say which one you want)
check(-6.2, 106.8)            -> "ok"
check(106.8, -6.2)            -> "swapped"
"""

import math
import re

# What check() returns. These are stable: formulas compare against them.
OK = "ok"
EMPTY = "empty"
UNREADABLE = "unreadable"
ZERO = "zero"
SWAPPED = "swapped"
LAT_RANGE = "lat range"
LON_RANGE = "lon range"
LON_360 = "lon 0-360"
SAME = "same"


class GeoError(ValueError):
    """Text that cannot be read as a coordinate. `code` is stable, the message is English."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


# Hemisphere words: English letters and words, and the Indonesian forms
# (LU/LS = lintang utara/selatan, BT/BB = bujur timur/barat).
_HEMISPHERES = {
    "n": ("lat", 1), "north": ("lat", 1), "utara": ("lat", 1), "lu": ("lat", 1),
    "s": ("lat", -1), "south": ("lat", -1), "selatan": ("lat", -1), "ls": ("lat", -1),
    "e": ("lon", 1), "east": ("lon", 1), "timur": ("lon", 1), "bt": ("lon", 1),
    "w": ("lon", -1), "west": ("lon", -1), "barat": ("lon", -1), "bb": ("lon", -1),
}

_AXES = {
    "lat": "lat", "latitude": "lat", "y": "lat", "lintang": "lat",
    "lon": "lon", "lng": "lon", "long": "lon", "longitude": "lon", "x": "lon", "bujur": "lon",
}

# Characters people use for degrees, minutes and seconds, mapped to ° ' "
_SAME = str.maketrans({
    "º": "°", "˚": "°",
    "′": "'", "’": "'", "‘": "'", "`": "'", "´": "'", "ʹ": "'",
    "″": '"', "”": '"', "“": '"', "ʺ": '"',
    "−": "-", "–": "-",
    " ": " ", " ": " ", " ": " ",
})

_WORDS = "|".join(sorted(_HEMISPHERES, key=len, reverse=True))
_TOKEN = re.compile(
    r"(?P<num>[+-]?\d+(?:[.,]\d+)?)"
    r"|(?P<unit>[°'\"])"
    r"|(?P<colon>:)"
    rf"|(?<![A-Za-z])(?P<hem>{_WORDS})(?![A-Za-z])"
    r"|(?P<sep>[;,/|])"
    r"|(?P<space>\s+)",
    re.IGNORECASE,
)
_UNITS = {"°": 0, "'": 1, '"': 2}
_NAMES = ("degrees", "minutes", "seconds")


def _tokens(text):
    text = text.translate(_SAME).replace("''", '"').strip()
    pos = 0
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m:
            raise GeoError("char", f"Cannot read {text[pos]!r} in {text!r}")
        pos = m.end()
        if m.lastgroup != "space":
            yield m.lastgroup, m.group()


class _Coord:
    def __init__(self):
        self.parts = []      # [number text, unit index or None]
        self.hem = None      # (axis, sign)
        self.closed = False  # a hemisphere letter or separator ended it
        self.colon = False   # the last part was followed by ':'

    def full(self):
        """No further part can belong to this coordinate."""
        if self.closed:
            return True
        if not self.parts or self.colon:
            return False
        last, unit = self.parts[-1]
        return re.search(r"[.,]", last) is not None or unit == 2 or len(self.parts) == 3


def _group(text):
    """Split text into coordinates, each a list of number parts with an optional hemisphere."""
    coords, cur = [], None
    toks = list(_tokens(text))
    for i, (kind, value) in enumerate(toks):
        if kind == "num":
            unit = _UNITS[toks[i + 1][1]] if i + 1 < len(toks) and toks[i + 1][0] == "unit" else None
            if cur is not None and cur.parts and not cur.closed and unit is not None:
                before = cur.parts[-1][1]
                if before is not None and unit > before:  # continues the same coordinate
                    if value[0] in "+-":
                        raise GeoError("sign", f"Only the degrees can have a sign, in {text!r}")
                    if re.search(r"[.,]", cur.parts[-1][0]):
                        raise GeoError("fraction", f"Only the last number can have decimals, in {text!r}")
            start = cur is None or (cur.parts and (cur.full() or value[0] in "+-"))
            if cur is not None and cur.parts and not start and unit is not None:
                last = [u for _, u in cur.parts if u is not None]
                start = bool(last) and unit <= last[-1]
            if start and cur is not None and cur.parts and not cur.closed:
                plain = all(u is None for _, u in cur.parts) and len(cur.parts) == 3
                if plain and not re.search(r"[.,]", cur.parts[-1][0]):
                    raise GeoError("ambiguous", f"Cannot tell where one coordinate ends in {text!r}: put ; between them")
            if start and (cur is None or cur.parts):
                cur = _Coord()
                coords.append(cur)
            cur.parts.append([value, None])
            cur.colon = False
        elif kind == "unit":
            if cur is None or not cur.parts or cur.parts[-1][1] is not None or cur.closed:
                raise GeoError("unit", f"{value} has no number before it in {text!r}")
            cur.parts[-1][1] = _UNITS[value]
        elif kind == "colon":
            if cur is None or not cur.parts or cur.closed:
                raise GeoError("colon", f": has no number before it in {text!r}")
            cur.colon = True
        elif kind == "hem":
            hem = _HEMISPHERES[value.lower()]
            if cur is not None and cur.parts and cur.hem is None and not cur.closed:
                cur.hem, cur.closed = hem, True  # written after the number
            elif cur is not None and not cur.parts:
                raise GeoError("hemisphere", f"Two hemisphere letters in a row in {text!r}")
            else:
                cur = _Coord()  # written before the number
                cur.hem = hem
                coords.append(cur)
        else:  # separator
            if cur is None or not cur.parts:
                raise GeoError("separator", f"{value} has no coordinate before it in {text!r}")
            cur.closed = True
    if cur is not None and (not cur.parts or cur.colon):
        raise GeoError("incomplete", f"{text!r} ends before the number")
    return coords


def _value(coord, text):
    """Degrees, minutes and seconds of one coordinate as signed decimal degrees, and its axis."""
    units, prev = [], -1
    for number, unit in coord.parts:
        unit = prev + 1 if unit is None else unit
        if unit <= prev:
            raise GeoError("order", f"Degrees, minutes and seconds are out of order in {text!r}")
        if unit > 2:
            raise GeoError("parts", f"Too many numbers in {text!r}")
        units.append(unit)
        prev = unit
    sign, total = 1, 0.0
    for k, ((number, _), unit) in enumerate(zip(coord.parts, units)):
        if number[0] in "+-":
            if k:
                raise GeoError("sign", f"Only the degrees can have a sign, in {text!r}")
            sign = -1 if number[0] == "-" else 1
            number = number[1:]
        if k < len(coord.parts) - 1 and re.search(r"[.,]", number):
            raise GeoError("fraction", f"Only the last number can have decimals, in {text!r}")
        x = float(number.replace(",", "."))
        if unit and x >= 60:
            raise GeoError("sixty", f"{_NAMES[unit].capitalize()} must be below 60, in {text!r}")
        total += x / 60 ** unit
    axis = None
    if coord.hem is not None:
        axis, hem_sign = coord.hem
        if coord.parts[0][0][0] == "-":
            raise GeoError("sign", f"Both a minus sign and a hemisphere letter in {text!r}")
        sign = hem_sign
        if total > (90 if axis == "lat" else 180):
            raise GeoError("range", f"{total:g} is too large for a {'latitude' if axis == 'lat' else 'longitude'}, in {text!r}")
    return sign * total, axis


def read(text):
    """All coordinates in a text, as (decimal degrees, "lat" | "lon" | None) pairs."""
    if not isinstance(text, str) or not text.strip():
        raise GeoError("empty", "Nothing to read")
    return [_value(c, text) for c in _group(text)]


def axis_of(which):
    """'lat', 'lon' or None, from what a user may type: lat, latitude, y, lintang, lon, x, bujur..."""
    if which is None or (isinstance(which, str) and not which.strip()):
        return None
    key = str(which).strip().lower()
    if key not in _AXES:
        raise GeoError("which", f"{which!r} is not lat or lon")
    return _AXES[key]


def parse(text, which=None):
    """One coordinate in decimal degrees, from text such as 6°12'30"S, S 6 12 30, -6.2083 or 6,2083 LS.

    `which` is "lat" or "lon". It is needed when the text holds a pair, such as "-6.2, 106.8", and
    checked against the hemisphere letter when there is one. A pair without letters is read as
    latitude first, longitude second. Numbers are returned unchanged.
    """
    if isinstance(text, (int, float)) and not isinstance(text, bool):
        return float(text)
    want = axis_of(which)
    coords = read(text)
    if len(coords) == 1:
        value, axis = coords[0]
        if want and axis and axis != want:
            raise GeoError("axis", f"{text!r} is a {_word(axis)}, not a {_word(want)}")
        return value
    if len(coords) > 2:
        raise GeoError("many", f"{len(coords)} coordinates in {text!r}, expected one or two")
    if want is None:
        raise GeoError("pair", f"{text!r} holds two coordinates: say lat or lon")
    (a, ax_a), (b, ax_b) = coords
    if ax_a and ax_b and ax_a == ax_b:
        raise GeoError("axis", f"Both coordinates in {text!r} are {_word(ax_a)}s")
    if ax_a is None:
        ax_a = "lon" if ax_b == "lat" else "lat"
    return a if ax_a == want else b


def _word(axis):
    return "latitude" if axis == "lat" else "longitude"


_STYLES = {"dms": 2, "dm": 1, "d": 0, "dd": 0}
_DECIMALS = {2: 1, 1: 3, 0: 5}
_LETTERS = {
    "en": {("lat", 1): "N", ("lat", -1): "S", ("lon", 1): "E", ("lon", -1): "W"},
    "id": {("lat", 1): "LU", ("lat", -1): "LS", ("lon", 1): "BT", ("lon", -1): "BB"},
}


def format_coord(value, which, style=None, decimals=None, letters=None):
    """Decimal degrees as text with a hemisphere letter, such as 6°12'30.0"S, which parse() reads back.

    style: dms (degrees, minutes, seconds; the default), dm (degrees, decimal minutes) or d (decimal degrees).
    decimals: on the last number; 1 for dms, 3 for dm, 5 for d when left out.
    letters: en (N S E W, the default) or id (LU LS BT BB).
    """
    axis = axis_of(which)
    if axis is None:
        raise GeoError("which", "Say lat or lon, for the hemisphere letter")
    x = parse(value, axis) if isinstance(value, str) else _number(value)
    if x is None:
        raise GeoError("empty", "Nothing to format")
    if isinstance(x, tuple):
        x = x[0]
    if abs(x) > (90 if axis == "lat" else 180):
        raise GeoError("range", f"{x:g} is too large for a {_word(axis)}")
    key = "dms" if style is None or (isinstance(style, str) and not style.strip()) else str(style).strip().lower()
    if key not in _STYLES:
        raise GeoError("style", f"{style!r} is not dms, dm or d")
    level = _STYLES[key]
    if decimals is None or (isinstance(decimals, str) and not decimals.strip()):
        nd = _DECIMALS[level]
    else:
        nd = float(decimals)
        if nd != int(nd) or not 0 <= nd <= 10:
            raise GeoError("decimals", "The decimals must be a whole number from 0 to 10")
        nd = int(nd)
    lang = "en" if letters is None or (isinstance(letters, str) and not letters.strip()) else str(letters).strip().lower()
    if lang not in _LETTERS:
        raise GeoError("letters", f"{letters!r} is not en or id")
    # Round once, in units of the last number, so that 59.99" never shows as 60.0"
    unit = 60 ** level
    total = round(abs(x) * unit * 10 ** nd)
    sign = 1 if x > 0 or total == 0 else -1
    last, whole = total % (unit * 10 ** nd), total // (unit * 10 ** nd)
    parts = [f"{whole}°"]
    if level == 0:
        parts = [f"{total / 10 ** nd:.{nd}f}°"]
    elif level == 1:
        parts.append(f"{last / 10 ** nd:.{nd}f}'")
    else:
        minutes, seconds = divmod(last, 60 * 10 ** nd)
        parts.append(f"{minutes}'")
        parts.append(f"{seconds / 10 ** nd:.{nd}f}\"")
    return "".join(parts) + _LETTERS[lang][(axis, sign)]


def _number(x):
    """(decimal degrees, axis from a hemisphere letter or None), None when empty.

    Raises GeoError when x cannot be one coordinate."""
    if x is None or (isinstance(x, str) and not x.strip()):
        return None
    if isinstance(x, bool):
        raise GeoError("type", "TRUE/FALSE is not a coordinate")
    if isinstance(x, str):
        coords = read(x)
        if len(coords) != 1:
            raise GeoError("many", f"{x!r} is not one coordinate")
        value, axis = coords[0]
    else:
        value, axis = float(x), None
    if not math.isfinite(value):
        raise GeoError("finite", "Not a finite number")
    return value, axis


def check(lat, lon):
    """The first problem found with a latitude/longitude pair, or "ok".

    empty       one of them is missing
    unreadable  text that parse() cannot read
    zero        one or both are exactly 0: a placeholder for "no position", or an empty cell, which Calc passes
                to a function as 0
    swapped     latitude beyond 90 but would fit as a longitude, and the longitude fits as a latitude;
                or texts whose hemisphere letters say the latitude is east/west and the longitude north/south
    lat range   latitude beyond -90 to 90
    lon 0-360   longitude between 180 and 360: written 0 to 360, subtract 360 to use it
    lon range   longitude beyond -180 to 180 (or 360)
    same        latitude and longitude are equal, as when one column was pasted twice

    A text whose letter puts it on the wrong axis, without the other one doing the same, is unreadable.
    """
    try:
        a, b = _number(lat), _number(lon)
    except (GeoError, TypeError, ValueError):
        return UNREADABLE
    if a is None or b is None:
        return EMPTY
    (y, ay), (x, ax) = a, b
    if ay == "lon" and ax == "lat":
        return SWAPPED
    if ay == "lon" or ax == "lat":
        return UNREADABLE
    if y == 0 or x == 0:
        return ZERO
    if abs(y) > 90:
        return SWAPPED if abs(y) <= 180 and abs(x) <= 90 else LAT_RANGE
    if 180 < x <= 360:
        return LON_360
    if abs(x) > 180:
        return LON_RANGE
    if y == x:
        return SAME
    return OK
