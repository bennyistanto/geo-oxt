"""Fetch and build the packs of every country that survey_cod.py found, and record how each one went.

    python build_all.py SURVEY_JSON SOURCE_ROOT OUT_DIR REPORT_JSON [--max-level 3] [--workers 4] [--only zmb ...]

SOURCE_ROOT/<iso> keeps the fetched shapefiles (outside the repository: they are large). OUT_DIR receives the packs.
Indonesia's source folder is written by prepare_big.py (BIG), not fetched; it is built at TOLERANCE["idn"].
REPORT_JSON records, per country, the levels built, the tolerance, the checks build_pack.py printed, and the size,
SHA-256 and extent of every pack. Countries already built are skipped, so the run can be resumed.
"""
import argparse
import gzip
import hashlib
import json
import re
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
lock = threading.Lock()
# Areas built at a fixed tolerance rather than "auto" (width / 2800). Indonesia comes from BIG (prepare_big.py) and is
# drawn down to kecamatan in maps 25 km wide; "auto" gives it 1,810 m, which makes those maps crude. 250 m was chosen
# by comparing 2,000 to 25 m on Jakarta, Sleman, Bali and the whole country.
TOLERANCE = {"idn": "250"}


def bbox(path):
    """(west, south, east, north) of a pack, from its coordinates."""
    lons, lats = [], []

    def walk(c):
        if isinstance(c[0], (int, float)):
            lons.append(c[0])
            lats.append(c[1])
        else:
            for x in c:
                walk(x)

    for f in json.loads(gzip.decompress(path.read_bytes()))["features"]:
        walk(f["geometry"]["coordinates"])
    return [round(min(lons), 4), round(min(lats), 4), round(max(lons), 4), round(max(lats), 4)]


def run(args, log):
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, encoding="utf8", errors="replace")
    log.append(f"$ {' '.join(map(str, args[:2]))} ...\n{r.stdout}{r.stderr}")
    return r.returncode == 0, r.stdout + r.stderr


def one(iso, entry, src_root, out, max_level):
    levels = sorted(int(n) for n in entry.get("levels", {}) if int(n) <= max_level)
    if 0 not in levels:
        return {"status": "skipped", "reason": f"levels on HDX: {sorted(entry.get('levels', {}))}"}
    src, log = src_root / iso, []
    if not (src / "source.json").exists() or any(not (src / f"{iso}_admin{n}.shp").exists() for n in levels):
        ok, text = run([HERE / "fetch_cod.py", iso, src, "--levels", *levels], log)
        if not ok:
            return {"status": "fetch failed", "reason": text.strip().splitlines()[-1] if text.strip() else "?", "log": log}
    for old in src.glob(f"{iso}_admin[0-9].*"):  # only the wanted levels, as build_pack takes every file it finds
        if int(old.name[len(iso) + 6]) > max_level:
            old.unlink()
    ok, text = run([HERE / "build_pack.py", iso, src, out, "--tolerance", TOLERANCE.get(iso, "auto")], log)
    if not ok:
        return {"status": "build failed", "reason": text.strip().splitlines()[-1] if text.strip() else "?", "log": log}
    tol = re.search(r"tolerance (\d+) m", text)
    checks = re.findall(r"adm(\d): +(\d+) units.*?invalid (\d+), gaps or overlaps: (\w+), worst area change ([\d.]+)%", text)
    moved = re.search(r"max (\d+) m \(([\d.]+) mm in print\)", text)
    packs = {}
    for n in sorted({int(c[0]) for c in checks}):  # the levels build_pack.py wrote: deeper ones may not nest
        path = out / f"{iso}_adm{n}.geojson.gz"
        blob = path.read_bytes()
        packs[str(n)] = {"bytes": len(blob), "sha256": hashlib.sha256(blob).hexdigest()}
    for n, units, invalid, gaps, area in checks:
        packs[n].update(units=int(units), invalid=int(invalid), gaps=gaps == "True", worst_area_change=float(area))
    problems = [f"adm{n}: {v['invalid']} invalid" for n, v in packs.items() if v.get("invalid")]
    problems += [f"adm{n}: gaps or overlaps" for n, v in packs.items() if v.get("gaps")]
    return {"status": "built" if not problems else "built with problems", "problems": problems,
            "tolerance_m": float(tol[1]) if tol else None, "max_shift_mm": float(moved[2]) if moved else None,
            "bbox": bbox(out / f"{iso}_adm0.geojson.gz"), "packs": packs, "log": log}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("survey", type=Path)
    ap.add_argument("src_root", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("report", type=Path)
    ap.add_argument("--max-level", type=int, default=3)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    survey = json.loads(a.survey.read_text("utf8"))
    report = json.loads(a.report.read_text("utf8")) if a.report.exists() else {}
    a.out.mkdir(parents=True, exist_ok=True)
    todo = [iso for iso in sorted(survey) if (not a.only or iso in a.only) and not str(report.get(iso, {}).get("status", "")).startswith("built")
            and "error" not in survey[iso]]

    def job(iso):
        try:
            result = one(iso, survey[iso], a.src_root, a.out, a.max_level)
        except Exception as exc:
            result = {"status": "error", "reason": f"{type(exc).__name__}: {exc}"}
        with lock:
            report[iso] = result
            a.report.write_text(json.dumps(report, indent=1, ensure_ascii=False), "utf8")
            print(f"{iso} {result['status']:20} {result.get('reason') or '; '.join(result.get('problems', [])) or ''}", flush=True)

    with ThreadPoolExecutor(a.workers) as pool:
        list(pool.map(job, todo))


if __name__ == "__main__":
    main()
