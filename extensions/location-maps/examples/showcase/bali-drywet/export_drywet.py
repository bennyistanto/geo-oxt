"""Write Bali's dry and wet record from drywet-explorer as CSV tables, for the Calc dashboard.

    python export_drywet.py PATH/TO/drywet-explorer/site/data

Needs numpy (miniforge's python has it; LibreOffice's does not). Takes about 40 s.

Reads the files the drywet-explorer site loads (its pipeline/step3_export.py and steps 4 to 9 describe them) and
changes nothing in them. Units are Bali, its 9 kabupaten and kota, and its 57 kecamatan. Writes, beside this script:

    data/units.csv           the units: level, Location Maps code, name, parent, cells (all touched), cell area
    data/layers.csv          the 12 index layers (SPI, SPEI, EDDI x 1, 3, 6, 12 months) and their dry sign
    data/slots.csv           what each slot of each map mode means, dry to wet
    data/means.csv.gz        each unit's mean index, 12 layers, every month from 1950-01
    data/shares_<mode>.csv.gz  zonal statistics from 1970-01: the share of each unit's cell area in each slot, in whole
                             percent, for mode class, howlong, status, pattern (12 layers each) and driver (4 accumulations);
                             pattern also stores its historical share on each side (hd, hw), which the site's totals leave out
    data/events.csv          every event of every unit and layer (WMO-No. 1090 section 6.1, found by drywet-explorer)
    data/trend.csv           annual-mean trend per unit and layer from 1970, computed as the site's page does
    data/enso.csv            RONI, ONI and phase per month; data/enso_episodes.csv the episodes

Zonal statistics follow drywet-explorer: every land cell a unit's polygon touches, each at its full area
(site/data/members, cell_area). A share table stores the slots on either side of the middle; the middle slot (near
normal, no event, no pattern, none) is whatever is left, so it is not stored. "na" is the share with no value.

Codes are those of Location Maps (ID + the BPS code). Kecamatan have no code in drywet-explorer, so they are matched by
name inside their kabupaten; the script stops if any does not match.
"""
import csv
import gzip
import json
import math
import re
import sys
import time
from array import array
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE / "data"
PACKS = HERE.parents[2] / "packs"
PROVINCE = "51"
INDICES, SCALES = ("spi", "spei", "eddi"), (1, 3, 6, 12)
LAYERS = [f"{i}{s:02d}" for i in INDICES for s in SCALES]
SHARES_FROM = 240  # month position of 1970-01: share tables start here (owner's choice, 2026-12-07)
TREND_FROM = 240  # the site's trend uses years outside the less reliable periods: from 1970 in Bali (no step_1984)

# Slots run from the driest (1) to the wettest; the middle one is not stored. Each map mode below says which slot a
# stored code goes to. 0 = no value ("na"), MIDDLE = the middle slot, MIXED = driver's dry-on-one, wet-on-another.
MIDDLE, MIXED, NA = -1, -2, 0
STATES = ["new", "deepening", "persisting", "easing", "ended"]  # status.json
BINS = ["1-2 months", "3-5 months", "6-11 months", "12-23 months", "24+ months"]  # status.json bins 0 to 4
STATE_SLOT = {"deepening": 1, "persisting": 2, "new": 3, "easing": 4, "ended": 5}  # dry side, in the site's legend order
PATTERN_WORD = {1: "new", 2: "consecutive", 3: "intensifying", 4: "persistent", 5: "diminishing", 6: "sporadic",
                7: "oscillating", 8: "historical"}  # drywet-explorer palette.js, by |category|
PATTERN_SLOT = {3: 1, 4: 1, 2: 2, 1: 3, 5: 4, 6: 5, 7: 5, 8: 5}  # grouped to 5 per side: a proposal
PATTERN_LABEL = {1: "intensifying or persistent", 2: "consecutive", 3: "new", 4: "diminishing",
                 5: "sporadic, oscillating or historical"}
# map legend words: one line in a quarter of the legend at 7 pt (about 25 letters); the share table keeps PATTERN_LABEL
PATTERN_SHORT = {1: "intensifying", 2: "consecutive", 3: "new", 4: "diminishing", 5: "sporadic"}
# palette.js groups 0 to 3 (rain and demand, rain alone, demand alone, balance only), in the site's legend words
DRIVER_LABEL = {"dry": ["rain deficit and high demand", "rain deficit, demand not high", "high demand, rainfall not low",
                        "water balance only"],
                "wet": ["excess rain and low demand", "excess rain, demand not low", "low demand, rainfall not high",
                        "water balance only"]}
