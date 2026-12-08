"""Distances, directions, areas and map grids on the WGS84 ellipsoid.

Plain Python, no UNO imports, so it can be tested without LibreOffice. Geodesics (distance, bearing, destination,
polygon area and track length) come from GeographicLib (Karney 2013, "Algorithms for geodesics", J. Geod. 87:43-55),
bundled in pythonpath/geographiclib. The Transverse Mercator for UTM is Krüger's series to sixth order in n, as given by
Karney 2011 ("Transverse Mercator with an accuracy of a few nanometers", J. Geod. 85:475-485). Every function takes
decimal degrees and metres, and raises coords.GeoError for input it cannot use.
"""

import math

from geographiclib.geodesic import Geodesic

from geofunctions.coords import GeoError, axis_of, parse

A = 6378137.0                      # WGS84 semi-major axis, m
F = 1 / 298.257223563              # WGS84 flattening
B = A * (1 - F)                    # semi-minor axis
E2 = F * (2 - F)                   # first eccentricity squared
E = math.sqrt(E2)
R_MEAN = (2 * A + B) / 3           # mean radius R1 (IUGG), for the spherical distance
WGS84 = Geodesic.WGS84

UTM_K0, UTM_FE, UTM_FN_SOUTH = 0.9996, 500000.0, 10000000.0


# Reading the arguments ---------------------------------------------------------------------------------------------------

def lat_of(value, name="latitude"):
    """A latitude in degrees, from a number or a text GEO_PARSE reads. Raises GeoError when empty or beyond 90."""
    if value is None or (isinstance(value, str) and not value.strip()):
        raise GeoError("empty", f"The {name} is empty")
    y = parse(value, "lat") if isinstance(value, str) else _finite(value, name)
    if abs(y) > 90:
        raise GeoError("range", f"The {name} {y} is beyond -90 to 90")
    return y


def lon_of(value, name="longitude"):
    """A longitude in degrees (any value; geodesics wrap it). Raises GeoError when empty."""
    if value is None or (isinstance(value, str) and not value.strip()):
        raise GeoError("empty", f"The {name} is empty")
    return parse(value, "lon") if isinstance(value, str) else _finite(value, name)


def number_of(value, name):
    """A plain number (metres, degrees of azimuth...). Texts are read with a decimal point or comma."""
    if value is None or (isinstance(value, str) and not value.strip()):
        raise GeoError("empty", f"The {name} is empty")
    if isinstance(value, str):
        try:
            value = float(value.strip().replace(",", "."))
        except ValueError:
            raise GeoError("number", f"The {name} {value!r} is not a number") from None
    return _finite(value, name)


def _finite(value, name):
    if isinstance(value, bool):
        raise GeoError("type", f"TRUE/FALSE is not a {name}")
    x = float(value)
    if not math.isfinite(x):
        raise GeoError("finite", f"The {name} is not a finite number")
    return x


def _wrap180(lon):
    x = math.remainder(lon, 360.0)
    return 180.0 if x == -180.0 else x


# Geodesics ---------------------------------------------------------------------------------------------------------------

def distance(lat1, lon1, lat2, lon2, method=None):
    """Metres between two points: along the WGS84 ellipsoid (default), or on a sphere of the mean radius when method
    is "sphere" (the haversine formula; up to about 0.6% different)."""
    y1, x1, y2, x2 = lat_of(lat1), lon_of(lon1), lat_of(lat2), lon_of(lon2)
    m = "" if method is None else str(method).strip().lower()
    if m in ("", "ellipsoid", "wgs84", "geodesic", "elipsoid"):
        return WGS84.Inverse(y1, x1, y2, x2, Geodesic.DISTANCE)["s12"]
    if m in ("sphere", "haversine", "bola"):
        p1, p2, dl = math.radians(y1), math.radians(y2), math.radians(x2 - x1)
        h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        return 2 * R_MEAN * math.asin(min(1.0, math.sqrt(h)))
    raise GeoError("method", f"{method!r} is not ellipsoid or sphere")


def bearing(lat1, lon1, lat2, lon2, final=None):
    """Azimuth of the geodesic from point 1 to point 2, degrees clockwise from north, 0 to 360: at the start, or at
    the end when final is TRUE. The same two points have no direction."""
    y1, x1, y2, x2 = lat_of(lat1), lon_of(lon1), lat_of(lat2), lon_of(lon2)
    g = WGS84.Inverse(y1, x1, y2, x2, Geodesic.DISTANCE | Geodesic.AZIMUTH)
    if g["s12"] == 0:
        raise GeoError("same", "The two points are the same: no direction")
    azi = g["azi2"] if _truthy(final) else g["azi1"]
    return azi % 360.0


