"""More geodesy on the WGS84 ellipsoid: any Transverse Mercator grid, Earth-centred coordinates, points along a
geodesic, distance across a track, the nearest of a set of points, the centre of a set of points, bounding boxes.

Geodesics are GeographicLib's (Karney 2013). Transverse Mercator is the Krüger series of geodesy.py (Karney 2011).
"""

import math

from geographiclib.geodesic import Geodesic

from geofunctions.coords import GeoError
from geofunctions.geodesy import A, E2, WGS84, _truthy, _vertices, _wrap180, lat_of, lon_of, number_of, tm_forward, \
    tm_inverse

_STD = Geodesic.STANDARD


# Transverse Mercator with any parameters --------------------------------------------------------------------------------

def _tm_params(lon0, k0, fe, fn, lat0):
    c = lon_of(lon0, "central meridian")
    k = 1.0 if k0 is None else number_of(k0, "scale factor")
    if not 0.5 < k <= 1.5:
        raise GeoError("range", "The scale factor k0 is near 1 (0.9996 in UTM)")
    e0 = 0.0 if fe is None else number_of(fe, "false easting")
    n0 = 0.0 if fn is None else number_of(fn, "false northing")
    y0 = 0.0 if lat0 is None else lat_of(lat0, "latitude of origin")
    return c, k, e0, n0, tm_forward(y0, c, c, k)[1]


def tm(lat, lon, lon0, k0=None, fe=None, fn=None, lat0=None):
    """(easting, northing) on a Transverse Mercator grid: central meridian lon0, scale k0 (default 1) on it, false
    easting and northing (default 0), latitude of origin lat0 (default the equator)."""
    y, x = lat_of(lat), lon_of(lon)
    c, k, e0, n0, m0 = _tm_params(lon0, k0, fe, fn, lat0)
    if abs(_wrap180(x - c)) > 60:
        raise GeoError("range", "More than 60° from the central meridian: not computed (choose a nearer one)")
    e, n = tm_forward(y, x, c, k)
    return e + e0, n - m0 + n0


def from_tm(easting, northing, lon0, k0=None, fe=None, fn=None, lat0=None):
    """(lat, lon) from easting and northing on a Transverse Mercator grid, the reverse of tm()."""
    c, k, e0, n0, m0 = _tm_params(lon0, k0, fe, fn, lat0)
    return tm_inverse(number_of(easting, "easting") - e0, number_of(northing, "northing") - n0 + m0, c, k)


# Earth-centred, Earth-fixed --------------------------------------------------------------------------------------------

def ecef(lat, lon, h=None):
    """(X, Y, Z) in metres from the centre of the WGS84 ellipsoid: Z to the north pole, X to longitude 0."""
    y, x = math.radians(lat_of(lat)), math.radians(lon_of(lon))
    hh = 0.0 if h is None else number_of(h, "height")
    n = A / math.sqrt(1 - E2 * math.sin(y) ** 2)
    return ((n + hh) * math.cos(y) * math.cos(x), (n + hh) * math.cos(y) * math.sin(x),
            (n * (1 - E2) + hh) * math.sin(y))


def from_ecef(X, Y, Z):
    """(lat, lon, height above the ellipsoid) from Earth-centred X, Y, Z in metres."""
    x, y, z = number_of(X, "X"), number_of(Y, "Y"), number_of(Z, "Z")
    p = math.hypot(x, y)
    if p == 0 and z == 0:
        raise GeoError("range", "The centre of the Earth has no latitude")
    lon = math.degrees(math.atan2(y, x)) if p > 0 else 0.0
    phi = math.atan2(z, p * (1 - E2))
    for _ in range(10):
        s = math.sin(phi)
        n = A / math.sqrt(1 - E2 * s * s)
        nxt = math.atan2(z + E2 * n * s, p)
        if abs(nxt - phi) < 1e-15:
            phi = nxt
            break
        phi = nxt
    s, c = math.sin(phi), math.cos(phi)
    h = p * c + z * s - A * math.sqrt(1 - E2 * s * s)
    return math.degrees(phi), lon, h


# Along and across a geodesic -------------------------------------------------------------------------------------------

def along(lat1, lon1, lat2, lon2, fraction=None):
    """(lat, lon) of the point a fraction of the way along the geodesic from point 1 to point 2 (0.5, the midpoint,
    by default). Fractions below 0 or above 1 go on past the ends."""
    y1, x1, y2, x2 = lat_of(lat1), lon_of(lon1), lat_of(lat2), lon_of(lon2)
    f = 0.5 if fraction is None else number_of(fraction, "fraction")
    line = WGS84.InverseLine(y1, x1, y2, x2)
    g = line.Position(f * line.s13, Geodesic.LATITUDE | Geodesic.LONGITUDE)
    return g["lat2"], _wrap180(g["lon2"])


