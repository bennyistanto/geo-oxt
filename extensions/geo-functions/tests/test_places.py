"""Batch D against references: PROJ through pyproj for Transverse Mercator, ECEF and geodesics; shapely (GEOS) to
read the WKT and GeoJSON back; the worked examples of the OpenStreetMap wiki (tiles) and the PostGIS documentation
(geohash), read 2026-12-08."""

import json
import math
import random
import sys
from pathlib import Path

import numpy as np
import pytest
from pyproj import Geod, Transformer
from shapely import wkt as shp_wkt
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "pythonpath"))
from geofunctions import formats, places  # noqa: E402
from geofunctions.coords import GeoError  # noqa: E402

GEOD = Geod(ellps="WGS84")
RNG = random.Random(20261208)


# Transverse Mercator -------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("lon0, k0, fe, fn, lat0", [
    (0, 1, 0, 0, 0), (111, 0.9996, 500000, 10000000, 0), (-75, 0.9999, 200000, 0, 30), (12, 1, 0, -5000000, -45),
    (106.5, 0.9999, 200000, 1500000, 0),
])
def test_tm_against_proj(lon0, k0, fe, fn, lat0):
    t = Transformer.from_crs("EPSG:4326", f"+proj=tmerc +lon_0={lon0} +k={k0} +x_0={fe} +y_0={fn} +lat_0={lat0} "
                             "+ellps=WGS84", always_xy=True)
    for _ in range(200):
        lat, lon = RNG.uniform(-80, 80), lon0 + RNG.uniform(-40, 40)
        e, n = places.tm(lat, lon, lon0, k0, fe, fn, lat0)
        E, N = t.transform(lon, lat)
        assert e == pytest.approx(E, abs=1e-6) and n == pytest.approx(N, abs=1e-6)
        y, x = places.from_tm(e, n, lon0, k0, fe, fn, lat0)
        assert y == pytest.approx(lat, abs=1e-10) and math.remainder(x - lon, 360) == pytest.approx(0, abs=1e-10)


def test_tm_defaults_and_limits():
    assert places.tm(10, 20, 20) == pytest.approx((0, places.tm(10, 20, 20)[1]))
    assert places.tm(0, 0, 0) == pytest.approx((0, 0), abs=1e-9)
    with pytest.raises(GeoError):
        places.tm(0, 70, 0)
    with pytest.raises(GeoError):
        places.tm(0, 1, 0, 2)


# ECEF ---------------------------------------------------------------------------------------------------------------

def test_ecef_against_proj():
    t = Transformer.from_crs("EPSG:4979", "EPSG:4978", always_xy=True)
    cases = [(RNG.uniform(-90, 90), RNG.uniform(-180, 180), RNG.uniform(-500, 9000)) for _ in range(300)]
    cases += [(90, 0, 0), (-90, 45, 100), (0, 0, 0), (0, 180, -100), (89.999999, 10, 5)]
    for lat, lon, h in cases:
        xyz = places.ecef(lat, lon, h)
        assert xyz == pytest.approx(t.transform(lon, lat, h), abs=1e-6)
        y, x, hh = places.from_ecef(*xyz)
        assert y == pytest.approx(lat, abs=1e-10) and hh == pytest.approx(h, abs=1e-6)
        if abs(lat) < 90:
            assert math.remainder(x - lon, 360) == pytest.approx(0, abs=1e-9)
    with pytest.raises(GeoError):
        places.from_ecef(0, 0, 0)


# Along and across ---------------------------------------------------------------------------------------------------

def test_along_against_pyproj():
    for _ in range(100):
        y1, x1, y2, x2 = RNG.uniform(-80, 80), RNG.uniform(-180, 180), RNG.uniform(-80, 80), RNG.uniform(-180, 180)
        f = RNG.uniform(-0.5, 1.5)
        az, _, dist = GEOD.inv(x1, y1, x2, y2)
        X, Y, _ = GEOD.fwd(x1, y1, az, f * dist)
        y, x = places.along(y1, x1, y2, x2, f)
        assert y == pytest.approx(Y, abs=1e-9) and math.remainder(x - X, 360) == pytest.approx(0, abs=1e-9)
    assert places.along(0, 0, 0, 10) == pytest.approx((0, 5))