def destination(lat, lon, azimuth, dist):
    """(lat, lon) reached by going dist metres from a point along the geodesic that starts at azimuth degrees."""
    y, x = lat_of(lat), lon_of(lon)
    g = WGS84.Direct(y, x, number_of(azimuth, "azimuth"), number_of(dist, "distance"),
                     Geodesic.LATITUDE | Geodesic.LONGITUDE)
    return g["lat2"], _wrap180(g["lon2"])


def _vertices(lats, lons):
    """[(lat, lon)] from two equal lists of cells; pairs where both cells are empty are skipped."""
    if len(lats) != len(lons):
        raise GeoError("size", "The latitudes and longitudes have different sizes")
    out = []
    for i, (a, b) in enumerate(zip(lats, lons), start=1):
        empty_a = a is None or (isinstance(a, str) and not a.strip())
        empty_b = b is None or (isinstance(b, str) and not b.strip())
        if empty_a and empty_b:
            continue
        if empty_a or empty_b:
            raise GeoError("empty", f"Point {i} has only one of latitude and longitude")
        out.append((lat_of(a), lon_of(b)))
    return out


def area(lats, lons):
    """Area in m² of the polygon through the points in order (closed automatically), on the WGS84 ellipsoid with
    geodesic edges. Either direction gives the same, positive, area."""
    pts = _vertices(lats, lons)
    if len(pts) < 3:
        raise GeoError("points", "A polygon needs at least 3 points")
    poly = WGS84.Polygon(False)
    for y, x in pts:
        poly.AddPoint(y, x)
    _, _, a = poly.Compute(False, True)
    return abs(a)


def length(lats, lons, cumulative=None):
    """Length in metres of the track through the points in order, along geodesics. With cumulative TRUE, a list:
    the distance travelled up to each point (0 at the first), in the places of the input, None for skipped cells."""
    if len(lats) != len(lons):
        raise GeoError("size", "The latitudes and longitudes have different sizes")
    run, prev, out = 0.0, None, []
    for i, (a, b) in enumerate(zip(lats, lons)):
        pts = _vertices([a], [b])
        if not pts:
            out.append(None)
            continue
        y, x = pts[0]
        if prev is not None:
            run += WGS84.Inverse(prev[0], prev[1], y, x, Geodesic.DISTANCE)["s12"]
        prev = (y, x)
        out.append(run)
    if prev is None:
        raise GeoError("points", "No points")
    return out if _truthy(cumulative) else run


# The ellipsoid ----------------------------------------------------------------------------------------------------------

def _q(phi):
    """b²/2 * this, times the longitude span in radians, is the area from the equator to latitude phi (radians)."""
    s = math.sin(phi)
    return s / (1 - E2 * s * s) + math.log((1 + E * s) / (1 - E * s)) / (2 * E)


def cell_area(lat, dlat, dlon=None):
    """Area in m² of the grid cell centred at lat that spans dlat degrees of latitude and dlon of longitude (dlon =
    dlat when left out), bounded by two parallels and two meridians, exact on the WGS84 ellipsoid."""
    y = lat_of(lat)
    h = number_of(dlat, "latitude span")
    w = h if dlon is None or (isinstance(dlon, str) and not dlon.strip()) else number_of(dlon, "longitude span")
    if h <= 0 or w <= 0 or w > 360:
        raise GeoError("span", "The spans must be above 0, and the longitude span at most 360")
    lo, hi = y - h / 2, y + h / 2
    if lo < -90 - 1e-9 or hi > 90 + 1e-9:
        raise GeoError("range", f"The cell reaches beyond the pole ({lo} to {hi})")
    lo, hi = max(lo, -90.0), min(hi, 90.0)
    return math.radians(w) * B * B / 2 * (_q(math.radians(hi)) - _q(math.radians(lo)))


def degree_length(lat, axis=None):
    """Metres in one degree at latitude lat: of latitude (along the meridian, the default) or of longitude (along the
    parallel), from the ellipsoid's radii of curvature there."""
    y = math.radians(lat_of(lat))
    w = 1 - E2 * math.sin(y) ** 2
    which = axis_of(axis) or "lat"
    if which == "lat":
        return math.pi / 180 * A * (1 - E2) / w ** 1.5
    return math.pi / 180 * A * math.cos(y) / math.sqrt(w)