def cross_track(lat, lon, lat1, lon1, lat2, lon2, segment=None):
    """Distance in metres from a point to the geodesic through points 1 and 2: positive when the point is to the
    right of the way from 1 to 2, negative to the left. With segment TRUE (the default), only the part between
    the two points counts, so beyond an end the distance is to that end."""
    y, x = lat_of(lat), lon_of(lon)
    y1, x1, y2, x2 = lat_of(lat1), lon_of(lon1), lat_of(lat2), lon_of(lon2)
    line = WGS84.InverseLine(y1, x1, y2, x2, _STD | Geodesic.DISTANCE_IN)
    if line.s13 == 0:
        raise GeoError("same", "The two points are the same: no line through them")
    s, side, d = 0.0, 1.0, 0.0
    for _ in range(100):  # step to the foot of the perpendicular: s moves by d cos(angle between the two directions)
        p = line.Position(s, _STD)
        g = WGS84.Inverse(p["lat2"], p["lon2"], y, x)
        d = g["s12"]
        if d == 0:
            return 0.0
        angle = math.radians(g["azi1"] - p["azi2"])
        side = 1.0 if math.sin(angle) >= 0 else -1.0
        step = d * math.cos(angle)
        s += step
        if abs(step) < 1e-6:
            break
    if (segment is None or _truthy(segment)) and not 0 <= s <= line.s13:
        end = (y1, x1) if s < 0 else (y2, x2)
        d = WGS84.Inverse(end[0], end[1], y, x, Geodesic.DISTANCE)["s12"]
    else:
        p = line.Position(s, _STD)
        d = WGS84.Inverse(p["lat2"], p["lon2"], y, x, Geodesic.DISTANCE)["s12"]
    return side * d


# Sets of points ---------------------------------------------------------------------------------------------------------

def nearest(lat, lon, pts):
    """(position from 1, distance in metres) of the nearest of pts ([(lat, lon)] from _vertices) to a point. The
    first one wins a tie."""
    y, x = lat_of(lat), lon_of(lon)
    if not pts:
        raise GeoError("points", "There are no points to search")
    best = None
    for i, (py, px) in enumerate(pts, start=1):
        d = WGS84.Inverse(y, x, py, px, Geodesic.DISTANCE)["s12"]
        if best is None or d < best[1]:
            best = (i, d)
    return float(best[0]), best[1]


def points(lats, lons):
    """[(lat, lon)] of two ranges, skipping rows where both cells are empty."""
    return _vertices(lats, lons)


def centroid(lats, lons, weights=None):
    """(lat, lon) of the centre of a set of points: the mean of their Earth-centred positions (weighted if weights
    are given), taken back to the surface. The centre of points, not of the area of a polygon."""
    pts = _vertices(lats, lons)
    if not pts:
        raise GeoError("points", "There are no points")
    if weights is None:
        w = [1.0] * len(pts)
    else:
        if len(weights) != len(lats):
            raise GeoError("size", "The weights and the points have different sizes")
        w = [number_of(v, "weight") for (a, b), v in zip(zip(lats, lons), weights)
             if not (_blank(a) and _blank(b))]
        if any(v < 0 for v in w) or sum(w) <= 0:
            raise GeoError("range", "The weights must be 0 or more, and not all 0")
    sx = sy = sz = 0.0
    for (py, px), wi in zip(pts, w):
        X, Y, Z = ecef(py, px)
        sx, sy, sz = sx + wi * X, sy + wi * Y, sz + wi * Z
    total = sum(w)
    if math.sqrt(sx * sx + sy * sy + sz * sz) / total < 1e-6 * A:
        raise GeoError("range", "The points are spread around the Earth: they have no centre")
    lat, lon, _ = from_ecef(sx / total, sy / total, sz / total)
    return lat, lon


def _blank(v):
    return v is None or (isinstance(v, str) and not v.strip())


def in_bbox(lat, lon, south, west, north, east):
    """TRUE when the point is inside a latitude/longitude box, edges included. A box whose west is greater than its
    east crosses the 180° meridian (RFC 7946 section 5.2)."""
    y, x = lat_of(lat), lon_of(lon)
    s, n = lat_of(south, "south"), lat_of(north, "north")
    w, e = lon_of(west, "west"), lon_of(east, "east")
    if s > n:
        raise GeoError("order", "The south edge is north of the north edge")
    if not s <= y <= n:
        return False
    if e - w >= 360:  # all the way round, as west -180, east 180
        return True
    return (x - w) % 360 <= (e - w) % 360  # eastward from the west edge, no further than the east edge
