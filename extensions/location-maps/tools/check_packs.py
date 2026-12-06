"""Measure the border problems of packs that build_all.py marked "built with problems", and accept the minor ones.

    python check_packs.py PACKS_DIR REPORT_JSON

For each level that is not a clean coverage, this measures the area where neighbours overlap and the length of border
where they do not meet exactly. A country is accepted as "built, minor mismatches" when every shape is valid and, at
every level, the overlap is under MAX_OVERLAP_KM2 and the mismatched border under MAX_MISMATCH of the border length:
far below what shows in print. The others stay "built with problems" and are left out of the catalogue.
"""
import argparse
import gzip
import json
from pathlib import Path

import geopandas as gpd
import shapely

MAX_OVERLAP_KM2 = 0.01
MAX_MISMATCH = 0.005


def centre(frame):
    """(lon, lat) to centre the projection on. A country across the 180th meridian (the USA, Fiji, Kiribati) has
    longitudes at both ends of -180..180; measured from 0 to 360 its extent is narrow, and its centre is there."""
    w, s, e, n = frame.total_bounds
    lon = shapely.get_coordinates(frame.geometry.values)[:, 0] % 360
    if lon.max() - lon.min() < e - w:
        return ((lon.min() + lon.max()) / 2 + 180) % 360 - 180, (s + n) / 2
    return (w + e) / 2, (s + n) / 2


def measure(path):
    pack = json.loads(gzip.decompress(path.read_bytes()))
    g = gpd.GeoDataFrame.from_features(pack["features"], crs=4326)
    lon0, lat0 = centre(g)
    p = g.to_crs(f"+proj=laea +lat_0={lat0} +lon_0={lon0} +datum=WGS84 +units=m")
    geoms = p.geometry.values
    edges = [x for x in shapely.coverage_invalid_edges(geoms) if x is not None]
    border = p.boundary.length.sum() / 2
    try:
        union = shapely.union_all(geoms)
    except shapely.errors.GEOSException:  # a shape that projecting made touch itself: union its repaired form
        union = shapely.union_all(shapely.make_valid(geoms))
    return {"invalid": int((~shapely.is_valid(g.geometry.values) | shapely.is_empty(geoms)).sum()),
            "overlap_km2": round(float((sum(p.area) - union.area) / 1e6), 4),
            "mismatch_share": round(float(sum(shapely.length(x) for x in edges) / border), 5) if border else 0.0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("packs", type=Path)
    ap.add_argument("report", type=Path)
    a = ap.parse_args()
    report = json.loads(a.report.read_text("utf8"))
    for iso, r in sorted(report.items()):
        if r["status"] not in ("built with problems", "built, minor mismatches"):
            continue
        levels = {n: measure(a.packs / f"{iso}_adm{n}.geojson.gz") for n in sorted(r["packs"])}
        r["mismatch"] = levels
        minor = all(v["invalid"] == 0 and v["overlap_km2"] < MAX_OVERLAP_KM2 and v["mismatch_share"] < MAX_MISMATCH for v in levels.values())
        r["status"] = "built, minor mismatches" if minor else "built with problems"
        worst = max(levels.values(), key=lambda v: (v["invalid"], v["overlap_km2"], v["mismatch_share"]))
        print(f"{iso} {r['status']:25} worst level: {worst['invalid']} invalid, overlap {worst['overlap_km2']} km2, "
              f"{100 * worst['mismatch_share']:.2f}% of border mismatched", flush=True)
    a.report.write_text(json.dumps(report, indent=1, ensure_ascii=False), "utf8")


if __name__ == "__main__":
    main()
