"""Build simplified boundary files for one country from files fetched by fetch_cod.py.

    python build_pack.py zmb SOURCE_DIR OUT_DIR [--tolerance 500 | --tolerance auto] [--measure 250 500 1000 2000]

Only the finest level is simplified, as one coverage so that neighbours keep identical borders. Coarser levels
are merged from it, so borders at every level coincide. Output is gzipped GeoJSON, one file per level.
--measure prints size and accuracy for several tolerances and writes nothing.

Levels are used down to the deepest one that nests by code. Invalid source shapes are repaired. A finest level whose
borders do not all meet is cleaned first (clean(): near vertices snapped, overlaps and thin gaps resolved), so that
simplifying cannot open gaps between neighbours, and again within 1 m after rounding. A unit that a cleaning would
shrink below half its area (an islet, or a sliver left by simplifying) keeps its own shape instead (give_back()).
check_packs.py then measures the result. An area that reaches a pole (Antarctica) is cleaned and simplified in lon/lat, with the tolerance in degrees.

Tolerance is the one GEOS uses: roughly the square root of the triangle areas removed, in metres. "auto" scales it
with the country: its width divided by AUTO_DIVISOR, rounded to 10 m, between 10 m and 2,000 m. Zambia gets 460 m, near
the 500 m chosen for it by measurement, with the same largest shift (0.21 mm in a 160 mm map); every country then has
about the same detail in a full-width map.
Needs geopandas and shapely 2.1 or later; cleaning a source whose borders do not meet needs shapely 2.2 (GEOS 3.14).
"""
import argparse
import gzip
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import shapely
import shapely.affinity

from check_packs import centre

DECIMALS = 4      # about 11 m of latitude, far below the tolerance
FIGURE_MM = 160   # width of a full-width figure on an A4 page, used to express errors in print
AUTO_DIVISOR = 2800
SNAP_M = (-1, 1, 10)  # snapping distances tried in turn when cleaning: GEOS's automatic one, then 1 m, then 10 m
GAP_M = 10            # gaps between neighbours narrower than this are filled when cleaning
MAX_LOSS = 0.5        # a cleaning that leaves any unit with less than half its area is rejected, see clean()
POLE_LAT = 89.9       # an area reaching this latitude (Antarctica) is simplified in lon/lat, see load()
M_PER_DEG = 111320    # metres per degree of latitude, to express a tolerance in degrees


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


def repaired(g):
    """g made valid, polygons only. GEOS's default repair keeps every edge, so neighbours still meet, but it refuses a
    shape that rounding collapsed in part to a line ("mixed-dimension"); then a repair that drops collapsed parts is
    tried, then rounding that keeps shapes valid, then a zero buffer. A repair must keep more than MAX_LOSS of the area:
    the default one can return a valid but empty shape (Chile's Aysen, 5,740 parts, one ring left with too few points)."""
    least = (1 - MAX_LOSS) * shapely.area(g)
    for fix in (shapely.make_valid, lambda x: shapely.make_valid(x, method="structure", keep_collapsed=False),
                lambda x: shapely.set_precision(x, 10 ** -DECIMALS), lambda x: shapely.buffer(x, 0)):
        try:
            out = polygonal(fix(g))
        except shapely.errors.GEOSException:
            continue
        if shapely.is_valid(out) and shapely.area(out) >= least:
            return out
    return polygonal(g)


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


def snapped(values, decimals=DECIMALS):
    """Geometry on the grid of DECIMALS places, valid. Every vertex is rounded on its own ("pointwise"), so a vertex
    that neighbours share stays shared; only a shape that rounding made invalid is repaired, and only that shape."""
    out = shapely.set_precision(values, 10 ** -decimals, mode="pointwise")
    bad = ~shapely.is_valid(out)
    if bad.any():
        out[bad] = [repaired(x) for x in out[bad]]
    other = ~np.isin(shapely.get_type_id(out), (3, 6))  # polygons only: a repair can leave lines or points
    if other.any():
        out[other] = [polygonal(x) for x in out[other]]
    return out


