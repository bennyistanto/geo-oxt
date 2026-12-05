"""Build simplified boundary files for one country from files fetched by fetch_cod.py.

    python build_pack.py zmb SOURCE_DIR OUT_DIR [--tolerance 500] [--measure 250 500 1000 2000]

Only the finest level is simplified, as one coverage so that neighbours keep identical borders. Coarser levels
are merged from it, so borders at every level coincide. Output is gzipped GeoJSON, one file per level.
--measure prints size and accuracy for several tolerances and writes nothing.

Tolerance is the one GEOS uses: roughly the square root of the triangle areas removed, in metres.
Needs geopandas and shapely 2.1 or later.
"""
import argparse
import gzip
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import shapely

DECIMALS = 4      # about 11 m of latitude, far below the tolerance
FIGURE_MM = 160   # width of a full-width figure on an A4 page, used to express errors in print


def load(src, iso):
    files = {int(p.stem[-1]): p for p in src.glob(f"{iso}_admin[0-9].shp")}
    levels = {n: gpd.read_file(p) for n, p in sorted(files.items())}
    top = max(levels)
    w, s, e, n = levels[top].total_bounds
    crs = f"+proj=laea +lat_0={(s + n) / 2:.4f} +lon_0={(w + e) / 2:.4f} +datum=WGS84 +units=m"
    fine = levels[top].to_crs(crs)
    if not shapely.coverage_is_valid(fine.geometry.values):
        raise SystemExit("finest level has gaps or overlaps: repair it before simplifying")
    for lvl in levels:
        a, b = set(levels[lvl][f"adm{lvl}_pcode"]), set(fine[f"adm{lvl}_pcode"])
        if a != b:
            raise SystemExit(f"adm{lvl} codes do not match the finest level: {sorted(a ^ b)[:5]}")
    return levels, fine, crs


def simplify(fine, tol):
    """Simplified geometry per level, in lon/lat, rounded. Rounding is identical for shared vertices."""
    out, top = {}, max(int(c[3]) for c in fine.columns if c.startswith("adm") and c.endswith("_pcode"))
    g = fine.copy()
    g.geometry = shapely.coverage_simplify(fine.geometry.values, tol)
    ll = g.to_crs(4326)
    ll.geometry = shapely.transform(ll.geometry.values, lambda xy: np.round(xy, DECIMALS))
    for lvl in range(top + 1):
        key = f"adm{lvl}_pcode"
        out[lvl] = ll.set_index(key).geometry if lvl == top else ll.dissolve(key, method="coverage").geometry
    return out


def encode(levels, geoms, lvl, tol, source):
    feats = []
    for _, r in levels[lvl].iterrows():
        props = {"code": r[f"adm{lvl}_pcode"], "name": r[f"adm{lvl}_name"]}
        for up in range(lvl):
            props[f"adm{up}_code"], props[f"adm{up}_name"] = r[f"adm{up}_pcode"], r[f"adm{up}_name"]
        props.update(area_km2=round(float(r["area_sqkm"]), 1), lat=round(float(r["center_lat"]), DECIMALS),
                     lon=round(float(r["center_lon"]), DECIMALS))
        feats.append({"type": "Feature", "properties": props,
                      "geometry": json.loads(shapely.to_geojson(geoms[lvl][props["code"]]))})
    doc = {"type": "FeatureCollection", "pack": {"version": 1, "level": lvl, "tolerance_m": tol,
                                                  "changes": "Simplified, rounded and reduced to selected attributes", **source}, "features": feats}
    raw = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf8")
    return gzip.compress(raw, 9, mtime=0), len(raw)


def deviation(fine, geoms, crs):
    """Distance from every original vertex to the simplified border of the same unit, in metres."""
    top = max(geoms)
    new = geoms[top].to_crs(crs)
    d = [shapely.distance(shapely.points(shapely.get_coordinates(g)), shapely.boundary(new[c]))
         for c, g in zip(fine[f"adm{top}_pcode"], fine.geometry)]
    return np.concatenate(d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("iso3")
    ap.add_argument("src", type=Path)
    ap.add_argument("out", type=Path, nargs="?")
    ap.add_argument("--tolerance", type=float, default=500)
    ap.add_argument("--measure", type=float, nargs="+")
    a = ap.parse_args()
    iso = a.iso3.lower()
    levels, fine, crs = load(a.src, iso)
    source = json.loads((a.src / "source.json").read_text("utf8"))
    x0, _, x1, _ = fine.total_bounds
    mm = FIGURE_MM / (x1 - x0)
    print(f"{iso}: {(x1 - x0) / 1e3:.0f} km wide, so 1 mm in a {FIGURE_MM} mm figure is {1 / mm / 1e3:.1f} km")
    for tol in a.measure or [a.tolerance]:
        geoms = simplify(fine, tol)
        dev = deviation(fine, geoms, crs)
        print(f"tolerance {tol:.0f} m: border moved 95% under {np.percentile(dev, 95):.0f} m, max {dev.max():.0f} m "
              f"({dev.max() * mm:.2f} mm in print)")
        for lvl, g in geoms.items():
            blob, raw = encode(levels, geoms, lvl, tol, source)
            n = shapely.get_num_coordinates(g.values)
            area = g.to_crs(crs).area
            ref = levels[lvl].set_index(f"adm{lvl}_pcode").to_crs(crs).area
            err = (100 * (area - ref[area.index]).abs() / ref[area.index]).max()
            print(f"  adm{lvl}: {len(g):4} units, {n.sum():6} vertices (largest {n.max()}), {len(blob) / 1e3:6.1f} kB gz, "
                  f"invalid {(~g.is_valid).sum()}, gaps or overlaps: {not shapely.coverage_is_valid(g.values)}, "
                  f"worst area change {err:.1f}%")
            if not a.measure and a.out:
                a.out.mkdir(parents=True, exist_ok=True)
                (a.out / f"{iso}_adm{lvl}.geojson.gz").write_bytes(blob)


if __name__ == "__main__":
    main()
