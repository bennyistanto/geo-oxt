"""Batch A (geodesy core) against independent references.

pyproj (PROJ) is the reference for geodesics, UTM and Web Mercator; it is only needed for those tests and they are
skipped without it. Cell areas are checked against a numerical integral and against a sphere's closed form.
"""

import math
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "pythonpath"))
from geofunctions import geodesy as g  # noqa: E402
from geofunctions.coords import GeoError, format_coord, parse  # noqa: E402

pyproj = pytest.importorskip("pyproj")
GEOD = pyproj.Geod(ellps="WGS84")

rng = random.Random(20261208)
PAIRS = [(rng.uniform(-89.9, 89.9), rng.uniform(-180, 180), rng.uniform(-89.9, 89.9), rng.uniform(-180, 180))
         for _ in range(300)]
PAIRS += [(0, 0, 0.5, 179.5), (-6.2, 106.8, 51.5, -0.13), (10, 20, 10, 20.000001)]  # near-antipodal, long, short


def test_distance_and_bearing_match_proj():
    for y1, x1, y2, x2 in PAIRS:
        az1, az2, d = GEOD.inv(x1, y1, x2, y2)
        assert g.distance(y1, x1, y2, x2) == pytest.approx(d, abs=1e-6)
        assert g.bearing(y1, x1, y2, x2) == pytest.approx(az1 % 360, abs=1e-8)
        # pyproj's az2 is the back azimuth (from point 2 towards point 1); ours is the direction of travel on arrival
        assert g.bearing(y1, x1, y2, x2, True) == pytest.approx((az2 + 180) % 360, abs=1e-8)


def test_distance_sphere():
    # Jakarta to London on a sphere of radius R1 = 6371008.77 m, against the haversine written out here
    y1, x1, y2, x2 = map(math.radians, (-6.2, 106.8, 51.5, -0.13))
    h = math.sin((y2 - y1) / 2) ** 2 + math.cos(y1) * math.cos(y2) * math.sin((x2 - x1) / 2) ** 2
    assert g.distance(-6.2, 106.8, 51.5, -0.13, "sphere") == pytest.approx(2 * 6371008.7714 * math.asin(math.sqrt(h)), rel=1e-9)
    ell = g.distance(-6.2, 106.8, 51.5, -0.13)
    assert abs(g.distance(-6.2, 106.8, 51.5, -0.13, "haversine") / ell - 1) < 0.005


def test_destination_matches_proj_and_inverts():
    for y1, x1, y2, x2 in PAIRS[:100]:
        az = rng.uniform(-180, 360)
        s = rng.uniform(0, 2e7)
        lon2, lat2, _ = GEOD.fwd(x1, y1, az, s)
        lat, lon = g.destination(y1, x1, az, s)
        assert lat == pytest.approx(lat2, abs=1e-9)
        assert math.remainder(lon - lon2, 360) == pytest.approx(0, abs=1e-9)
        assert -180 < lon <= 180


def test_area_and_length_match_proj():
    lats = [-6.1, -6.1, -6.4, -6.4, -6.25]
    lons = [106.7, 107.0, 107.0, 106.7, 106.6]
    a, p = GEOD.polygon_area_perimeter(lons, lats)
    assert g.area(lats, lons) == pytest.approx(abs(a), rel=1e-12)
    assert g.area(lats[::-1], lons[::-1]) == pytest.approx(abs(a), rel=1e-12)
    assert g.length(lats, lons) == pytest.approx(GEOD.line_length(lons, lats), abs=1e-6)
    # Closed perimeter = track length plus the closing edge
    closing = g.distance(lats[-1], lons[-1], lats[0], lons[0])
    assert g.length(lats, lons) + closing == pytest.approx(p, abs=1e-6)


def test_area_skips_empty_rows_and_needs_three_points():
    assert g.area([0, None, 0, 1], [0, "", 1, 0]) == pytest.approx(g.area([0, 0, 1], [0, 1, 0]))
    with pytest.raises(GeoError):
        g.area([0, 1], [0, 1])
    with pytest.raises(GeoError):
        g.area([0, 1, None], [0, 1, 2])