def load(src, iso):
    files = {int(p.stem[-1]): p for p in src.glob(f"{iso}_admin[0-9].shp")}
    levels = {n: gpd.read_file(p) for n, p in sorted(files.items())}
    top = nesting(levels)
    levels = {n: f for n, f in levels.items() if n <= top}
    _, south, _, north = levels[top].to_crs(4326).total_bounds
    # A shape that contains a pole cannot come back from a projection to lon/lat intact: its edge along the pole
    # collapses to a point. Such an area is cleaned and simplified in lon/lat, and measured in LAEA on the pole.
    polar = south <= -POLE_LAT or north >= POLE_LAT
    lon0, lat0 = (0.0, -90.0 if south <= -POLE_LAT else 90.0) if polar else centre(levels[top])
    crs = f"+proj=laea +lat_0={lat0:.4f} +lon_0={lon0:.4f} +datum=WGS84 +units=m"
    fine = levels[top].to_crs(4326 if polar else crs)
    bad = ~shapely.is_valid(fine.geometry.values)
    if bad.any():  # repair shapes that cross themselves. "linework" keeps every edge, so neighbours still meet
        fine.loc[bad, "geometry"] = [polygonal(g) for g in shapely.make_valid(fine.geometry.values[bad])]
        print(f"repaired {bad.sum()} invalid source shapes")
    if not shapely.coverage_is_valid(fine.geometry.values):
        km, share, overlap = borders(fine.geometry.values)
        print(f"source borders: {km:.2f} km do not meet exactly ({100 * share:.4f}% of border), overlap {overlap:.4f} km2")
        fine = fine.set_geometry(gpd.GeoSeries(clean(fine.geometry.values, 1 / M_PER_DEG if polar else 1.0),
                                               index=fine.index, crs=fine.crs))
    return levels, fine, crs


def clean(geoms, metre=1.0):
    """A coverage whose neighbours share identical borders: near vertices snapped together, overlaps given to the
    neighbour with the longest common border, gaps narrower than GAP_M filled. Needs shapely 2.2 (GEOS 3.14). The
    snapping distance grows until the coverage is valid; a source that stays invalid is built anyway, and
    check_packs.py measures the result. metre is one metre in the units of geoms.

    An attempt that leaves a unit with less than MAX_LOSS of its area is rejected: with a fixed snapping distance,
    GEOS 3.14 can erase whole valid units (measured on BIG's Indonesia: two 600 to 1,200 km2 kecamatan gone at 1 m,
    none at automatic snapping). If every attempt is rejected, the source is built as it is."""
    if not hasattr(shapely, "coverage_clean"):
        print("coverage_clean needs shapely 2.2: building the source as it is")
        return geoms
    before = shapely.area(geoms)
    kept = None
    for snap in SNAP_M:
        out = shapely.coverage_clean(geoms, snapping_distance=snap if snap < 0 else snap * metre, gap_width=GAP_M * metre)
        out = np.array([polygonal(g) for g in out], dtype=object)
        lost = (before - shapely.area(out)) > MAX_LOSS * before
        if lost.any():
            print(f"cleaning with snapping {snap:g} rejected: {lost.sum()} units would lose over {MAX_LOSS:.0%} of their area")
            continue
        kept = (snap, out)
        if shapely.coverage_is_valid(out):
            break
    if kept is None:
        print("every cleaning was rejected: building the source as it is")
        return geoms
    snap, out = kept
    moved = np.abs(shapely.area(out) - before)
    print(f"cleaned the coverage (snapping {'automatic' if snap < 0 else f'{snap:g} m'}, gaps under {GAP_M:g} m filled): "
          f"valid {shapely.coverage_is_valid(out)}, area moved {moved.sum() / 1e6:.4f} km2, at most {moved.max() / 1e6:.4f} km2 in one unit")
    return out