# Transverse Mercator (UTM) -----------------------------------------------------------------------------------------------

_N = F / (2 - F)
_TM_A = A / (1 + _N) * (1 + _N ** 2 / 4 + _N ** 4 / 64 + _N ** 6 / 256)  # rectifying radius
_n = _N
_ALPHA = (  # Karney 2011, eq. (35)
    _n / 2 - 2 * _n**2 / 3 + 5 * _n**3 / 16 + 41 * _n**4 / 180 - 127 * _n**5 / 288 + 7891 * _n**6 / 37800,
    13 * _n**2 / 48 - 3 * _n**3 / 5 + 557 * _n**4 / 1440 + 281 * _n**5 / 630 - 1983433 * _n**6 / 1935360,
    61 * _n**3 / 240 - 103 * _n**4 / 140 + 15061 * _n**5 / 26880 + 167603 * _n**6 / 181440,
    49561 * _n**4 / 161280 - 179 * _n**5 / 168 + 6601661 * _n**6 / 7257600,
    34729 * _n**5 / 80640 - 3418889 * _n**6 / 1995840,
    212378941 * _n**6 / 319334400,
)
_BETA = (  # Karney 2011, eq. (36)
    _n / 2 - 2 * _n**2 / 3 + 37 * _n**3 / 96 - _n**4 / 360 - 81 * _n**5 / 512 + 96199 * _n**6 / 604800,
    _n**2 / 48 + _n**3 / 15 - 437 * _n**4 / 1440 + 46 * _n**5 / 105 - 1118711 * _n**6 / 3870720,
    17 * _n**3 / 480 - 37 * _n**4 / 840 - 209 * _n**5 / 4480 + 5569 * _n**6 / 90720,
    4397 * _n**4 / 161280 - 11 * _n**5 / 504 - 830251 * _n**6 / 7257600,
    4583 * _n**5 / 161280 - 108847 * _n**6 / 3991680,
    20648693 * _n**6 / 638668800,
)


def _taup(tau):
    """tan of the conformal latitude, from tan of the geodetic latitude."""
    s = math.hypot(1, tau)
    sig = math.sinh(E * math.atanh(E * tau / s))
    return tau * math.hypot(1, sig) - sig * s


def _tau(taup):
    """tan of the geodetic latitude, from tan of the conformal latitude (Newton's method)."""
    tau = taup / (1 - E2)
    for _ in range(10):
        tp = _taup(tau)
        d = (taup - tp) * (1 + (1 - E2) * tau * tau) / ((1 - E2) * math.hypot(1, tp) * math.hypot(1, tau))
        tau += d
        if abs(d) <= 1e-15 * max(1.0, abs(tau)):
            break
    return tau


def tm_forward(lat, lon, lon0, k0):
    """(x, y) of a point on a Transverse Mercator with central meridian lon0 and scale k0, before false origins."""
    phi, lam = math.radians(lat), math.radians(_wrap180(lon - lon0))
    taup = _taup(math.tan(phi)) if abs(lat) < 90 else math.copysign(math.inf, lat)
    xip = math.atan2(taup, math.cos(lam))
    etap = math.asinh(math.sin(lam) / math.hypot(taup, math.cos(lam)))
    xi, eta = xip, etap
    for j, a in enumerate(_ALPHA, start=1):
        xi += a * math.sin(2 * j * xip) * math.cosh(2 * j * etap)
        eta += a * math.cos(2 * j * xip) * math.sinh(2 * j * etap)
    return k0 * _TM_A * eta, k0 * _TM_A * xi


def tm_inverse(x, y, lon0, k0):
    """(lat, lon) from Transverse Mercator x, y (false origins already removed)."""
    xi, eta = y / (k0 * _TM_A), x / (k0 * _TM_A)
    xip, etap = xi, eta
    for j, b in enumerate(_BETA, start=1):
        xip -= b * math.sin(2 * j * xi) * math.cosh(2 * j * eta)
        etap -= b * math.cos(2 * j * xi) * math.sinh(2 * j * eta)
    taup = math.sin(xip) / math.hypot(math.sinh(etap), math.cos(xip))
    lam = math.atan2(math.sinh(etap), math.cos(xip))
    return math.degrees(math.atan(_tau(taup))), _wrap180(lon0 + math.degrees(lam))