def test_length_cumulative():
    lats, lons = [0, None, 0, 0], [0, None, 1, 3]
    out = g.length(lats, lons, True)
    assert out[0] == 0 and out[1] is None
    assert out[2] == pytest.approx(g.distance(0, 0, 0, 1))
    assert out[3] == pytest.approx(g.distance(0, 0, 0, 3))


def _cell_area_numeric(lat, h, w, steps=2000):
    """Simpson's rule over latitude of M(phi) N(phi) cos(phi) (meridian x parallel radii)."""
    lo, hi = math.radians(lat - h / 2), math.radians(lat + h / 2)
    def f(p):
        s2 = math.sin(p) ** 2
        return g.A ** 2 * (1 - g.E2) / (1 - g.E2 * s2) ** 2 * math.cos(p)
    dx = (hi - lo) / steps
    total = f(lo) + f(hi) + sum((4 if k % 2 else 2) * f(lo + k * dx) for k in range(1, steps))
    return total * dx / 3 * math.radians(w)


@pytest.mark.parametrize("lat, h, w", [(0.125, 0.25, 0.25), (-6.25, 0.5, 0.5), (60, 1, 2), (89.5, 1, 1), (0, 180, 360)])
def test_cell_area(lat, h, w):
    assert g.cell_area(lat, h, w) == pytest.approx(_cell_area_numeric(lat, h, w), rel=1e-10)


def test_cell_area_whole_earth_and_polygon():
    # Surface area of the WGS84 ellipsoid: 510065621.7 km² (NIMA TR8350.2 gives 5.10065622e14 m²)
    assert g.cell_area(0, 180, 360) == pytest.approx(5.10065621724e14, rel=1e-10)
    # A cell is not a geodesic polygon: its top and bottom follow parallels. Near the equator they almost agree.
    poly = g.area([0, 0, 1, 1], [0, 1, 1, 0])
    assert g.cell_area(0.5, 1) == pytest.approx(poly, rel=1e-4)


def test_degree_length():
    # Published values for WGS84 (e.g. 110574 m of latitude at the equator, 111694 at the poles; 111320 m of
    # longitude at the equator), and against a meridian arc from pyproj.
    assert g.degree_length(0) == pytest.approx(110574.3, abs=0.1)
    assert g.degree_length(90) == pytest.approx(111693.9, abs=0.1)
    assert g.degree_length(0, "lon") == pytest.approx(111319.49, abs=0.01)
    for lat in (-60, -6.2, 0, 30, 45, 75):
        arc = GEOD.inv(0, lat - 0.0005, 0, lat + 0.0005)[2] * 1000
        assert g.degree_length(lat) == pytest.approx(arc, rel=1e-8)
        par = GEOD.inv(0, lat, 0.001, lat)[2] * 1000
        assert g.degree_length(lat, "x") == pytest.approx(par, rel=1e-6)


def test_utm_matches_proj():
    for _ in range(500):
        lat, lon = rng.uniform(-80, 84), rng.uniform(-180, 180)
        z, hemi, e, n = g.utm(lat, lon)
        epsg = (32600 if hemi == "N" else 32700) + z
        tr = pyproj.Transformer.from_crs(4326, epsg, always_xy=True)
        pe, pn = tr.transform(lon, lat)
        assert e == pytest.approx(pe, abs=1e-6)
        assert n == pytest.approx(pn, abs=1e-6)
        back = g.from_utm(z, hemi, e, n)
        assert back[0] == pytest.approx(lat, abs=1e-10)
        assert back[1] == pytest.approx(lon, abs=1e-10)


def test_utm_forced_zone_far_from_centre():
    # 9° from the central meridian, still millimetre-level against PROJ's exact (etmerc) Transverse Mercator
    tr = pyproj.Transformer.from_crs(4326, 32749, always_xy=True)
    pe, pn = tr.transform(102.0, -6.2)
    z, hemi, e, n = g.utm(-6.2, 102.0, 49)
    assert (z, hemi) == (49, "S")
    assert e == pytest.approx(pe, abs=1e-3) and n == pytest.approx(pn, abs=1e-3)