def give_back(before, after):
    """Units a cleaning shrank below half their area (tiny islands and slivers, see clean()) get their shape from before
    it back, and that shape is cut out of the neighbours that took it over, so the two do not overlap. Returns the new
    shapes and which units were given back."""
    lost = shapely.area(after) < (1 - MAX_LOSS) * shapely.area(before)
    out = after.copy()
    out[lost] = before[lost]
    tree = shapely.STRtree(after)
    for i in np.flatnonzero(lost):
        for j in tree.query(before[i], predicate="intersects"):
            if not lost[j]:
                out[j] = polygonal(shapely.difference(out[j], before[i]))
    return out, lost


def simplify(fine, tol):
    """Simplified geometry per level, in lon/lat, rounded. Rounding is identical for shared vertices."""
    out, top = {}, max(int(c[3]) for c in fine.columns if c.startswith("adm") and c.endswith("_pcode"))
    g, polar = fine.copy(), fine.crs.is_geographic  # polar: fine is already in lon/lat, see load()
    g.geometry = shapely.coverage_simplify(fine.geometry.values, tol / M_PER_DEG if polar else tol)
    ll = g if polar else g.to_crs(4326)
    if not polar:
        ll.geometry = antimeridian(ll.geometry.values)
    # Snap to the grid of DECIMALS places, keeping every shape valid; neighbours snap their shared vertices alike
    simple = ll.geometry.values.copy()
    ll.geometry = snapped(simple)
    gone = shapely.is_empty(ll.geometry.values)
    if gone.any():
        # A unit smaller than the tolerance can vanish in simplifying, and one smaller than the grid in rounding. It
        # keeps its own shape rather than being lost: simplified if anything is left of it, rounded finer if needed.
        source = simple[gone].copy()
        empty = shapely.is_empty(source)
        if empty.any():
            source[empty] = fine.geometry.values[gone][empty] if polar else antimeridian(fine.geometry.to_crs(4326).values[gone][empty])
        own = snapped(source)
        still = shapely.is_empty(own)
        own[still] = snapped(source[still], 6)
        ll.loc[gone, "geometry"] = own
        print(f"kept {gone.sum()} units that simplifying or rounding removed: {', '.join(map(str, ll.loc[gone, f'adm{top}_pcode']))}")
    if not shapely.coverage_is_valid(ll.geometry.values) and hasattr(shapely, "coverage_clean"):
        # Rounding can make a few shapes invalid; repairing one adds nodes its neighbours lack. Snapping within 1 m
        # gives the neighbours those nodes too. The few vertices this adds can lie off the grid of DECIMALS places.
        # A unit the cleaning shrinks below half its area keeps its shape from before, cut out of its neighbours.
        before = ll.geometry.values.copy()
        after = np.array([polygonal(x) for x in shapely.coverage_clean(before, snapping_distance=1 / M_PER_DEG, gap_width=0)], dtype=object)
        after, lost = give_back(before, after)
        if lost.any():
            print(f"kept the shape from before the last cleaning for {lost.sum()} units: "
                  f"{', '.join(map(str, ll.loc[lost, f'adm{top}_pcode']))}")
        bad = ~shapely.is_valid(after)
        after[bad] = [repaired(x) for x in after[bad]]
        ll.geometry = after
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
        # a union of borders that nearly meet can come out invalid: repaired. Not rounded again: its vertices are those
        # of the finest level, already on the grid, and rounding the few off it could break the borders again
        merged = shapely.from_wkb(shapely.to_wkb(out[lvl].values))
        bad = ~shapely.is_valid(merged)
        merged[bad] = [repaired(x) for x in merged[bad]]
        out[lvl] = gpd.GeoSeries(merged, index=out[lvl].index, crs=4326)
    return out


def measured(frame, crs):
    """Area (km2) and centre of each unit, for sources without area_sqkm, center_lat and center_lon."""
    if {"area_sqkm", "center_lat", "center_lon"} <= set(frame.columns):
        return frame
    frame = frame.copy()
    projected = frame.to_crs(crs).make_valid()  # a shape around a pole projects with a slit, which this removes
    frame["area_sqkm"] = projected.area / 1e6
    centre = projected.representative_point().to_crs(4326)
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
    fine = fine.to_crs(crs)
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
    x0, _, x1, _ = fine.to_crs(crs).total_bounds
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
