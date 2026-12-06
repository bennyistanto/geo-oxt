"""Write the catalogue the extension ships with: every area whose packs built cleanly, with sizes and checksums.

    python build_catalogue.py SURVEY_JSON REPORT_JSON BASE_URL OUT_JSON [--level-names METADATA_CSV] [--countries COUNTRIES_MD]

SURVEY_JSON: from split_fieldmaps.py. REPORT_JSON: from build_all.py, checked by check_packs.py. BASE_URL: where the
pack files are published, ending in "/". METADATA_CSV: global_admin_boundaries_metadata_latest.csv from HDX, for the
everyday names of levels (Province, District); used only for areas whose data comes from a COD with the same depth.
Areas that did not build, or built with problems that check_packs.py did not accept as minor, are left out. Those
accepted as minor carry a note. COUNTRIES_MD lists both, for people.
"""
import argparse
import csv
import json
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from check_packs import MAX_MISMATCH, MAX_OVERLAP_KM2  # noqa: E402

SOURCE = "FieldMaps edge-matched boundaries (humanitarian, international world view), from UN CODs and geoBoundaries"
LICENSE = "ODbL 1.0"
# Areas that build but cannot be drawn right, with the reason
LEFT_OUT = {"ata": "Surrounds the South Pole; simplified, its outline breaks in longitude and latitude (163 E to 35 W at 77.7 S)"}


def day(text):
    """YYYY-MM-DD from a date FieldMaps gives, or None where it has none (blank, NaT)."""
    m = re.match(r"\d{4}-\d{2}-\d{2}", text or "")
    return m[0] if m else None


def mb(size):
    return f"{size / 1e6:.1f} MB" if size >= 1e5 else f"{max(1, round(size / 1e3))} kB"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("survey", type=Path)
    ap.add_argument("report", type=Path)
    ap.add_argument("base_url")
    ap.add_argument("out", type=Path)
    ap.add_argument("--level-names", type=Path)
    ap.add_argument("--countries", type=Path)
    a = ap.parse_args()
    meta = {}
    if a.level_names:
        meta = {r["country_iso3"].lower(): r for r in csv.DictReader(a.level_names.open(encoding="utf-8-sig"))}
    survey = json.loads(a.survey.read_text("utf8"))
    report = json.loads(a.report.read_text("utf8"))
    countries, left = {}, []
    for key in sorted(survey):
        s, r = survey[key], report.get(key, {})
        if key in LEFT_OUT:
            left.append((s["name"], key, LEFT_OUT[key]))
            continue
        if r.get("status") not in ("built", "built, minor mismatches"):
            reason = r.get("reason") or "; ".join(r.get("problems", [])) or r.get("status") or "not built"
            if r.get("mismatch"):  # measured by check_packs.py: say how far off, against the limits
                n, w = max(r["mismatch"].items(), key=lambda x: (x[1]["invalid"], x[1]["overlap_km2"], x[1]["mismatch_share"]))
                reason = (f"adm{n}: " + (f"{w['invalid']} invalid shapes, " if w["invalid"] else "") +
                          f"{w['overlap_km2']} km2 of overlap, {100 * w['mismatch_share']:.2f}% of the border not meeting "
                          f"(limits: under {MAX_OVERLAP_KM2} km2 and {100 * MAX_MISMATCH:.1f}%)")
            left.append((s["name"], key, reason))
            continue
        m = meta.get(s.get("iso", key), {}) if s.get("group") == "COD" else {}
        levels = {}
        for n, p in sorted(r["packs"].items()):
            levels[n] = {"name": (m.get(f"admin_{n}_name") or None) if n != "0" else None, "units": p["units"],
                         "bytes": p["bytes"], "sha256": p["sha256"]}
        countries[key] = {"name": s["name"], "dataset": s.get("dataset"), "source": s.get("source"), "via": s.get("group"),
                          "updated": day(s.get("updated")),
                          "bbox": r["bbox"], "tolerance_m": r["tolerance_m"], "levels": levels}
        if r["status"] == "built, minor mismatches":
            worst = max(r["mismatch"].values(), key=lambda v: (v["overlap_km2"], v["mismatch_share"]))
            countries[key]["note"] = (f"Some borders do not meet exactly: at most {worst['overlap_km2']} km2 of overlap and "
                                      f"{100 * worst['mismatch_share']:.2f}% of the border length (check_packs.py).")
    out = {"about": "Areas Location Maps can download. Boundaries: " + SOURCE + ", " + LICENSE + ", simplified by "
                    "tools/build_pack.py. source: the agency behind an area's data; via: COD or geoBoundaries. "
                    "levels.name: the everyday name of a level, from HDX's global metadata, for COD areas only. "
                    "bytes and sha256: the published pack file.",
           "packs": {"base_url": a.base_url, "built": date.today().isoformat(), "source": SOURCE, "license": LICENSE},
           "countries": countries}
    a.out.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", "utf8")
    total = sum(v["bytes"] for c in countries.values() for v in c["levels"].values())
    print(f"{len(countries)} areas, {total / 1e6:.1f} MB of packs; {len(left)} left out")
    if a.countries:
        lines = ["# Countries", "",
                 f"Boundaries Location Maps can download, built on {out['packs']['built']} from {SOURCE} ({LICENSE}),",
                 "by `tools/split_fieldmaps.py` and `tools/build_all.py`, checked by `tools/check_packs.py`, listed by",
                 "`tools/build_catalogue.py`. Levels 0 to 3; level 0 alone means FieldMaps has no subnational data for the area.", "",
                 f"{len(countries)} areas, {total / 1e6:.1f} MB if all were downloaded.", "",
                 "| Area | Key | Levels | Download | From | Source update | Note |", "|---|---|---|---|---|---|---|"]
        for key, c in sorted(countries.items(), key=lambda x: x[1]["name"]):
            size = sum(v["bytes"] for v in c["levels"].values())
            levels = ", ".join(f"{n}" + (f" {v['name']}" if v["name"] else "") + f" ({v['units']})" for n, v in c["levels"].items() if n != "0")
            note = "Borders meet almost exactly; see the catalogue" if c.get("note") else ""
            lines.append(f"| {c['name']} | {key} | {levels or 'outline only'} | {mb(size)} | {c['via'] or 'FieldMaps (outline)'} | {c['updated'] or ''} | {note} |")
        lines += ["", "## Left out", "", "| Area | Key | Why |", "|---|---|---|"]
        lines += [f"| {name} | {key} | {reason.replace('|', '/')[:160]} |" for name, key, reason in left]
        a.countries.write_text("\n".join(lines) + "\n", "utf8")


if __name__ == "__main__":
    main()
