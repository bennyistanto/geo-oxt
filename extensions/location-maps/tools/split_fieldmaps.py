"""Split FieldMaps' global edge-matched boundaries into one source folder per country, for build_all.py.

    python split_fieldmaps.py ADM3_GPKG SOURCE_ROOT SURVEY_JSON [--only zmb idn ...]

ADM3_GPKG: adm3_polygons.gpkg from https://fieldmaps.io/data (humanitarian, international world view), unzipped.
Every area FieldMaps lists becomes SOURCE_ROOT/<key>/<key>_admin<n>.shp for n = 0 up to its deepest level (at most 3),
with source.json, in the layout fetch_cod.py writes, so build_all.py and build_pack.py work on it unchanged.

- key: the ISO 3166 alpha-3 code in lower case, or FieldMaps' own code (esp_2, Canary Islands) where one ISO code
  covers several areas.
- Levels: down to FieldMaps' src_lvl, at most 3. Deeper columns that FieldMaps fills with the level above are not used.
  Areas without subnational data get the country outline only (small islands, most territories).
- Names: FieldMaps' adm{n}_name; for areas of unsettled sovereignty, which have none, adm0_name1.
- Codes: the source's own code (UNOCHA's P-code, or the geoBoundaries ID) when every unit of the level has one and they
  are unique in the area; otherwise FieldMaps' ID, which always is.
- Coarser levels are merged from the finest, so borders coincide; FieldMaps' layers are edge-matched, so neighbours
  meet exactly and countries meet each other.
SURVEY_JSON lists every area: name, levels with unit counts, codes used, source, dates. Licence: ODbL 1.0.
"""
import argparse
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import shapely

PAGE = "https://fieldmaps.io/data"
LICENSE = "ODbL 1.0"  # short: it goes on the credit line of every map
MAX_LEVEL = 3


def codes(area, lvl):
    """The code column for a level: the source's own code if complete and unique, else FieldMaps' ID."""
    per_unit = area.drop_duplicates(f"adm{lvl}_id")
    src = per_unit[f"adm{lvl}_src"]
    if src.notna().all() and src.is_unique:
        return area[f"adm{lvl}_src"], "source"
    return area[f"adm{lvl}_id"], "fieldmaps"


def merge(frame, key):
    try:
        return frame.dissolve(key, method="coverage", as_index=False)
    except shapely.errors.GEOSException:
        return frame.dissolve(key, method="unary", as_index=False)


def text(v):
    return None if v is None or (isinstance(v, float) and pd.isna(v)) else str(v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("gpkg", type=Path)
    ap.add_argument("root", type=Path)
    ap.add_argument("survey", type=Path)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    world = gpd.read_file(a.gpkg)
    print(f"{len(world)} units in {world['adm0_id'].nunique()} areas", flush=True)
    per_iso = world.drop_duplicates("adm0_id").groupby("iso_3").size()
    survey = json.loads(a.survey.read_text("utf8")) if a.survey.exists() else {}
    for adm0_id, area in world.groupby("adm0_id", sort=True):
        first = area.iloc[0]
        iso = str(first["iso_3"]).lower()
        key = iso if per_iso[first["iso_3"]] == 1 else str(first["adm0_src"]).lower()
        if a.only and key not in a.only:
            continue
        depth = 0 if pd.isna(first["src_lvl"]) else min(MAX_LEVEL, int(first["src_lvl"]))
        out = a.root / key
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob(f"{key}_admin*"):
            old.unlink()
        if area["adm0_name"].isna().all():  # areas of unsettled sovereignty have their name in adm0_name1 only
            area = area.assign(adm0_name=area["adm0_name1"])
            first = area.iloc[0]
        cols, kinds = {}, {}
        for lvl in range(depth + 1):
            if lvl == 0:
                cols["adm0_pcode"], kinds[0] = pd.Series(key.upper(), index=area.index), "fieldmaps"
            else:
                cols[f"adm{lvl}_pcode"], kinds[lvl] = codes(area, lvl)
            cols[f"adm{lvl}_name"] = area[f"adm{lvl}_name"].fillna("").astype(str)
        fine = gpd.GeoDataFrame(cols, geometry=area.geometry.values, crs=world.crs)
        units = {}
        for lvl in range(depth, -1, -1):
            keep = [c for c in fine.columns if c != "geometry" and int(c[3]) <= lvl]
            level = merge(fine[keep + ["geometry"]], f"adm{lvl}_pcode")
            level.to_file(out / f"{key}_admin{lvl}.shp", encoding="utf-8", engine="pyogrio")
            units[str(lvl)] = len(level)
        group = text(first["src_grp"])
        origin = text(first["src_name"])
        via = {"COD": "UNOCHA", "geoBoundaries": "geoBoundaries"}.get(group)
        named = f", {origin} ({via})" if origin and via else ""
        if via and f"({via})" in origin:  # the agency is UNOCHA itself (Syria): not named twice
            named = f", {origin}"
        source = "FieldMaps" + named + ", U.S. Department of State, OpenStreetMap"
        meta = {"dataset": PAGE, "title": f"{first['adm0_name']} - FieldMaps edge-matched boundaries (humanitarian)",
                "source": source, "license": LICENSE, "last_modified": text(first["wld_update"]) or "",
                "origin": origin, "origin_group": group, "origin_url": text(first["src_url"]),
                "origin_license": text(first["src_lic"]), "origin_date": text(first["src_date"])}
        (out / "source.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), "utf8")
        survey[key] = {"name": str(first["adm0_name"]), "iso": iso, "fieldmaps_id": adm0_id, "status": text(first["status_nm"]),
                       "levels": units, "codes": {str(k): v for k, v in kinds.items()}, "group": group,
                       "source": origin, "dataset": text(first["src_url"]) or PAGE, "updated": text(first["src_update"]),
                       "src_lvl": None if pd.isna(first["src_lvl"]) else int(first["src_lvl"])}
        print(f"{key:6} {str(first['adm0_name'])[:34]:34} levels {units} codes {kinds}", flush=True)
    a.survey.write_text(json.dumps(survey, indent=1, ensure_ascii=False), "utf8")


if __name__ == "__main__":
    main()