def brute_cross_track(lat, lon, y1, x1, y2, x2, n=20001):
    """Smallest distance from the point to n points along the segment (pyproj)."""
    pts = GEOD.inv_intermediate(x1, y1, x2, y2, npts=n, initial_idx=0, terminus_idx=0)
    _, _, d = GEOD.inv(np.array(pts.lons), np.array(pts.lats), np.full(n, lon), np.full(n, lat))
    return d.min()


@pytest.mark.parametrize("seed", range(8))
def test_cross_track_against_dense_sampling(seed):
    rng = random.Random(seed)
    y1, x1 = rng.uniform(-60, 60), rng.uniform(-180, 180)
    az = rng.uniform(0, 360)
    x2, y2, _ = GEOD.fwd(x1, y1, az, rng.uniform(5e3, 300e3))
    xm, ym, _ = GEOD.fwd(x1, y1, az, rng.uniform(0, 1) * GEOD.inv(x1, y1, x2, y2)[2])
    lon, lat, _ = GEOD.fwd(xm, ym, az + rng.choice([90, -90, 45, 120]), rng.uniform(10, 50e3))
    d = places.cross_track(lat, lon, y1, x1, y2, x2)
    seg_len = GEOD.inv(x1, y1, x2, y2)[2]
    # sampling every seg_len/20000 m overestimates the minimum by at most step^2 / (8 d)
    ref = brute_cross_track(lat, lon, y1, x1, y2, x2)
    tol = (seg_len / 20000) ** 2 / (8 * ref) + 1e-6
    assert abs(d) == pytest.approx(ref, abs=tol)
    assert abs(d) <= ref + 1e-6


def test_cross_track_sign_and_segment():
    # an eastward line along the equator: north of it is left (negative), south is right (positive)
    assert places.cross_track(0.5, 1, 0, 0, 0, 2) < 0 < places.cross_track(-0.5, 1, 0, 0, 0, 2)
    beyond = places.cross_track(0.1, 3, 0, 0, 0, 2)
    assert abs(beyond) == pytest.approx(GEOD.inv(2, 0, 3, 0.1)[2])  # the segment ends at 2°E
    line = places.cross_track(0.1, 3, 0, 0, 0, 2, False)
    assert abs(line) == pytest.approx(GEOD.inv(3, 0, 3, 0.1)[2], rel=1e-6)
    assert places.cross_track(0, 1, 0, 0, 0, 2) == pytest.approx(0, abs=1e-6)


# Sets of points -----------------------------------------------------------------------------------------------------

def test_nearest():
    lats = [-6.2, -7.25, -8.65, None, -0.9]
    lons = [106.8, 112.75, 115.2, None, 100.35]
    pts = places.points(lats, lons)
    i, d = places.nearest(-8.5, 115.3, pts)
    assert i == 3 and d == pytest.approx(GEOD.inv(115.3, -8.5, 115.2, -8.65)[2])
    i, _ = places.nearest(-0.95, 100.4, pts)
    assert i == 4  # position among the points given, empty rows skipped


def test_centroid():
    assert places.centroid([0, 0], [-10, 10]) == pytest.approx((0, 0), abs=1e-9)
    assert places.centroid([10, 10, -10, -10], [170, -170, 170, -170])[1] % 360 == pytest.approx(180)
    y, x = places.centroid([0, 0], [0, 90], [3, 1])
    assert x == pytest.approx(math.degrees(math.atan2(1, 3)), abs=1e-9) and y == pytest.approx(0, abs=1e-9)
    with pytest.raises(GeoError):
        places.centroid([0, 0], [0, 180])


def test_in_bbox():
    assert places.in_bbox(-6.2, 106.8, -11, 95, 6, 141)
    assert not places.in_bbox(-6.2, 94.9, -11, 95, 6, 141)
    assert places.in_bbox(-17, 179.5, -20, 175, -15, -178)    # Fiji box across 180°
    assert places.in_bbox(-17, -179, -20, 175, -15, -178)
    assert not places.in_bbox(-17, 170, -20, 175, -15, -178)
    assert places.in_bbox(6, 141, -11, 95, 6, 141)            # edges count
    assert places.in_bbox(0, 10, -90, -180, 90, 180)           # the whole world
    assert places.in_bbox(0, -180, -10, 170, 10, 180)          # -180 and 180 are one meridian
    assert places.in_bbox(0, 400, -11, 95, 6, 141) is False
    with pytest.raises(GeoError):
        places.in_bbox(0, 0, 10, 0, -10, 1)