@pytest.mark.parametrize("lat, lon, zone", [
    (-6.2, 106.8, 48), (-8.65, 115.2, 50), (60, 5, 32), (63.9, 11.9, 32), (64, 5, 31), (78, 15, 33),
    (78, 8.9, 31), (78, 9, 33), (78, 40, 37), (0, 180, 60), (0, -180, 60), (0, 179.99, 60), (0, -179.99, 1),
])
def test_utm_zone(lat, lon, zone):
    assert g.utm_zone(lat, lon) == zone


def test_utm_refuses():
    for args in [(85, 0), (-80.5, 0)]:
        with pytest.raises(GeoError):
            g.utm(*args)
    for zone in (0, 61, 4.5, "49S"):
        with pytest.raises(GeoError):
            g.from_utm(zone, "S", 500000, 9000000)
    with pytest.raises(GeoError):
        g.from_utm(49, "X", 500000, 9000000)
    assert g.from_utm(49, "selatan", 500000, 10000000) == pytest.approx((0, 111))


def test_webmerc_matches_proj():
    tr = pyproj.Transformer.from_crs(4326, 3857, always_xy=True)
    for _ in range(200):
        lat, lon = rng.uniform(-85, 85), rng.uniform(-180, 180)
        x, y = g.webmerc(lat, lon)
        px, py = tr.transform(lon, lat)
        assert x == pytest.approx(px, abs=1e-6) and y == pytest.approx(py, abs=1e-6)
        back = g.from_webmerc(x, y)
        assert back[0] == pytest.approx(lat, abs=1e-10) and back[1] == pytest.approx(lon, abs=1e-10)
    with pytest.raises(GeoError):
        g.webmerc(90, 0)


def test_in_polygon():
    lats, lons = [0, 0, 10, 10], [0, 10, 10, 0]
    assert g.in_polygon(5, 5, lats, lons) is True
    assert g.in_polygon(15, 5, lats, lons) is False
    assert g.in_polygon(5, -5, lats, lons) is False
    # A concave U shape: the notch is outside
    ulats, ulons = [0, 0, 10, 10, 2, 2, 10, 10], [0, 10, 10, 7, 7, 3, 3, 0]
    assert g.in_polygon(5, 5, ulats, ulons) is False
    assert g.in_polygon(5, 1, ulats, ulons) is True
    assert g.in_polygon(1, 5, ulats, ulons) is True


def test_texts_are_read():
    assert g.distance("6°12'S", "106°48'E", -6.2, 106.8) == pytest.approx(0, abs=1e-6)
    with pytest.raises(GeoError):
        g.distance("106.8 E", 0, 0, 0)  # a longitude given as latitude
    with pytest.raises(GeoError):
        g.distance(91, 0, 0, 0)
    with pytest.raises(GeoError):
        g.bearing(1, 2, 1, 2)
    with pytest.raises(GeoError):
        g.distance(1, 2, 3, 4, "flat")


@pytest.mark.parametrize("value, which, style, nd, letters, expected", [
    (-6.208333333, "lat", None, None, None, "6°12'30.0\"S"),
    (106.8, "lon", None, None, None, "106°48'0.0\"E"),
    (-6.208333333, "lat", "dm", None, None, "6°12.500'S"),
    (-6.208333333, "lat", "d", 3, None, "6.208°S"),
    (-6.208333333, "lat", "dms", 0, "id", "6°12'30\"LS"),
    (-0.99999999, "lon", "dms", 1, None, "1°0'0.0\"W"),       # 59.99" rounds up into the next degree
    (0, "lat", None, None, None, "0°0'0.0\"N"),
    (-73.5, "lon", "dm", 1, "id", "73°30.0'BB"),
])
def test_format(value, which, style, nd, letters, expected):
    assert format_coord(value, which, style, nd, letters) == expected


def test_format_round_trips():
    for _ in range(500):
        for which, lim in (("lat", 90), ("lon", 180)):
            x = rng.uniform(-lim, lim)
            for style, nd, tol in (("dms", 3, 0.5e-3 / 3600), ("dm", 5, 0.5e-5 / 60), ("d", 7, 0.5e-7)):
                for letters in ("en", "id"):
                    text = format_coord(x, which, style, nd, letters)
                    assert parse(text, which) == pytest.approx(x, abs=tol * 1.0001)
    for bad in [(91, "lat"), (0, None), (0, "lat", "deg")]:
        with pytest.raises(GeoError):
            format_coord(*bad)