DRIVER_SHORT = ["rain and demand", "rain", "demand", "balance only"]
CLASS_RANGE = {"spi": ["-2 or less", "-2 to -1.5", "-1.5 to -1", "-1 to 1", "1 to 1.5", "1.5 to 2", "2 or more"],
               # EDDI: the guide's percentile bounds, as the site's legend gives them
               "eddi": ["percentile 98 or more", "percentile 95 to 98", "percentile 90 to 95", "percentile 80 to 90",
                        "percentile 70 to 80", "percentile 30 to 70", "percentile 20 to 30", "percentile 10 to 20",
                        "percentile 5 to 10", "percentile 2 to 5", "percentile below 2"]}


def side_words(index):
    return ("High demand", "Low demand") if index == "eddi" else ("Dry", "Wet")


def class_map(layer):
    """{code: slot} and slot labels for a class layer: SPI and SPEI have 7 classes, dry first; EDDI 11, wet first."""
    classes = layer["classes"]
    n = len(classes)
    if layer["index"] == "eddi":  # codes 1..11 run EW4 (lowest demand) to ED4: the driest slot is code 11
        slot = {c["code"]: n + 1 - c["code"] for c in classes}
        label = {n + 1 - c["code"]: ("Normal demand" if c["side"] == "normal" else
                                      f"{'High' if c['side'] == 'dry' else 'Low'} demand, {c['label']}") for c in classes}
    else:
        slot = {c["code"]: c["code"] for c in classes}
        label = {c["code"]: c["label"][0].upper() + c["label"][1:] for c in classes}
    mid = (n + 1) // 2
    return {**{c: (MIDDLE if s == mid else s) for c, s in slot.items()}, 0: NA}, label, n, mid


def status_maps():
    """How long and status from the status byte: 0 no value, 1 no event, else 2 + side * 25 + state * 5 + bin."""
    howlong, status = {0: NA, 1: MIDDLE}, {0: NA, 1: MIDDLE}
    for code in range(2, 52):
        k = code - 2
        side, state, b = k // 25, STATES[(k % 25) // 5], k % 5
        if state == "ended":  # no event running this month
            howlong[code] = MIDDLE
        else:
            howlong[code] = 5 - b if side == 0 else 7 + b
        status[code] = STATE_SLOT[state] if side == 0 else 12 - STATE_SLOT[state]
    return howlong, status


def pattern_map():
    """Hot spot byte: 0 no result, else category + 9; category 1 to 8 is a dry cluster, -1 to -8 a wet one."""
    m = {0: NA, 9: MIDDLE}
    for k, s in PATTERN_SLOT.items():
        m[9 + k], m[9 - k] = s, 12 - s
    return m


