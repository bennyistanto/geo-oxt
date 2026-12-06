"""Build simplified boundary files for one country from files fetched by fetch_cod.py.

    python build_pack.py zmb SOURCE_DIR OUT_DIR [--tolerance 500 | --tolerance auto] [--measure 250 500 1000 2000]

Only the finest level is simplified, as one coverage so that neighbours keep identical borders. Coarser levels
are merged from it, so borders at every level coincide. Output is gzipped GeoJSON, one file per level.
--measure prints size and accuracy for several tolerances and writes nothing.

Levels are used down to the deepest one that nests by code. Invalid source shapes are repaired. A finest level whose
borders do not all meet is still built when the mismatch is below check_packs.py's limits; check_packs.py then
measures the result.

Tolerance is the one GEOS uses: roughly the square root of the triangle areas removed, in metres. "auto" scales it
with the country: its width divided by AUTO_DIVISOR, rounded to 10 m, between 10 m and 2,000 m. Zambia gets 460 m, near
the 500 m chosen for it by measurement, with the same largest shift (0.21 mm in a 160 mm map); every country then has
about the same detail in a full-width map.
Needs geopandas and shapely 2.1 or later.
"""
import argparse
import gzip
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import shapely
import shapely.affinity

from check_packs import MAX_MISMATCH, MAX_OVERLAP_KM2, centre

DECIMALS = 4      # about 11 m of latitude, far below the tolerance
FIGURE_MM = 160   # width of a full-width figure on an A4 page, used to express errors in print
AUTO_DIVISOR = 2800


def auto_tolerance(width_m):
    return float(min(2000, max(10, round(width_m / AUTO_DIVISOR, -1))))


def nesting(levels):
    """The deepest level whose codes for every coarser level match those levels exactly. Deeper levels are dropped,
    with the reason printed: a level that covers only part of the country, or uses other codes, cannot be merged up."""
    if max(levels) == 0:  # an outline only: small islands and most territories
        return 0
    for top in sorted((n for n in levels if n > 0), reverse=True):
        wrong = [(lvl, set(levels[lvl][f"adm{lvl}_pcode"]) ^ set(levels[top][f"adm{lvl}_pcode"])) for lvl in levels if lvl < top]
        wrong = [(lvl, diff) for lvl, diff in wrong if diff]
        if not wrong:
            return top
        lvl, diff = wrong[0]
        print(f"adm{top} left out: its adm{lvl} codes do not match adm{lvl}: {sorted(map(str, diff))[:5]}")
    raise SystemExit("no level below the country nests")


def polygonal(g):
    """The polygons of a repaired shape, without the lines or points a repair can leave."""
    parts = [p for p in shapely.get_parts(g) if shapely.get_type_id(p) in (3, 6)]
    return shapely.union_all(parts) if len(parts) > 1 else (parts[0] if parts else shapely.Polygon())


def borders(geoms):
    """Border where neighbours do not meet exactly (km, and share of border length as check_packs.py measures it:
    invalid edges of every unit over half the summed outlines), and overlap in km2."""
    edges = [x for x in shapely.coverage_invalid_edges(geoms) if x is not None]
    border = shapely.length(shapely.boundary(geoms)).sum() / 2
    bad = sum(shapely.length(x) for x in edges)
    return bad / 1e3, (bad / border if border else 0.0), (shapely.area(geoms).sum() - shapely.union_all(geoms).area) / 1e6


def antimeridian(values):
    """Shapes cut at the 180th meridian. Simplifying in a projection can move a vertex next to the meridian across it;
    back in lon/lat that part then jumps from 180 to -180 and wraps round the globe. Such a part is unwrapped to
    0..360, cut at 180, and its eastern piece moved back by 360."""
    out = []
    for g in values:
        parts = list(getattr(g, "geoms", [g])) if g is not None and not g.is_empty else []
        if not any(np.abs(np.diff(shapely.get_coordinates(q)[:, 0])).max(initial=0) > 180 for q in parts):
            out.append(g)
            continue
        pieces = []
        for q in parts:
            x = shapely.get_coordinates(q)[:, 0]
            if np.abs(np.diff(x)).max(initial=0) <= 180:
                pieces.append(q)
                continue
            u = shapely.transform(q, lambda c: np.column_stack([c[:, 0] % 360, c[:, 1]]))
            pieces.append(shapely.clip_by_rect(u, 0, -90, 180, 90))
            pieces.append(shapely.affinity.translate(shapely.clip_by_rect(u, 180, -90, 360, 90), -360))
        out.append(polygonal(shapely.GeometryCollection(pieces)))
    return np.array(out, dtype=object)


def snapped(values):
    """Geometry on the grid of DECIMALS places, valid. A shape that rounding or merging made invalid is repaired."""
    try:
        out = shapely.set_precision(values, 10 ** -DECIMALS)
    except shapely.errors.GEOSException:  # an invalid input can stop rounding: repair first
        out = shapely.set_precision(shapely.make_valid(values), 10 ** -DECIMALS)
    bad = ~shapely.is_valid(out)
    if bad.any():
        out[bad] = shapely.set_precision([polygonal(x) for x in shapely.make_valid(out[bad])], 10 ** -DECIMALS)
    other = ~np.isin(shapely.get_type_id(out), (3, 6))  # polygons only: a repair can leave lines or points
    if other.any():
        out[other] = [polygonal(x) for x in out[other]]
    return out


