"""List every COD-AB country on HDX with what fetch_cod.py would download for it, without downloading boundaries.

    python survey_cod.py METADATA_CSV OUT_JSON

METADATA_CSV is global_admin_boundaries_metadata_latest.csv from https://data.humdata.org/dataset/cod-ab-global.
For each country this reads the HDX dataset description and the index of its shapefile zip (a few kB, by range
requests), and records the levels found and the bytes each level would transfer. Standard library only.
"""
import argparse
import csv
import json
import re
import sys
import time
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from fetch_cod import PARTS, RemoteIndex, get  # noqa: E402


def survey(iso):
    meta = json.loads(get(f"https://data.humdata.org/api/3/action/package_show?id=cod-ab-{iso}")[0])["result"]
    shp = [x for x in meta["resources"] if x.get("format") == "SHP"]
    if not shp:
        return {"error": "no SHP resource", "formats": sorted({x.get("format") or "" for x in meta["resources"]})}
    remote = RemoteIndex(shp[0]["url"])
    levels = {}
    for info in zipfile.ZipFile(remote).infolist():
        m = re.fullmatch(rf"{iso}_admin(\d)\.({'|'.join(PARTS)})", info.filename.rsplit("/", 1)[-1])
        if m:
            lv = levels.setdefault(m[1], {"bytes": 0, "files": 0})
            lv["bytes"] += info.compress_size
            lv["files"] += 1
    return {"dataset": f"https://data.humdata.org/dataset/{meta['name']}", "file": shp[0]["name"], "zip_bytes": remote.size,
            "index_bytes": remote.got, "last_modified": meta.get("last_modified"), "license": meta.get("license_title"),
            "source": meta.get("dataset_source"), "levels": levels}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("metadata", type=Path)
    ap.add_argument("out", type=Path)
    a = ap.parse_args()
    rows = list(csv.DictReader(a.metadata.open(encoding="utf-8-sig")))
    out = json.loads(a.out.read_text("utf8")) if a.out.exists() else {}  # resume
    for r in rows:
        iso = r["country_iso3"].lower()
        if iso in out and "error" not in out[iso]:
            continue
        try:
            found = survey(iso)
        except Exception as exc:
            found = {"error": f"{type(exc).__name__}: {exc}"}
        found["name"] = r["country_name"]
        found["metadata"] = {k: r[k] for k in r if k.startswith(("admin_", "date_", "version", "source"))}
        out[iso] = found
        a.out.write_text(json.dumps(out, indent=1, ensure_ascii=False), "utf8")
        size = sum(v["bytes"] for v in found.get("levels", {}).values()) / 1e6
        print(f"{iso} {r['country_name'][:30]:30} {found.get('error') or f'levels {sorted(found['levels'])}, {size:7.1f} MB'}", flush=True)
        time.sleep(0.5)  # be gentle with HDX


if __name__ == "__main__":
    main()