def driver_map():
    """Driver byte: 0 no value, else 1 + spi + 3 * spei + 9 * eddi, each 0 neither, 1 dry side, 2 wet side."""
    m = {0: NA}
    for code in range(1, 28):
        k = code - 1
        spi, spei, eddi = k % 3, (k // 3) % 3, k // 9
        g = lambda v: 0 if spi == v and eddi == v else 1 if spi == v else 2 if eddi == v else 3 if spei == v else -1
        dry, wet = g(1), g(2)
        m[code] = MIXED if dry >= 0 and wet >= 0 else dry + 1 if dry >= 0 else 9 - wet if wet >= 0 else MIDDLE
    return m


def values(path, scale, missing, columns, column):
    """One column of a little-endian int16 [month, unit] table, as floats with None for missing."""
    raw = array("h", gzip.open(path).read())
    if sys.byteorder != "little":
        raw.byteswap()
    months = len(raw) // columns
    return [None if raw[m * columns + column] == missing else raw[m * columns + column] / scale for m in range(months)]


def norm(name):
    return re.sub(r"[^a-z]", "", name.lower())


def month_label(first, m):
    y0, m0 = int(first[:4]), int(first[5:])
    y, mo = divmod(m0 - 1 + m, 12)
    return f"{y0 + y}-{mo + 1:02d}"


def gz_writer(path):
    return gzip.open(path, "wt", encoding="utf8", newline="")


class Cells:
    """The drawn cells of Bali's units and their areas, and the zonal share of each stored code per unit and month."""

    def __init__(self, data, units, n_drawn):
        self.data, self.n = data, n_drawn
        area = np.frombuffer(gzip.open(data / "cell_area.f32.gz").read(), dtype="<f4").astype(np.float64)
        lists = {}
        for level in (1, 2, 3):
            a = np.frombuffer(gzip.open(data / "members" / f"adm{level}.u32.gz").read(), dtype="<u4")
            k = int(a[0])
            lists[level] = (a[1:k + 2], a[k + 2:])
        cells = []
        for u in units:
            off, flat = lists[u["level"]]
            cells.append(flat[off[u["site_id"] - 1]:off[u["site_id"]]])
        self.all = np.unique(np.concatenate(cells))
        where = {c: i for i, c in enumerate(self.all)}
        self.index = [np.array([where[c] for c in cs]) for cs in cells]
        self.weight = [area[cs] / area[cs].sum() for cs in cells]
        self.count = [len(cs) for cs in cells]
        self.km2 = [float(area[cs].sum()) for cs in cells]

    def codes(self, maps, first):
        """(months from `first`, Bali cells) uint8 from a layer's decade files."""
        months = max(int(d["first_month"]) + int(d["months"]) for d in maps.values())
        out = np.zeros((months - first, len(self.all)), dtype=np.uint8)
        for d in maps.values():
            f0, nm = int(d["first_month"]), int(d["months"])
            if f0 + nm <= first:
                continue
            raw = np.frombuffer(gzip.open(self.data / d["file"]).read(), dtype=np.uint8).reshape(nm, self.n)
            lo = max(first, f0)
            out[lo - first:f0 + nm - first] = raw[lo - f0:, self.all]
        return out

    def shares(self, codes, mapping, columns):
        """(units, months, columns) shares; `mapping` sends each code to a column name in `columns`, or None."""
        matrix = np.zeros((256, len(columns)))
        for code, col in mapping.items():
            if col is not None:
                matrix[code, columns.index(col)] = 1.0
        out = np.zeros((len(self.index), codes.shape[0], len(columns)))
        for u, (idx, w) in enumerate(zip(self.index, self.weight)):
            sub = codes[:, idx]
            per_code = np.zeros((codes.shape[0], 256))
            for c in np.unique(sub):
                per_code[:, c] = ((sub == c) * w).sum(axis=1)
            out[u] = per_code @ matrix
        return out


def theil_sen_mk(years, vals):
    """The site's trend (site/index.md): Theil-Sen slope, Mann-Kendall S with z continuity-corrected, no tie term."""
    n = len(vals)
    slopes, s = [], 0
    for i in range(n - 1):
        for j in range(i + 1, n):
            slopes.append((vals[j] - vals[i]) / (years[j] - years[i]))
            d = vals[j] - vals[i]
            s += (d > 0) - (d < 0)
    slope = float(np.median(slopes))
    sd = math.sqrt(n * (n - 1) * (2 * n + 5) / 18)
    z = (s - 1) / sd if s > 0 else (s + 1) / sd if s < 0 else 0.0
    p = 2 * (1 - 0.5 * (1 + math.erf(abs(z) / math.sqrt(2))))
    return slope, s, z, p


def main(data):
    t0 = time.time()
    meta = json.loads((data / "meta.json").read_text("utf8"))
    first, months = meta["period"][0], meta["months"]
    adm1 = json.loads((data / "units_adm1.json").read_text("utf8"))
    adm2 = {u["id"]: u for u in json.loads((data / "units_adm2.json").read_text("utf8"))}
    adm3 = {u["id"]: u for u in json.loads((data / "units_adm3.json").read_text("utf8"))}
    bali = next(u for u in adm1 if u["code"] == PROVINCE)
    pid = str(bali["id"])
    kab, kec = meta["children"][pid], meta["children3"][pid]

    lm3 = [f["properties"] for f in json.load(gzip.open(PACKS / "idn_adm3.geojson.gz", "rt", encoding="utf8"))["features"]]
    by_name = {(p["adm2_code"], norm(p["name"])): p for p in lm3 if p["code"].startswith("ID" + PROVINCE)}

    units = [{"level": 1, "code": "ID" + PROVINCE, "name": bali["name"], "parent": "", "site_id": bali["id"], "pos": 0,
              "site": bali}]
    units += [{"level": 2, "code": "ID" + adm2[i]["code"], "name": adm2[i]["name"], "parent": "ID" + PROVINCE,
               "site_id": i, "pos": k, "site": adm2[i]} for k, i in enumerate(kab)]
    missing = []
    for k, i in enumerate(kec):
        u = adm3[i]
        p = by_name.get(("ID" + adm2[u["adm2_id"]]["code"], norm(u["name"])))
        if p is None:
            missing.append(u["name"])
            continue
        units.append({"level": 3, "code": p["code"], "name": p["name"], "parent": p["adm2_code"], "site_id": i, "pos": k,
                      "site": u})
    if missing:
        raise SystemExit(f"kecamatan without a Location Maps code: {missing}")
    OUT.mkdir(exist_ok=True)

    # means: every unit, 12 layers, every month
    enc = {1: meta["encoding"], 2: meta["encoding_adm2"], 3: meta["encoding_adm3"]}
    mean = {}
    for layer in LAYERS:
        for u in units:
            e = enc[u["level"]]
            if u["level"] == 1:
                path, cols = data / "adm1" / f"{layer}_mean.i16.gz", e["n_units"]
                col = bali["id"] - 1
            else:
                path = data / f"adm{u['level']}" / layer / f"{pid}_mean.i16.gz"
                cols, col = (len(kab) if u["level"] == 2 else len(kec)), u["pos"]
            mean[(u["code"], layer)] = values(path, e["mean_scale"], e["mean_missing"], cols, col)

    with gz_writer(OUT / "means.csv.gz") as fh:
        w = csv.writer(fh)
        w.writerow(["code", "month"] + LAYERS)
        for u in units:
            for m in range(months):
                w.writerow([u["code"], month_label(first, m)] + ["" if mean[(u["code"], l)][m] is None else mean[(u["code"], l)][m] for l in LAYERS])
    print(f"means: {len(units)} units x {months} months x {len(LAYERS)} layers ({time.time() - t0:.0f} s)")

    # layers and slots
    with open(OUT / "layers.csv", "w", newline="", encoding="utf8") as fh:
        w = csv.writer(fh)
        w.writerow(["layer", "index", "months", "label", "dry_sign", "measures", "first_month_with_value"])
        for tag in LAYERS:
            L = meta["layers"][tag]
            w.writerow([tag, L["index"], L["scale"], L["label"], L["dry_sign"], L["measures"], month_label(first, L["first_month_with_value"])])
    howlong, status = status_maps()
    slot_rows = []  # mode, index, slot, label (the site's legend words), short (for the map legend), side

    def sided(s, mid):
        return "dry" if s < mid else "middle" if s == mid else "wet"

    inv = {v: k for k, v in STATE_SLOT.items()}
    for index in INDICES:
        dry, wet = side_words(index)
        cmap, clabel, n, mid = class_map(meta["layers"][f"{index}03"])
        ranges = CLASS_RANGE["eddi" if index == "eddi" else "spi"]
        slot_rows += [["class", index, s, f"{clabel[s]} ({ranges[s - 1]})", clabel[s], sided(s, mid)] for s in range(1, n + 1)]
        for s in range(1, 12):
            side, k = (dry, s) if s < 6 else (wet, 12 - s)
            long_bin = BINS[5 - k].replace("24+ months", "24 months or more").replace("-", " to ")
            slot_rows.append(["howlong", index, s, "No event running" if s == 6 else f"{side} event, {long_bin}",
                              "No event" if s == 6 else f"{side}, {BINS[5 - k]}", sided(s, 6)])
        for s in range(1, 12):
            side, k = (dry, s) if s < 6 else (wet, 12 - s)
            slot_rows.append(["status", index, s, "No event running" if s == 6 else f"{side} event: {inv[k]}",
                              "No event" if s == 6 else f"{side}: {inv[k]}", sided(s, 6)])
        for s in range(1, 12):
            side, k = (dry, s) if s < 6 else (wet, 12 - s)
            slot_rows.append(["pattern", index, s, "No pattern" if s == 6 else f"{side} cluster: {PATTERN_LABEL[k]}",
                              "No pattern" if s == 6 else f"{side}: {PATTERN_SHORT[k]}", sided(s, 6)])
    for s in range(1, 10):  # the driver ignores the index; MIXED shares the middle slot on the map
        side, g = ("dry", s - 1) if s < 5 else ("wet", 9 - s)
        slot_rows.append(["driver", "", s, "No index at the threshold, or mixed" if s == 5 else
                          f"{side.capitalize()}: {DRIVER_LABEL[side][g]}",
                          "None or mixed" if s == 5 else f"{side.capitalize()}: {DRIVER_SHORT[g]}", sided(s, 5)])
    with open(OUT / "slots.csv", "w", newline="", encoding="utf8") as fh:
        w = csv.writer(fh)
        w.writerow(["mode", "index", "slot", "label", "short", "side"])
        w.writerows(slot_rows)

    # zonal shares from 1970
    cells = Cells(data, units, meta["grid"]["n_drawn"])
    with open(OUT / "units.csv", "w", newline="", encoding="utf8") as fh:
        w = csv.writer(fh)
        w.writerow(["level", "code", "name", "parent", "cells", "cells_km2", "step_1984_majority"])
        for u, n, km2 in zip(units, cells.count, cells.km2):
            if n != u["site"]["n_cells"]:
                raise SystemExit(f"{u['name']}: {n} cells from members, {u['site']['n_cells']} in the unit table")
            w.writerow([u["level"], u["code"], u["name"], u["parent"], n, round(km2, 2), int(bool(u["site"].get("step_1984_majority")))])
    status_layers = json.loads((data / "status.json").read_text("utf8"))["layers"]
    pattern_layers = json.loads((data / "hotspot.json").read_text("utf8"))["layers"]
    driver_layers = json.loads((data / "driver.json").read_text("utf8"))["layers"]
    modes = {"class": [], "howlong": [], "status": [], "pattern": [], "driver": []}
    for tag in LAYERS:
        cmap, _, n, mid = class_map(meta["layers"][tag])
        modes["class"].append((tag, meta["layers"][tag]["maps"], cmap, [s for s in range(1, n + 1) if s != mid]))
        modes["howlong"].append((tag, status_layers[tag]["maps"], howlong, [s for s in range(1, 12) if s != 6]))
        modes["status"].append((tag, status_layers[tag]["maps"], status, [s for s in range(1, 12) if s != 6]))
        modes["pattern"].append((tag, pattern_layers[tag]["maps"], pattern_map(), [s for s in range(1, 12) if s != 6]))
    for s in SCALES:
        modes["driver"].append((f"s{s:02d}", driver_layers[f"s{s:02d}"]["maps"], driver_map(), [k for k in range(1, 10) if k != 5]))
    counts = {}
    for mode, layers in modes.items():
        t = time.time()
        header, blocks = ["code", "month"], []
        for tag, maps, mapping, stored in layers:
            cols = stored + ["na"] + (["mixed"] if mode == "driver" else [])
            names = {s: s for s in stored}
            names.update({NA: "na", MIXED: "mixed", MIDDLE: None})
            codes = cells.codes(maps, SHARES_FROM)
            got = cells.shares(codes, {c: names[v] for c, v in mapping.items()}, cols)
            if mode == "pattern":  # historical (category 8) is in slot 5 or 7 on the map, but the site's dry and wet
                # totals leave it out ("a cluster in the final month", palette.js), so it is stored again on its own
                hist = cells.shares(codes, {c: "hd" if c == 17 else "hw" if c == 1 else None for c in mapping}, ["hd", "hw"])
                got, cols = np.concatenate([got, hist], axis=2), cols + ["hd", "hw"]
            blocks.append(np.rint(got * 100).astype(np.int16))
            header += [f"{tag}_{c:02d}" if isinstance(c, int) else f"{tag}_{c}" for c in cols]
        table = np.concatenate(blocks, axis=2)  # units, months, columns
        counts[mode] = int((table > 0).sum())
        with gz_writer(OUT / f"shares_{mode}.csv.gz") as fh:
            w = csv.writer(fh)
            w.writerow(header)
            for u, unit in enumerate(units):
                for m in range(table.shape[1]):
                    w.writerow([unit["code"], month_label(first, SHARES_FROM + m)] + [v if v else "" for v in table[u, m].tolist()])
        print(f"shares_{mode}: {len(layers)} layers, {table.shape[2]} columns, {counts[mode]:,} non-zero ({time.time() - t:.0f} s)")

    # events
    rows = []
    for layer in LAYERS:
        e1 = json.loads((data / "adm1" / f"{layer}_events.json").read_text("utf8"))
        e2 = json.loads((data / "adm2" / layer / f"{pid}_events.json").read_text("utf8"))
        for e, level in ((e1, 1), (e2, 2)):
            code = {u["site_id"]: u["code"] for u in units if u["level"] == level}
            for i in range(len(e["unit"])):
                if e["unit"][i] in code:
                    rows.append([code[e["unit"][i]], layer, "dry" if e["side"][i] == 0 else "wet", month_label(first, e["start"][i]),
                                 month_label(first, e["end"][i]), e["duration"][i], e["magnitude"][i], e["peak"][i],
                                 e["max_share"][i], e["open"][i], e["flagged"][i]])
        raw = gzip.open(data / "adm3" / layer / f"{pid}_events.bin.gz").read()
        n = int(np.frombuffer(raw[:4], "<u4")[0])
        o, col = 4, {}
        for name, kind, scale in meta["encoding_adm3"]["events"]["columns"]:
            dt = np.dtype("<" + {"uint16": "u2", "uint8": "u1"}[kind])
            col[name] = (np.frombuffer(raw[o:o + n * dt.itemsize], dt), scale)
            o += n * dt.itemsize
        code = {u["site_id"]: u["code"] for u in units if u["level"] == 3}
        for i in range(n):
            uid = int(col["unit"][0][i])
            if uid not in code:
                raise SystemExit(f"kecamatan event of unit {uid}, not one of Bali's kecamatan")
            flags = int(col["flags"][0][i])
            start, end = int(col["start"][0][i]), int(col["end"][0][i])
            ms = int(col["max_share"][0][i])
            rows.append([code[uid], layer, "wet" if flags & 1 else "dry", month_label(first, start), month_label(first, end),
                         end - start + 1, int(col["magnitude"][0][i]) / 100, int(col["peak"][0][i]) / 1000,
                         "" if ms == 255 else ms / 200, int(bool(flags & 2)), int(bool(flags & 4))])
    with open(OUT / "events.csv", "w", newline="", encoding="utf8") as fh:
        w = csv.writer(fh)
        w.writerow(["code", "layer", "side", "start", "end", "duration", "magnitude", "peak", "max_share", "open", "flagged"])
        w.writerows(rows)
    print(f"events: {len(rows)}")

    # trend, as the site's page computes it from the stored means
    trend = []
    y0 = int(first[:4]) + math.ceil(TREND_FROM / 12)
    for u in units:
        for layer in LAYERS:
            s = mean[(u["code"], layer)]
            years, vals = [], []
            for y in range(y0, int(meta["period"][1][:4]) + 1):
                v = [s[(y - int(first[:4])) * 12 + k] for k in range(12)]
                if all(x is not None for x in v):
                    years.append(y)
                    vals.append(sum(v) / 12)
            if len(years) < 20:
                continue
            slope, S, z, p = theil_sen_mk(years, vals)
            trend.append([u["code"], layer, years[0], years[-1], len(years), round(slope * 10, 4), S, round(z, 4), round(p, 6),
                          round(sum(vals[:10]) / 10, 4), round(sum(vals[-10:]) / 10, 4)])
    with open(OUT / "trend.csv", "w", newline="", encoding="utf8") as fh:
        w = csv.writer(fh)
        w.writerow(["code", "layer", "first_year", "last_year", "years", "slope_per_decade", "S", "z", "p", "first_ten", "last_ten"])
        w.writerows(trend)
    print(f"trend: {len(trend)} unit-layers")

    # ENSO
    enso = json.loads((data / "enso.json").read_text("utf8"))
    with open(OUT / "enso.csv", "w", newline="", encoding="utf8") as fh:
        w = csv.writer(fh)
        w.writerow(["month", "roni", "oni", "phase"])
        for m in range(enso["months"]):
            w.writerow([month_label(first, m), enso["roni"][m], enso["oni"][m], {1: "El Nino", -1: "La Nina", 0: "Neutral"}[enso["phase"][m]]])
    with open(OUT / "enso_episodes.csv", "w", newline="", encoding="utf8") as fh:
        w = csv.writer(fh)
        w.writerow(["phase", "start", "end", "open", "peak_month", "peak_roni", "strength", "seasons"])
        for e in enso["events"]:
            w.writerow(["El Nino" if e["phase"] == 1 else "La Nina", month_label(first, e["start"]), month_label(first, e["end"]),
                        int(e["runs_past_record"]), month_label(first, e["peak"]), e["peak_value"], e["strength"], e["seasons"]])
    print(f"enso: {enso['months']} months, {len(enso['events'])} episodes")
    print(f"{len(units)} units ({len(kab)} kabupaten and kota, {len(kec)} kecamatan), from site data created {meta['created']}; "
          f"{time.time() - t0:.0f} s; written to {OUT}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]))