def utm_zone(lat, lon):
    """The UTM zone (1-60) of a point, with the exceptions for south-west Norway and Svalbard."""
    x = _wrap180(lon)
    zone = min(int((x + 180) // 6) + 1, 60)
    if 56 <= lat < 64 and 3 <= x < 12:
        zone = 32
    elif 72 <= lat <= 84 and 0 <= x < 42:
        zone = 31 if x < 9 else 33 if x < 21 else 35 if x < 33 else 37
    return zone


def utm(lat, lon, zone=None):
    """(zone, "N" or "S", easting, northing) of a point. UTM covers latitudes 80°S to 84°N. A zone can be forced, for
    a point just outside its own zone."""
    y, x = lat_of(lat), lon_of(lon)
    if not -80 <= y <= 84:
        raise GeoError("range", f"UTM covers latitudes -80 to 84, not {y}")
    z = utm_zone(y, x) if zone is None or (isinstance(zone, str) and not zone.strip()) else zone_of(zone)
    e, n = tm_forward(y, x, 6 * z - 183, UTM_K0)
    hemi = "N" if y >= 0 else "S"
    return z, hemi, e + UTM_FE, n + (UTM_FN_SOUTH if hemi == "S" else 0.0)


_HEMI = {"n": "N", "north": "N", "utara": "N", "u": "N", "lu": "N", "s": "S", "south": "S", "selatan": "S", "ls": "S"}


def zone_of(zone):
    """A UTM zone number, 1 to 60. A text such as 49S is refused: S is also an MGRS latitude band in the north."""
    try:
        z = float(zone.strip()) if isinstance(zone, str) else float(zone)
    except (TypeError, ValueError):
        raise GeoError("zone", f"The zone {zone!r} is not a number from 1 to 60: give the hemisphere apart") from None
    if z != int(z) or not 1 <= z <= 60:
        raise GeoError("zone", f"The zone {zone!r} is not a whole number from 1 to 60")
    return int(z)


def from_utm(zone, hemi, easting, northing):
    """(lat, lon) of a UTM position: zone 1-60, hemisphere N or S (also north/south, utara/selatan, U, LU, LS)."""
    z = zone_of(zone)
    h = _HEMI.get(str(hemi).strip().lower()) if hemi is not None else None
    if h is None:
        raise GeoError("hemi", f"The hemisphere {hemi!r} is not N or S")
    e, n = number_of(easting, "easting"), number_of(northing, "northing")
    return tm_inverse(e - UTM_FE, n - (UTM_FN_SOUTH if h == "S" else 0.0), 6 * z - 183, UTM_K0)


# Web Mercator (EPSG:3857) ------------------------------------------------------------------------------------------------

def webmerc(lat, lon):
    """(x, y) in metres on the Web Mercator of online maps (a sphere of radius 6378137). Not for the poles."""
    y, x = lat_of(lat), lon_of(lon)
    if abs(y) >= 90:
        raise GeoError("range", "Web Mercator cannot show the poles")
    return A * math.radians(_wrap180(x)), A * math.asinh(math.tan(math.radians(y)))


def from_webmerc(x, y):
    """(lat, lon) from Web Mercator x, y in metres."""
    xm, ym = number_of(x, "x"), number_of(y, "y")
    return math.degrees(math.atan(math.sinh(ym / A))), _wrap180(math.degrees(xm / A))


# Point in polygon ---------------------------------------------------------------------------------------------------------

def ring(lats, lons):
    """The vertices of a polygon for in_polygon, read once: [(lat, lon)] with longitudes in -180 to 180."""
    pts = [(py, _wrap180(px)) for py, px in _vertices(lats, lons)]
    if len(pts) < 3:
        raise GeoError("points", "A polygon needs at least 3 points")
    return pts


def in_polygon(lat, lon, lats, lons=None):
    """TRUE when the point is inside the polygon through the points in order (lats and lons, or a ring() as lats).
    The edges are straight lines on a latitude/longitude grid (not geodesics), and the polygon must not cross the 180°
    meridian. A point exactly on an edge can go either way."""
    y, x = lat_of(lat), _wrap180(lon_of(lon))
    pts = lats if lons is None else ring(lats, lons)
    inside = False
    for (y1, x1), (y2, x2) in zip(pts, pts[1:] + pts[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


def _truthy(value):
    """TRUE, 1, or a text such as true/yes/ya: the yes of an optional switch."""
    if value is None:
        return False
    if isinstance(value, str):
        return value.strip().lower() in ("true", "yes", "ya", "benar", "1")
    return bool(value)
