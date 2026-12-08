"""Measured agreement of GEO_TM, GEO_ECEF and GEO_ALONG with PROJ (pyproj): the figures in the README.

Run from the extension folder: python tools/measure_places.py"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "pythonpath"))
from pyproj import Geod, Transformer
from geofunctions import places
rng = random.Random(1)
G = Geod(ellps="WGS84")
for span in (40, 60):
    worst = back = 0
    for lon0, k0, fe, fn, lat0 in [(0,1,0,0,0),(111,0.9996,500000,1e7,0),(-75,0.9999,200000,0,30),(12,1,0,-5e6,-45)]:
        t = Transformer.from_crs("EPSG:4326", f"+proj=tmerc +lon_0={lon0} +k={k0} +x_0={fe} +y_0={fn} +lat_0={lat0} +ellps=WGS84", always_xy=True)
        for _ in range(500):
            lat, lon = rng.uniform(-85, 85), lon0 + rng.uniform(-span, span)
            e, n = places.tm(lat, lon, lon0, k0, fe, fn, lat0)
            E, N = t.transform(lon, lat)
            worst = max(worst, abs(e-E), abs(n-N))
            y, x = places.from_tm(e, n, lon0, k0, fe, fn, lat0)
            back = max(back, abs(y-lat), abs(math.remainder(x-lon, 360)))
    print(f"TM within {span} deg: max |diff| vs PROJ {worst:.2e} m, round trip {back:.1e} deg (2000 points)")
t = Transformer.from_crs("EPSG:4979", "EPSG:4978", always_xy=True)
w = wb = wh = 0
for _ in range(2000):
    lat, lon, h = rng.uniform(-90, 90), rng.uniform(-180, 180), rng.uniform(-500, 9000)
    xyz = places.ecef(lat, lon, h)
    w = max(w, *(abs(a-b) for a, b in zip(xyz, t.transform(lon, lat, h))))
    y, x, hh = places.from_ecef(*xyz)
    wb, wh = max(wb, abs(y-lat)), max(wh, abs(hh-h))
print(f"ECEF: max |diff| vs PROJ {w:.1e} m; back: lat {wb:.1e} deg, height {wh:.1e} m (2000 points, -500 to 9000 m)")
wa = 0
for _ in range(2000):
    y1, x1, y2, x2 = rng.uniform(-80, 80), rng.uniform(-180, 180), rng.uniform(-80, 80), rng.uniform(-180, 180)
    f = rng.uniform(0, 1)
    az, _, d = G.inv(x1, y1, x2, y2)
    X, Y, _ = G.fwd(x1, y1, az, f*d)
    y, x = places.along(y1, x1, y2, x2, f)
    _, _, dd = G.inv(x, y, X, Y)
    wa = max(wa, dd)
print(f"ALONG: max distance from pyproj's point {wa:.1e} m (2000 pairs)")