# Tiles and geohash --------------------------------------------------------------------------------------------------

def test_tile_osm_wiki_example():
    assert formats.tile(35.6590699, 139.7006793, 18) == (232798, 103246)  # the Hachiko statue
    y, x = formats.from_tile(232798, 103246, 18)
    assert y >= 35.6590699 and x <= 139.7006793                          # the north-west corner
    assert formats.tile(0, 0, 0) == (0, 0) and formats.tile(-85, 180, 3) == (7, 7)
    with pytest.raises(GeoError):
        formats.tile(86, 0, 5)


def test_geohash_postgis_examples():
    assert formats.geohash(48, -126, 20) == "c0w3hf1s70w3hf1s70w3"
    assert formats.geohash(48, -126, 5) == "c0w3h"
    s, w, n, e = formats.geohash_box("9qqj7nmxncgyy4d0dbxqz0"[:10])
    assert (w, s, e, n) == pytest.approx((-115.17282128334, 36.1146408319473, -115.172810554504, 36.1146461963654),
                                         abs=1e-11)
    assert formats.from_geohash("9qqj7nmxncgyy4d0dbxqz0") == pytest.approx((36.114646, -115.172816), abs=1e-6)
    assert formats.from_geohash("C0W3H") == formats.from_geohash("c0w3h")
    assert formats.from_geohash(12345.0) == formats.from_geohash("12345")  # a cell of digits arrives as a number
    with pytest.raises(GeoError):
        formats.from_geohash("c0w3a")


def test_geohash_round_trip():
    for _ in range(500):
        lat, lon = RNG.uniform(-90, 90), RNG.uniform(-180, 180)
        code = formats.geohash(lat, lon, 9)
        s, w, n, e = formats.geohash_box(code)
        assert s <= lat <= n and w <= lon <= e


# WKT and GeoJSON ----------------------------------------------------------------------------------------------------

LATS, LONS = [-6.2, -6.3, -6.25, -6.1], [106.8, 106.85, 107.0, 106.95]


def test_wkt_read_back_by_shapely():
    g = shp_wkt.loads(places_wkt := formats.wkt(LATS, LONS, "polygon"))
    assert g.geom_type == "Polygon" and g.is_valid and g.exterior.is_ccw
    assert list(g.exterior.coords)[0] == list(g.exterior.coords)[-1] == (106.8, -6.2)
    assert places_wkt.startswith("POLYGON ((106.8 -6.2, ")
    assert shp_wkt.loads(formats.wkt(LATS, LONS)).geom_type == "LineString"
    assert shp_wkt.loads(formats.wkt(LATS[:1], LONS[:1])).coords[0] == (106.8, -6.2)
    assert len(shp_wkt.loads(formats.wkt(LATS, LONS, "multipoint")).geoms) == 4


def test_polygon_turned_counterclockwise():
    cw = formats.wkt(LATS[::-1], LONS[::-1], "polygon")
    assert shp_wkt.loads(cw).exterior.is_ccw


def test_geojson_read_back():
    obj = json.loads(formats.geojson(LATS, LONS, "polygon"))
    g = shape(obj)
    assert obj["type"] == "Polygon" and g.is_valid and g.exterior.is_ccw
    assert obj["coordinates"][0][0] == obj["coordinates"][0][-1] == [106.8, -6.2]
    assert json.loads(formats.geojson([-6.123456789], [106.8], decimals=3)) == {"type": "Point",
                                                                                 "coordinates": [106.8, -6.123]}
    assert json.loads(formats.geojson(LATS, LONS))["type"] == "LineString"


def test_shape_errors():
    with pytest.raises(GeoError):
        formats.wkt(LATS, LONS, "point")
    with pytest.raises(GeoError):
        formats.wkt(LATS[:2], LONS[:2], "polygon")
    with pytest.raises(GeoError):
        formats.wkt(LATS, LONS, "circle")
