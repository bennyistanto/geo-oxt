"""Places as codes and texts: web map tiles, geohash, WKT and GeoJSON.

Sources:
- Tiles: OpenStreetMap wiki, "Slippy map tilenames" (https://wiki.openstreetmap.org/wiki/Slippy_map_tilenames).
- Geohash: the encoding as PostGIS implements it (ST_GeoHash, ST_Box2dFromGeoHash), checked against the examples in
  its documentation (https://postgis.net/docs/ST_GeoHash.html).
- WKT: OGC 06-103r4, Simple Feature Access part 1 (version 1.2.1), section 7.2 and table 6: x (longitude) then y.
- GeoJSON: RFC 7946, sections 3.1.1 (longitude, latitude), 3.1.6 (rings closed, exterior counterclockwise) and
  11.2 (6 decimals are about 10 cm).
"""

import math

from geofunctions.coords import GeoError
from geofunctions.geodesy import _vertices, _wrap180, lat_of, lon_of, number_of

MERCATOR_MAX_LAT = math.degrees(math.atan(math.sinh(math.pi)))  # 85.0511...: the edge of the square tile map
_B32 = "0123456789bcdefghjkmnpqrstuvwxyz"


def _whole(x, name, lo, hi):
    v = number_of(x, name)
    if v != int(v) or not lo <= v <= hi:
        raise GeoError("range", f"The {name} must be a whole number from {lo} to {hi}")
    return int(v)


# Web map tiles ---------------------------------------------------------------------------------------------------------

def tile(lat, lon, zoom):
    """(x, y) of the web map tile (OpenStreetMap and most online maps) holding a point at a zoom level."""
    y, x = lat_of(lat), _wrap180(lon_of(lon))
    z = _whole(zoom, "zoom", 0, 30)
    if abs(y) > MERCATOR_MAX_LAT:
        raise GeoError("valid", "Web map tiles end at 85.0511° north and south")
    n = 2 ** z
    tx = n * (x + 180) / 360
    ty = n * (1 - math.asinh(math.tan(math.radians(y))) / math.pi) / 2
    return float(min(int(tx), n - 1)), float(min(int(ty), n - 1))


def from_tile(x, y, zoom):
    """(lat, lon) of the north-west corner of tile x, y at a zoom level. x + 0.5, y + 0.5 give its centre."""
    z = _whole(zoom, "zoom", 0, 30)
    n = 2 ** z
    tx, ty = number_of(x, "tile x"), number_of(y, "tile y")
    if not 0 <= tx <= n or not 0 <= ty <= n:
        raise GeoError("range", f"At zoom {z} the tiles are 0 to {n - 1}")
    return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * ty / n)))), tx / n * 360 - 180


# Geohash ----------------------------------------------------------------------------------------------------------------

def geohash(lat, lon, length=None):
    """The geohash of a point: bits that halve longitude and latitude in turn, longitude first, five to a letter."""
    y, x = lat_of(lat), _wrap180(lon_of(lon))
    k = 12 if length is None else _whole(length, "length", 1, 20)
    lo = [-90.0, -180.0]
    hi = [90.0, 180.0]
    value = (y, x)
    out, bits, ch, even = [], 0, 0, True
    while len(out) < k:
        axis = 1 if even else 0
        mid = (lo[axis] + hi[axis]) / 2
        ch <<= 1
        if value[axis] >= mid:
            ch |= 1
            lo[axis] = mid
        else:
            hi[axis] = mid
        even = not even
        bits += 1
        if bits == 5:
            out.append(_B32[ch])
            bits, ch = 0, 0
    return "".join(out)


