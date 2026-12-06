"""Indonesia from BIG (Badan Informasi Geospasial), as a source folder for build_pack.py.

    python prepare_big.py KECAMATAN_PARQUET OUT_DIR

KECAMATAN_PARQUET: bataswilayah_kecamatan_<date>_clean.parquet from the idn-bnd project: BIG's kecamatan, release
2026-06-01, with invalid rings repaired and BPS codes (a1bps..a3bps) added from the BPS-Kemendagri relation table.
Needs geopandas, pyarrow and shapely 2.2 (coverage_clean).

1. Rows that share a BPS kecamatan code become one unit. BIG's undefined areas (TIPADM 999, no code) join the
   kecamatan they share the longest border with; those that touch none (islets) are dropped, with their area printed.
2. Borders that do not meet exactly are cleaned with build_pack.clean().
3. The coverage is pre-simplified at PRE_M, so build_pack.py works on millions of vertices rather than tens of millions;
   PRE_M is far below any tolerance a pack uses.
4. Kab/kota, province and country are merged from the kecamatan, so levels nest exactly.
5. Names are turned from Kemendagri capitals into the style of the previous pack: "KABUPATEN SIMEULUE" -> "Simeulue",
   "KOTA ADMINISTRASI JAKARTA SELATAN" -> "Kota Jakarta Selatan". Codes are "ID" + the BPS code, as before.

Writes OUT_DIR/idn_admin0.shp .. idn_admin3.shp (EPSG:4326) and OUT_DIR/source.json. Then:

    python build_pack.py idn OUT_DIR PACKS_DIR --tolerance 250
"""
import json
import re
import sys
import time
from pathlib import Path

import geopandas as gpd
import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).parent))
from build_pack import clean  # noqa: E402

CRS = "+proj=laea +lat_0=-2.5 +lon_0=118 +datum=WGS84 +units=m"
PRE_M = 10
KEEP = {"DKI", "DI"}  # abbreviations kept in capitals: DKI Jakarta, DI Yogyakarta
ROMAN = re.compile(r"^[IVXL]+$")
SOURCE = {
    "dataset": "https://big.go.id",
    "title": "Indonesia - Batas Wilayah Administrasi, BIG, release 2026-06-01",
    "source": "Badan Informasi Geospasial (BIG)",
    "license": "non-commercial use",
    "last_modified": "2026-06-01 00:00:00",
    "origin": "Badan Informasi Geospasial (BIG)",
    "origin_group": "BIG",
    "origin_url": "https://big.go.id",
    "origin_license": "Non-commercial use",
    "origin_date": "2026-06-01 00:00:00",
    "codes": "BPS codes (Statistics Indonesia), through the BPS-Kemendagri relation table",
}


def word(w):
    """One word in title case. Roman numerals and KEEP stay in capitals; a letter after an apostrophe stays small
    (Ma'u, Sa'dan); a letter after - / ( is capitalised (Tiro/Truseb)."""
    if w in KEEP or ROMAN.match(w):
        return w
    return re.sub(r"(^|[-/(])([a-z])", lambda m: m[1] + m[2].upper(), w.lower())


def title(name):
    name = name.strip().rstrip(".").replace('"', "'")
    return " ".join(word(w) for w in name.split())


def kabkota(name):
    """KABUPATEN X -> X, KOTA X -> Kota X; "ADMINISTRASI" (Jakarta) is dropped from both."""
    name = re.sub(r"^(KABUPATEN|KOTA) ADMINISTRASI ", r"\1 ", name.strip())
    name = re.sub(r"^KABUPATEN ", "", name)
    return title(name)


def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    t = time.time()
    k = gpd.read_parquet(src, columns=["geometry", "TIPADM", "a1bps", "a1name", "a2bps", "a2name", "a3bps", "a3name"])
    undefined = (k.TIPADM == 999) | k.a3bps.isna()
    k.loc[undefined, "a3bps"] = [f"undefined{i}" for i in range(undefined.sum())]
    k = k.dissolve("a3bps", as_index=False, aggfunc="first").to_crs(CRS)
    print(f"{len(k)} units, {undefined.sum()} of them undefined areas, read in {time.time() - t:.0f} s", flush=True)
    if not shapely.coverage_is_valid(k.geometry.values):
        k.geometry = clean(k.geometry.values)
    geoms, codes, idx = list(k.geometry.values), k.a3bps.values, k.sindex
    dropped = []
    for i in np.flatnonzero(k.a3bps.str.startswith("undefined").values):
        g = geoms[i]
        near = [j for j in idx.query(g, predicate="intersects") if not codes[j].startswith("undefined")]
        shared = {j: shapely.length(shapely.intersection(shapely.boundary(g), shapely.boundary(geoms[j]))) for j in near}
        shared = {j: v for j, v in shared.items() if v > 0}
        if not shared:
            dropped.append(shapely.area(g) / 1e6)
            continue
        j = max(shared, key=shared.get)
        geoms[j] = shapely.coverage_union_all([geoms[j], g])
    k.geometry = geoms
    k = k[~k.a3bps.str.startswith("undefined")].reset_index(drop=True)
    print(f"{undefined.sum() - len(dropped)} undefined areas joined a neighbour; {len(dropped)} touch none and are dropped "
          f"({sum(dropped):.1f} km2); {len(k)} kecamatan; coverage valid {shapely.coverage_is_valid(k.geometry.values)}", flush=True)
    t = time.time()
    k.geometry = shapely.coverage_simplify(k.geometry.values, PRE_M)
    print(f"pre-simplified at {PRE_M} m: {int(shapely.get_num_coordinates(k.geometry.values).sum()):,} vertices "
          f"({time.time() - t:.0f} s)", flush=True)
    k["adm0_pcode"], k["adm0_name"] = "IDN", "Indonesia"
    k["adm1_pcode"], k["adm1_name"] = "ID" + k.a1bps, k.a1name.map(title)
    k["adm2_pcode"], k["adm2_name"] = "ID" + k.a2bps, k.a2name.map(kabkota)
    k["adm3_pcode"], k["adm3_name"] = "ID" + k.a3bps, k.a3name.map(title)
    for lvl in range(4):
        cols = [c for n in range(lvl + 1) for c in (f"adm{n}_pcode", f"adm{n}_name")]
        if lvl == 3:
            frame = k[cols + ["geometry"]]
        else:
            parts = {c: p for c, p in k.groupby(f"adm{lvl}_pcode")}
            frame = gpd.GeoDataFrame([parts[c][cols].iloc[0] for c in parts],
                                     geometry=[shapely.coverage_union_all(p.geometry.values) for p in parts.values()], crs=CRS)
        frame.to_crs(4326).to_file(out / f"idn_admin{lvl}.shp", encoding="utf-8")
        print(f"adm{lvl}: {len(frame)} units", flush=True)
    (out / "source.json").write_text(json.dumps(SOURCE, indent=1, ensure_ascii=False) + "\n", "utf8")


if __name__ == "__main__":
    main()