def load(src, iso):
    files = {int(p.stem[-1]): p for p in src.glob(f"{iso}_admin[0-9].shp")}
    levels = {n: gpd.read_file(p) for n, p in sorted(files.items())}
    top = nesting(levels)
    levels = {n: f for n, f in levels.items() if n <= top}
    lon0, lat0 = centre(levels[top])
    crs = f"+proj=laea +lat_0={lat0:.4f} +lon_0={lon0:.4f} +datum=WGS84 +units=m"
    fine = levels[top].to_crs(crs)
    bad = ~shapely.is_valid(fine.geometry.values)
    if bad.any():  # repair shapes that cross themselves. "linework" keeps every edge, so neighbours still meet
        fine.loc[bad, "geometry"] = [polygonal(g) for g in shapely.make_valid(fine.geometry.values[bad])]
        print(f"repaired {bad.sum()} invalid source shapes")
    if not shapely.coverage_is_valid(fine.geometry.values):
        # Sources whose borders meet almost everywhere are simplified anyway; check_packs.py judges the result
        km, share, overlap = borders(fine.geometry.values)
        print(f"source borders: {km:.2f} km do not meet exactly ({100 * share:.4f}% of border), overlap {overlap:.4f} km2")
        if share >= MAX_MISMATCH or overlap >= MAX_OVERLAP_KM2:
            raise SystemExit(f"finest level has gaps or overlaps: {100 * share:.3f}% of border, {overlap:.3f} km2 of overlap")
    return levels, fine, crs


def simplify(fine, tol):
    """Simplified geometry per level, in lon/lat, rounded. Rounding is identical for shared vertices."""
    out, top = {}, max(int(c[3]) for c in fine.columns if c.startswith("adm") and c.endswith("_pcode"))
    g = fine.copy()
    g.geometry = shapely.coverage_simplify(fine.geometry.values, tol)
    ll = g.to_crs(4326)
    ll.geometry = antimeridian(ll.geometry.values)
    # Snap to the grid of DECIMALS places, keeping every shape valid; neighbours snap their shared vertices alike
    ll.geometry = snapped(ll.geometry.values)
    gone = shapely.is_empty(ll.geometry.values)
    if gone.any():  # a unit smaller than the tolerance can vanish: keep its own shape, rounded, rather than lose it
        ll.loc[gone, "geometry"] = snapped(antimeridian(fine.geometry.to_crs(4326).values[gone]))
        print(f"kept {gone.sum()} units that simplifying removed: {', '.join(map(str, ll.loc[gone, f'adm{top}_pcode']))}")
    for lvl in range(top + 1):
        key = f"adm{lvl}_pcode"
        if lvl == top:
            out[lvl] = ll.set_index(key).geometry
            continue
        try:
            out[lvl] = ll.dissolve(key, method="coverage").geometry
        except shapely.errors.GEOSException:  # borders that do not meet exactly after snapping: the slower union
            try:
                out[lvl] = ll.dissolve(key, method="unary").geometry
            except shapely.errors.GEOSException:  # a shape snapping made invalid: repair, then union
                fixed = ll.copy()
                fixed.geometry = [polygonal(g) for g in shapely.make_valid(ll.geometry.values)]
                out[lvl] = fixed.dissolve(key, method="unary").geometry
        # a coverage union of borders that nearly meet can come out invalid: snapped() repairs it
        out[lvl] = gpd.GeoSeries(snapped(shapely.from_wkb(shapely.to_wkb(out[lvl].values))), index=out[lvl].index, crs=4326)
    return out


def measured(frame, crs):
    """Area (km2) and centre of each unit, for sources without area_sqkm, center_lat and center_lon."""
    if {"area_sqkm", "center_lat", "center_lon"} <= set(frame.columns):
        return frame
    frame = frame.copy()
    frame["area_sqkm"] = frame.to_crs(crs).area / 1e6
    centre = frame.to_crs(crs).representative_point().to_crs(4326)
    frame["center_lat"], frame["center_lon"] = centre.y, centre.x
    print(f"computed area and centre for {len(frame)} units")
    return frame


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
    ap.add_argument("--tolerance", default="500", help='metres, or "auto"')
    ap.add_argument("--measure", type=float, nargs="+")
    a = ap.parse_args()
    iso = a.iso3.lower()
    levels, fine, crs = load(a.src, iso)
    levels = {n: measured(f, crs) for n, f in levels.items()}
    source = json.loads((a.src / "source.json").read_text("utf8"))
    x0, _, x1, _ = fine.total_bounds
    mm = FIGURE_MM / (x1 - x0)
    print(f"{iso}: {(x1 - x0) / 1e3:.0f} km wide, so 1 mm in a {FIGURE_MM} mm figure is {1 / mm / 1e3:.1f} km")
    tolerance = auto_tolerance(x1 - x0) if a.tolerance == "auto" else float(a.tolerance)
    for tol in a.measure or [tolerance]:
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
                  f"invalid {(~g.is_valid | g.is_empty).sum()}, gaps or overlaps: {not shapely.coverage_is_valid(g.values)}, "
                  f"worst area change {err:.1f}%")
            if not a.measure and a.out:
                a.out.mkdir(parents=True, exist_ok=True)
                (a.out / f"{iso}_adm{lvl}.geojson.gz").write_bytes(blob)


if __name__ == "__main__":
    main()