def geohash_box(code):
    """(south, west, north, east) of the cell of a geohash. A geohash of digits only may reach here as a number
    (a cell holding 12345): it is read as those digits, though a leading 0 is already lost by then."""
    if isinstance(code, (int, float)) and not isinstance(code, bool) and math.isfinite(code) and code == int(code) \
            and code >= 0:
        code = str(int(code))
    if code is None or not isinstance(code, str) or not code.strip():
        raise GeoError("empty", "The geohash is empty")
    lo, hi, even = [-90.0, -180.0], [90.0, 180.0], True
    for c in code.strip().lower():
        v = _B32.find(c)
        if v < 0:
            raise GeoError("geohash", f"{c!r} is not a geohash letter (0-9 and b-z without i, l, o)")
        for shift in range(4, -1, -1):
            axis = 1 if even else 0
            mid = (lo[axis] + hi[axis]) / 2
            if (v >> shift) & 1:
                lo[axis] = mid
            else:
                hi[axis] = mid
            even = not even
    return lo[0], lo[1], hi[0], hi[1]


def from_geohash(code):
    """(lat, lon) of the centre of the cell of a geohash."""
    s, w, n, e = geohash_box(code)
    return (s + n) / 2, (w + e) / 2


# WKT and GeoJSON --------------------------------------------------------------------------------------------------------

_TYPES = {"point": "point", "titik": "point", "multipoint": "multipoint", "multititik": "multipoint",
          "linestring": "linestring", "line": "linestring", "garis": "linestring",
          "polygon": "polygon", "poligon": "polygon"}


def _num(v, decimals):
    t = f"{v:.{decimals}f}".rstrip("0").rstrip(".")
    return "0" if t in ("-0", "") else t


def _shape(lats, lons, kind, decimals):
    """(type, [(lon, lat)]) ready to write: a polygon closed and turned counterclockwise."""
    pts = [(x, y) for y, x in _vertices(lats, lons)]
    d = 6 if decimals is None else _whole(decimals, "decimals", 0, 15)
    if not pts:
        raise GeoError("points", "There are no points")
    if kind is None:
        t = "point" if len(pts) == 1 else "linestring"
    else:
        t = _TYPES.get(str(kind).strip().lower().replace(" ", ""))
        if t is None:
            raise GeoError("type", f"{kind!r} is not point, multipoint, linestring or polygon")
    if t == "point" and len(pts) != 1:
        raise GeoError("points", "A point is one pair of cells: use multipoint for several")
    if t == "linestring" and len(pts) < 2:
        raise GeoError("points", "A line needs 2 points or more")
    if t == "polygon":
        if pts[0] != pts[-1]:
            pts.append(pts[0])
        if len(pts) < 4:
            raise GeoError("points", "A polygon needs 3 corners or more")
        twice_area = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(pts, pts[1:]))
        if twice_area == 0:
            raise GeoError("points", "The polygon has no area")
        if twice_area < 0:
            pts.reverse()
    return t, [(_num(x, d), _num(y, d)) for x, y in pts]


def wkt(lats, lons, kind=None, decimals=None):
    """Well-known text of a point, several points, a line or a polygon, longitude before latitude."""
    t, pts = _shape(lats, lons, kind, decimals)
    xy = ", ".join(f"{x} {y}" for x, y in pts)
    if t == "point":
        return f"POINT ({xy})"
    if t == "multipoint":
        return "MULTIPOINT (" + ", ".join(f"({x} {y})" for x, y in pts) + ")"
    if t == "linestring":
        return f"LINESTRING ({xy})"
    return f"POLYGON (({xy}))"


def geojson(lats, lons, kind=None, decimals=None):
    """A GeoJSON geometry object (RFC 7946) of a point, several points, a line or a polygon."""
    t, pts = _shape(lats, lons, kind, decimals)
    xy = ",".join(f"[{x},{y}]" for x, y in pts)
    if t == "point":
        return '{"type":"Point","coordinates":' + xy + "}"
    if t == "multipoint":
        return '{"type":"MultiPoint","coordinates":[' + xy + "]}"
    if t == "linestring":
        return '{"type":"LineString","coordinates":[' + xy + "]}"
    return '{"type":"Polygon","coordinates":[[' + xy + "]]}"
