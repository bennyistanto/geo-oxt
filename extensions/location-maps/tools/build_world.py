"""Build the world outline file shipped in the extension: every country's adm0 in one small pack, for neighbours.

    python build_world.py PACKS_DIR OUT_FILE [--extra PACK ...] [--tolerance 3000] [--measure 1000 2000 5000]

PACKS_DIR holds the adm0 packs of every area (dist/packs-<version>, from build_all.py). Only packs under ODbL 1.0
(FieldMaps) are used, so the world file has one licence; a country whose pack has other terms (Indonesia from BIG)
is taken from a FieldMaps pack given with --extra, or left out with a message. The outlines are joined into one
coverage (after a first simplifying of each one alone, borders that the per-country simplifying moved apart are snapped
together and thin gaps filled), then simplified as one coverage, so neighbouring countries keep one shared border, and rounded.

Output: one gzipped GeoJSON FeatureCollection, a feature per area with code, name, key (the pack's file key, such
as zmb or esp_2) and box (west, south, east, north), and a "pack" block like the country packs. --measure prints size and vertex counts and writes
nothing. Needs geopandas and shapely 2.2 (GEOS 3.14), like build_pack.py.
"""
import argparse
import gzip
import json
import time
from pathlib import Path

import numpy as np
import shapely

from build_pack import M_PER_DEG, polygonal, repaired

LICENSE = "ODbL 1.0"
DECIMALS = 3          # about 110 m of latitude, far below the tolerance
ISLANDS_KM2 = 2       # islands smaller than this are left out, except an area's largest part
GAP_M = 3000          # gaps between neighbouring countries narrower than this are filled when joining


def read(path):
    with gzip.open(path, "rt", encoding="utf8") as f:
        return json.load(f)


def gather(folder, extra):
    """[(key, pack)] of every area: packs from the folder under LICENSE, replaced by the --extra ones of the same key."""
    packs, skipped = {}, []
    for path in sorted(Path(folder).glob("*_adm0.geojson.gz")):
        key = path.name[:-len("_adm0.geojson.gz")]
        pack = read(path)
        if pack["pack"].get("license") == LICENSE:
            packs[key] = pack
        else:
            skipped.append(key)
    for path in extra:
        key = Path(path).name[:-len("_adm0.geojson.gz")]
        pack = read(path)
        if pack["pack"].get("license") != LICENSE:
            raise SystemExit(f"{path}: licence {pack['pack'].get('license')!r}, not {LICENSE}")
        packs[key] = pack
        if key in skipped:
            skipped.remove(key)
    if skipped:
        print(f"left out, not under {LICENSE} and no --extra pack given: {', '.join(skipped)}")
    return sorted(packs.items())


def trimmed(geoms, km2):
    """Each area without its islands under km2 (its largest part is always kept). Most of the vertices are in tiny
    islands, which simplifying never removes: 318 areas have 3.87 million vertices, and simplifying each at 2 km still
    leaves 2.8 million."""
    out = []
    for g in geoms:
        parts = shapely.get_parts(g)
        if len(parts) < 2:
            out.append(g)
            continue
        lat = np.radians(shapely.get_coordinates(shapely.centroid(parts))[:, 1])
        area = shapely.area(parts) * (M_PER_DEG / 1000) ** 2 * np.cos(lat)
        keep = (area >= km2) | (np.arange(len(parts)) == area.argmax())
        out.append(shapely.multipolygons(parts[keep]) if keep.sum() > 1 else parts[keep][0])
    return np.array(out, dtype=object)


def joined(geoms, tol):
    """One coverage: near borders snapped together, overlaps resolved, gaps under GAP_M filled (in degrees). Each area
    is first simplified alone at a quarter of the tolerance: joining the countries' full detail took over 14 minutes
    and did not finish."""
    t = time.perf_counter()
    geoms = shapely.simplify(geoms, tol / 4 / M_PER_DEG, preserve_topology=True)
    print(f"each area simplified at {tol / 4:g} m: {shapely.get_num_coordinates(geoms).sum():,} vertices")
    before = shapely.area(geoms)
    out = np.array([polygonal(g) for g in shapely.coverage_clean(geoms, snapping_distance=-1, gap_width=GAP_M / M_PER_DEG)], dtype=object)
    lost = shapely.area(out) < 0.5 * before
    out[lost] = geoms[lost]  # a tiny island the cleaning swallowed keeps its own shape
    print(f"joined {len(geoms)} areas in {time.perf_counter() - t:.0f} s: valid coverage {shapely.coverage_is_valid(out)}, "
          f"{lost.sum()} kept as they were")
    return out


def simplified(geoms, tol):
    simple = shapely.coverage_simplify(geoms, tol / M_PER_DEG)
    out = shapely.set_precision(simple, 10 ** -DECIMALS, mode="pointwise")
    out = np.array([polygonal(shapely.make_valid(g)) if not shapely.is_valid(g) else g for g in out], dtype=object)
    gone = shapely.is_empty(out)
    out[gone] = shapely.set_precision(geoms[gone], 10 ** -5, mode="pointwise")  # a speck the tolerance removed keeps its shape
    bad = ~shapely.is_valid(out)
    out[bad] = [repaired(g) for g in out[bad]]
    return out


def encode(items, geoms, tol):
    feats = []
    for (key, pack), g in zip(items, geoms):
        p = pack["features"][0]["properties"]
        box = [round(v, DECIMALS) for v in shapely.bounds(g)]
        feats.append({"type": "Feature", "properties": {"code": p["code"], "name": p["name"], "key": key, "box": box},
                      "geometry": json.loads(shapely.to_geojson(g))})
    doc = {"type": "FeatureCollection",
           "pack": {"version": 1, "level": 0, "tolerance_m": tol, "changes": "Joined, simplified, rounded and reduced to selected attributes",
                    "dataset": "https://fieldmaps.io/data", "title": "World - FieldMaps edge-matched boundaries (humanitarian), country outlines",
                    "source": "FieldMaps", "license": LICENSE},
           "features": feats}
    raw = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf8")
    return gzip.compress(raw, 9, mtime=0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("packs")
    ap.add_argument("out")
    ap.add_argument("--extra", nargs="*", default=[])
    ap.add_argument("--tolerance", type=float, default=3000)
    ap.add_argument("--islands", type=float, default=ISLANDS_KM2, help="islands under this many km2 are left out")
    ap.add_argument("--measure", nargs="*", type=float)
    a = ap.parse_args()
    items = gather(a.packs, a.extra)
    geoms = np.array([shapely.from_geojson(json.dumps(p["features"][0]["geometry"])) for _, p in items], dtype=object)
    bad = ~shapely.is_valid(geoms)
    geoms[bad] = [repaired(g) for g in geoms[bad]]
    print(f"{len(items)} areas, {shapely.get_num_coordinates(geoms).sum():,} vertices")
    geoms = trimmed(geoms, a.islands)
    print(f"islands under {a.islands:g} km2 left out: {shapely.get_num_coordinates(geoms).sum():,} vertices")
    tols = a.measure or [a.tolerance]
    geoms = joined(geoms, min(tols))
    for tol in tols:
        out = simplified(geoms, tol)
        data = encode(items, out, tol)
        print(f"tolerance {tol:g} m: {shapely.get_num_coordinates(out).sum():,} vertices, {len(data) / 1024:,.0f} kB, "
              f"valid {shapely.is_valid(out).all()}, coverage {shapely.coverage_is_valid(out)}")
        if not a.measure:
            Path(a.out).write_bytes(data)
            print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
