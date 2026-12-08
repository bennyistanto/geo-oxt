"""Open the built dashboard in a private LibreOffice with Location Maps installed, change the dropdowns, and check that
the numbers, sentences and both maps follow, against the tables in data/ (read here on their own, not through the
spreadsheet). Writes PDF pictures of the Dashboard sheet. Run with LibreOffice's Python, after tools/build_oxt.py and
build_dashboard.py:

    "C:/Program Files/LibreOffice/program/python.exe" check_dashboard.py OUT_DIR [ODS]
"""
import csv
import gzip
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]  # extensions/location-maps
DATA = HERE / "data"
sys.path[:0] = [str(ROOT / "src" / "pythonpath"), str(ROOT / "tests")]
from office import office, props  # noqa: E402

OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE
ODS = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else HERE / "bali_drywet_dashboard.ods"
OUT.mkdir(parents=True, exist_ok=True)
ZW = "\u200b"
OT_HELP = 271  # build_dashboard.OT_HELP
L36_HELP = 1400  # build_dashboard.L36_HELP: the 36-month chart's rows on Lists, columns M (label) to AT
SLOT_SERIES = [(n, k) for n in (7, 9, 11) for k in range(n, 0, -1)]  # build_dashboard.SLOT_SERIES, from column N
col7 = {k: c for k, c in zip(range(7, 0, -1), ["R", "S", "T", "U", "V", "W", "X"])}  # BrBG-7 series, wet slot first
BRBG = json.loads((ROOT / "src" / "pythonpath" / "locationmaps" / "palettes.json").read_text(encoding="utf-8"))["BrBG"]["colours"]
fails = 0


def check(label, ok, extra=""):
    global fails
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {label} {extra}", flush=True)


_SHARES = {}


def shares(mode, code, month):
    """{column: percent} of one unit and month in data/shares_<mode>.csv.gz (each file read once)."""
    if mode not in _SHARES:
        with gzip.open(DATA / f"shares_{mode}.csv.gz", "rt", encoding="utf-8") as fh:
            r = csv.reader(fh)
            head = next(r)
            _SHARES[mode] = {(row[0], row[1]): {h: float(v) for h, v in zip(head[2:], row[2:]) if v} for row in r}
    return _SHARES[mode][(code, month)]


_MEANS = {}


def means(code, layer):
    """{month: mean} of one unit and layer from data/means.csv.gz (read once)."""
    if not _MEANS:
        with gzip.open(DATA / "means.csv.gz", "rt", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                for k, v in row.items():
                    if k not in ("code", "month") and v:
                        _MEANS.setdefault((row["code"], k), {})[row["month"]] = float(v)
    return _MEANS.get((code, layer), {})


def col_name(i):
    """Column letters of a 0-based column index."""
    return (col_name(i // 26 - 1) if i >= 26 else "") + chr(65 + i % 26)


def ym_of(pos):
    return f"{1950 + (pos - 1) // 12}-{(pos - 1) % 12 + 1:02d}"


def largest(mode, tag, code, month, n):
    """The slot a unit should take on the map: largest share, the middle taking the rest (no value aside, driver's
    'mixed' included), ties to the middle, then to the drier slot."""
    s = shares(mode, code, month)
    mid = (n + 1) // 2
    got = {k: s.get(f"{tag}_{k:02d}", 0) for k in range(1, n + 1) if k != mid}
    got[mid] = 100 - s.get(f"{tag}_na", 0) - sum(got.values())
    return max(range(1, n + 1), key=lambda k: (got[k], k == mid, -k))


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December"]
UNITS = list(csv.DictReader(open(DATA / "units.csv", encoding="utf-8")))


def events_of(code, layer):
    """The events of one unit and layer in data/events.csv, in file order."""
    with open(DATA / "events.csv", encoding="utf-8") as fh:
        return [e for e in csv.DictReader(fh) if e["code"] == code and e["layer"] == layer]


def valid_months(code, layer):
    with gzip.open(DATA / "means.csv.gz", "rt", encoding="utf-8") as fh:
        return sum(1 for r in csv.DictReader(fh) if r["code"] == code and r[layer] != "")


def label(ym):
    y, m = ym.split("-")
    return f"{MONTHS[int(m) - 1]} {y}"


def slot_shares(mode, tag, code, month, n, keep=(True, True)):
    """{slot: percent} of one unit and month as the maps count them: each slot Conditions keeps (keep = dry, wet), and
    the middle taking what the others and no value leave (driver's 'mixed' and a side left out included)."""
    s = shares(mode, code, month)
    mid = (n + 1) // 2
    got = {k: s.get(f"{tag}_{k:02d}", 0) if keep[0 if k < mid else 1] else 0 for k in range(1, n + 1) if k != mid}
    got[mid] = max(0, 100 - s.get(f"{tag}_na", 0) - sum(got.values()))
    return got


def map_slot(got, n):
    """The slot with the largest share; a tie goes to the middle, then to the drier slot."""
    mid = (n + 1) // 2
    return max(range(1, n + 1), key=lambda k: (got[k], k == mid, -k))


def side_shares(mode, tag, code, month, n):
    """Dry and wet share of one unit as the site counts them: the slots on each side, plus driver's 'mixed' on both, less
    pattern's 'historical' (in the sporadic slots on the map, but not in the site's dry and wet totals), and Status's
    'ended' slots (an event that ended is not running: site palette.js, modeScheme)."""
    s = shares(mode, code, month)
    mid = (n + 1) // 2
    skip = {mid - 1, mid + 1} if mode == "status" else set()
    dry = sum(s.get(f"{tag}_{k:02d}", 0) for k in range(1, mid) if k not in skip) + s.get(f"{tag}_mixed", 0) - s.get(f"{tag}_hd", 0)
    wet = (sum(s.get(f"{tag}_{k:02d}", 0) for k in range(mid + 1, n + 1) if k not in skip) + s.get(f"{tag}_mixed", 0)
           - s.get(f"{tag}_hw", 0))
    return min(100, dry), min(100, wet)  # whole-percent slots can add up to 101


SLOTS = {(r["mode"], r["index"], int(r["slot"])): r["label"] for r in csv.DictReader(open(DATA / "slots.csv", encoding="utf-8"))}
ENSO = {r["month"]: r for r in csv.DictReader(open(DATA / "enso.csv", encoding="utf-8"))}
EPISODES = list(csv.DictReader(open(DATA / "enso_episodes.csv", encoding="utf-8")))
STRONG = {"howlong": ("that had run 6 months or more", (1, 2, 3), (9, 10, 11)), "status": ("that was deepening", (1,), (11,)),
          "pattern": ("that was new or consecutive", (2, 3), (9, 10))}


def half_up(x):
    return f"{int(x + 0.5)}%"


def ordinal(k):
    return f"{k}{'th' if 11 <= k % 100 <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(k % 10, 'th')}"


def has_result(mode, tag, code, ym):
    try:
        return shares(mode, code, ym).get(f"{tag}_na", 0) < 100
    except KeyError:
        return False


def spells_of(vals, keep):
    """The site's spells (site/index.md, "mode view, the past"): runs of months with more than 50% of the area on a
    side. vals {pos: (dry, wet) or None}, positions 241-912; keep (dry, wet) as Conditions leaves them. Dry spells
    first, each side in time order, as the site lists them before its stable sort."""
    out = []
    for si, side in enumerate(("dry", "wet")):
        if not keep[si]:
            continue
        a = None
        for t in range(241, 914):
            v = vals.get(t) if t <= 912 else None
            v = v[si] if v is not None else None
            if v is not None and v > 50:
                if a is None:
                    a, peak, peak_t, s = t, 0, 0, 0
                if v > peak:
                    peak, peak_t = v, t
                s += v
            elif a is not None:
                out.append({"side": side, "start": a, "end": t - 1, "dur": t - a, "peak": peak, "peak_t": peak_t,
                            "mean": s / (t - a), "open": t - 1 == 912})
                a = None
    return out


def theil_sen(years):
    """[(year, value)] -> (slope a year, p, first ten, last ten), as the site's trend of the annual share."""
    from statistics import NormalDist, median
    n = len(years)
    slopes, s = [], 0
    for i in range(n - 1):
        for j in range(i + 1, n):
            slopes.append((years[j][1] - years[i][1]) / (years[j][0] - years[i][0]))
            s += (years[j][1] > years[i][1]) - (years[j][1] < years[i][1])
    sd = (n * (n - 1) * (2 * n + 5) / 18) ** 0.5
    z = (s - 1) / sd if s > 0 else (s + 1) / sd if s < 0 else 0
    p = 2 * (1 - NormalDist().cdf(abs(z)))
    return median(slopes), p, sum(v for _, v in years[:10]) / 10, sum(v for _, v in years[-10:]) / 10


def fix(x, d):
    """Calc's TEXT rounding: half away from zero."""
    from decimal import Decimal, ROUND_HALF_UP
    return str(Decimal(repr(abs(x))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))


def shift(ym, k):
    t = int(ym[:4]) * 12 + int(ym[5:]) - 1 - k
    return f"{t // 12}-{t % 12 + 1:02d}"


def mode_story(key, index, scale, code, ym, side="dry"):
    """The paragraph of a map mode, written from data/ by the site's rules (site/index.md, the mode view: In words)."""
    n = 9 if key == "driver" else 11
    tag = f"s{scale:02d}" if key == "driver" else f"{index.lower()}{scale:02d}"
    unit = next(u for u in UNITS if u["code"] == code)
    eddi = index == "EDDI" and key != "driver"
    dw, ww = ("high demand", "low demand") if eddi else ("dry", "wet")
    if key == "driver":
        wd, wwet = "dry on at least one index", "wet on at least one index"
    else:
        thing = "cluster" if key == "pattern" else "event"
        wd, wwet = f"in a {dw} {thing}", f"in a {ww} {thing}"
    ws = wwet if side == "wet" else wd
    when = label(ym)
    d, w = side_shares(key, tag, code, ym, n)
    cur = w if side == "wet" else d
    series = f"{index}-{scale}"
    out = []
    if key == "driver":
        out.append(f"In {when}, reading SPI, SPEI and EDDI over {scale} month{'s' if scale > 1 else ''} together, "
                   f"{d:.0f}% of {unit['name']}'s cell area was {wd} and {w:.0f}% {wwet}.")
        s = shares(key, code, ym)
        g = lambda k: f"{s.get(f'{tag}_{k:02d}', 0):.0f}%"
        out.append(f"By driver: {g(1)} of the area had a rain deficit and high evaporative demand together, {g(2)} a rain "
                   f"deficit without high demand, {g(3)} high demand without a rain deficit, and {g(4)} only the water balance "
                   "beyond the level." if side == "dry" else
                   f"By driver: {g(9)} of the area had excess rain and low evaporative demand together, {g(8)} excess rain "
                   f"without low demand, {g(7)} low demand without excess rain, and {g(6)} only the water balance beyond the level.")
        if s.get(f"{tag}_mixed", 0) >= 1:
            out[-1] += (f" A further {s[f'{tag}_mixed']:.0f}% was dry on one index and wet on another, and is counted on both "
                        "sides in the totals but in none of the drivers.")
    else:
        out.append(f"In {when}, {d:.0f}% of {unit['name']}'s cell area was {wd} and {w:.0f}% {wwet} on {series}.")
        st, ds, wss = STRONG[key]
        s = shares(key, code, ym)
        sd, sw = (sum(s.get(f"{tag}_{k:02d}", 0) for k in ks) for ks in (ds, wss))
        out.append(f"{sd:.0f}% of the area was {wd} {st}, and {sw:.0f}% {wwet} {st}.")
    slot = largest(key, tag, code, ym, n)
    s = shares(key, code, ym)
    mid = (n + 1) // 2
    big = (100 - s.get(f"{tag}_na", 0) - sum(s.get(f"{tag}_{k:02d}", 0) for k in range(1, n + 1) if k != mid)
           if slot == mid else s.get(f"{tag}_{slot:02d}", 0))
    lab = SLOTS[(key, "" if key == "driver" else index.lower(), slot)]
    if eddi:
        lab = lab.replace("Dry", "High demand").replace("Wet", "Low demand")
    out.append(f"The largest single entry of the map's legend was \"{lab}\", covering {big:.0f}% of the area.")
    bits = []
    for k, txt in ((1, "a month earlier the shares were"), (12, "a year earlier,")):
        if shift(ym, k) >= "1970-01":
            a, b = side_shares(key, tag, code, shift(ym, k), n)
            bits.append(f"{txt} {a:.0f}% and {b:.0f}%")
    if bits:
        j = "; ".join(bits)
        out.append(j[0].upper() + j[1:] + ".")
    same = [f"{y}-{ym[5:]}" for y in range(1970, 2026)]
    same = [(m, side_shares(key, tag, code, m, n)[side == "wet"]) for m in same if has_result(key, tag, code, m)]
    if len(same) >= 10 and cur > 0:
        r = sum(v > cur for _, v in same) + 1
        out.append(f"Its share {ws} is the {'largest' if r == 1 else ordinal(r) + ' largest'} of the {len(same)} "
                   f"{MONTHS[int(ym[5:]) - 1]}s since 1970.")
    kids = [u for u in UNITS if u["parent"] == code and has_result(key, tag, u["code"], ym)]
    if len(kids) > 1:
        many, one = ("kabupaten and kota", "kabupaten or kota") if unit["level"] == "1" else ("kecamatan", "kecamatan")
        ranked = sorted(((side_shares(key, tag, u["code"], ym, n)[side == "wet"], i, u["name"]) for i, u in enumerate(kids)),
                        key=lambda x: (-x[0], x[1]))
        over = [x for x in ranked if x[0] > 50]
        names_ = [f"{nm} ({v:.0f}%)" for v, _, nm in over[:3]]
        if over:
            out.append(f"{len(over)} of {len(kids)} {many} had more than half their area {ws}, led by "
                       + (", ".join(names_[:-1]) + " and " + names_[-1] if len(names_) > 1 else names_[0]) + ".")
        elif ranked[0][0] > 0:
            out.append(f"No {one} had more than half its area {ws}; the highest was {ranked[0][2]} at {ranked[0][0]:.0f}%.")
        else:
            out.append(f"No {one} had any area {ws}.")
    nice = {"El Nino": "El Niño", "La Nina": "La Niña"}
    ep = next((e for e in EPISODES if e["start"] <= ym <= e["end"]), None)
    pac = (f"the {ordinal((int(ym[:4]) - int(ep['start'][:4])) * 12 + int(ym[5:]) - int(ep['start'][5:]) + 1)} month of a "
           f"{ep['strength']} {nice[ep['phase']]} episode that began in {label(ep['start'])}" if ep else
           "in neither an El Niño nor a La Niña episode")
    txt = f"In the tropical Pacific the Relative Oceanic Niño Index stood at {float(ENSO[ym]['roni']):.2f}, {pac}."
    avg = []
    for ph, nm in (("El Nino", "El Niño"), ("Neutral", "neutral"), ("La Nina", "La Niña")):
        vs = [v for m, v in same if ENSO[m]["phase"] == ph]
        if len(vs) >= 3:
            avg.append(f"{half_up(sum(vs) / len(vs))} in {nm} months ({len(vs)})")
    if len(avg) >= 2:
        txt += (f" Since 1970, the share of {unit['name']}'s area {ws} in {MONTHS[int(ym[5:]) - 1]} has averaged "
                + (", ".join(avg[:-1]) + " and " + avg[-1]) + ".")
    out.append(txt)
    return " ".join(out)


def shapes(dash):
    """{description: shape} of every shape in both map groups."""
    out = {}
    for j in range(dash.DrawPage.Count):
        g = dash.DrawPage.getByIndex(j)
        if g.ShapeType == "com.sun.star.drawing.GroupShape":
            for i in range(g.Count):
                s = g.getByIndex(i)
                out.setdefault(s.Description, []).append(s)
    return out


def errors(sheet, rng):
    r = sheet.getCellRangeByName(rng)
    return [r.getCellByPosition(c, w).AbsoluteName for w in range(r.Rows.Count) for c in range(r.Columns.Count)
            if r.getCellByPosition(c, w).getError()]


def picture(doc, name):
    import uno
    data = props(Selection=doc.Sheets.getByName("Dashboard"))
    doc.storeToURL((OUT / name).as_uri(), props(FilterName="calc_pdf_Export",
                                                FilterData=uno.Any("[]com.sun.star.beans.PropertyValue", data)))


oxt = max((ROOT / "dist").glob("location-maps-*.oxt"), key=lambda p: p.stat().st_mtime)
with office(oxt=oxt) as (ctx, desk):
    doc = desk.loadComponentFromURL(ODS.as_uri(), "_blank", 0, props())
    time.sleep(3)  # the job that reconnects maps runs after loading
    dash, lists, now = (doc.Sheets.getByName(n) for n in ("Dashboard", "Lists", "Now"))
    names = {lists.getCellByPosition(9, r).String: lists.getCellByPosition(10, r) for r in range(1, 200)
             if lists.getCellByPosition(9, r).String}
    tables = {lv: doc.Sheets.getByName(n) for lv, n in ((2, "Map kabupaten"), (3, "Map kecamatan"))}

    def cell(ref):
        return dash.getCellRangeByName(ref).String

    def setp(**kw):
        refs = {"index": "B5", "scale": "C5", "year": "D5", "month": "E5", "kab": "F5", "kec": "H5", "mode": "B7", "cond": "D7", "y0": "F7", "y1": "G7"}
        for k, v in kw.items():
            c = dash.getCellRangeByName(refs[k])
            c.setValue(v) if isinstance(v, (int, float)) else c.setString(v)
        doc.calculateAll()
        time.sleep(0.5)

    def map_state(level):
        """[(code, slot, label)] of the units in a map table, and {label: legend colour}, {code: fill colour}."""
        t = tables[level]
        last = 0
        while t.getCellByPosition(last + 1, 0).String:
            last += 1
        rows = []
        r = 1
        while t.getCellByPosition(0, r).String and not t.getCellByPosition(0, r).String.startswith("slot"):
            v = t.getCellByPosition(last, r).String
            rows.append((t.getCellByPosition(0, r).String, len(v) - len(v.lstrip(ZW)), v.lstrip(ZW)))
            r += 1
        sh = shapes(dash)
        legend = {}
        for i in range(12):
            for lab, key in zip(sh.get(f"label:{i}", []), sh.get(f"key:{i}", [])):
                if lab.Visible:
                    legend.setdefault(lab.String.lstrip(ZW), set()).add(key.FillColor)
        fills = {code: sh[code][0].FillColor for code, _, _ in rows if code in sh}
        return rows, legend, fills

    def cell_legend(label, n):
        """The legend in cells under the maps (B33:I35) against the kabupaten map's own legend: the same n slot words in
        slot order, each in the colour the map gives it (BrBG-n, slot k), then the no value entry."""
        words = [dash.getCellRangeByName(f"{'BDFH'[e % 4]}{33 + e // 4}").String for e in range(12)]
        _, legend, _ = map_state(2)
        bad = [w for k, w in enumerate(words[:n], 1) if int(BRBG[str(n)][k - 1], 16) not in legend.get(w, set())]
        check(f"{label}: cell legend = map legend, {n} slots in their map colours", not bad and words[n] == "No value, or not chosen"
              and not any(words[n + 1:]), f"{bad} {words}" if bad else "")

    def row_of(text, col="B", start=60):
        """First Dashboard row from start whose cell in col starts with text."""
        return next(r for r in range(start, 200) if dash.getCellRangeByName(f"{col}{r}").String.startswith(text))

    def ot_bar(i):
        """Row i (1-based) of the Over time chart table on Lists: first and last month, slot shares, mean, shading."""
        r = OT_HELP + i - 1
        g = lambda c: lists.getCellRangeByName(f"{c}{r}")
        return r, g

    def mean_of(code, layer, ym):
        with gzip.open(DATA / "means.csv.gz", "rt", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                if row["code"] == code and row["month"] == ym:
                    return float(row[layer]) if row[layer] else None

    def inside_check(label_, parent, mode, tag, month, n):
        """The Inside table: the units under parent, sorted by dry share (largest first, ties in file order)."""
        r0 = row_of("Inside ")
        kids = [u for u in UNITS if u["parent"] == parent]
        want = sorted(((side_shares(mode, tag, u["code"], month, n), i, u["name"]) for i, u in enumerate(kids)),
                      key=lambda x: (-x[0][0], x[1]))
        got = [(cell(f"B{r0 + 2 + i}"), cell(f"D{r0 + 2 + i}"), cell(f"F{r0 + 2 + i}")) for i in range(len(kids))]
        exp = [(nm, f"{d:.0f}%", f"{w:.0f}%") for (d, w), _, nm in want]
        check(f"{label_}: Inside table, {len(kids)} units sorted by dry share (shares_{mode})", got == exp and
              cell(f"B{r0 + 2 + len(kids)}") == "", f"{got[:3]} vs {exp[:3]}" if got != exp else "")

    # #N/A on purpose: Lists T61:X260 (points the events chart leaves out), R3:R37 and BT262:BX530 (lines that are not drawn)
    for s, rngs in ((dash, ["A1:CJ130"]), (lists, ["A1:Q260", "R38:S260", "S1:S37", "Y1:CJ260", "T1:X60", "A262:AZ530", "BB262:BS530",
                                                   "BY262:CJ530", "A531:AS1218", "A1232:AB1299", "L1300:P1390", "AT544:BF1216", "M1398:AT1435"]), (now, ["A1:AR75"])):
        errs = [e for rng in rngs for e in errors(s, rng)]
        check(f"no formula errors on {s.Name}", not errs, str(errs[:5]))
    check("Bali, SPI-3, December 2025 = 0.672 (means.csv)", abs(names["DW_VALUE"].Value - 0.672) < 1e-9)
    check("rank 18th wettest of 56 since 1970", cell("F12") == "Near normal; 18th wettest of 56", cell("F12"))
    s = shares("class", "ID51", "2025-12")
    dry = sum(v for k, v in s.items() if k.startswith("spi03_0") and int(k[-2:]) < 4)
    wet = sum(v for k, v in s.items() if k.startswith("spi03_0") and int(k[-2:]) > 4)
    check("tiles: class shares dry and wet (shares_class)", (cell("B10"), cell("D10")) == (f"{dry:.0f}%", f"{wet:.0f}%"),
          f"{cell('B10')} {cell('D10')}")
    sh = shapes(dash)
    check("both maps on the Dashboard", sum(k.startswith("ID51") for k in sh) == 9 + 57)
    print("      story:", cell("B38")[:400])
    cell_legend("This month, SPI-3", 7)

    # Over time, 2016 to 2025 (120 months on 240 bars: two bars a month), Bali SPI-3, This month
    check("Over time window 2016 to 2025: bars 1-2 are January 2016, bars 239-240 December 2025",
          [ot_bar(i)[1]("N").Value for i in (1, 2, 239, 240)] == [793, 793, 912, 912])
    s_dec = shares("class", "ID51", "2025-12")
    want = {k: s_dec.get(f"spi03_{k:02d}", 0) for k in (1, 2, 3, 5, 6, 7)}
    want[4] = 100 - s_dec.get("spi03_na", 0) - sum(want.values())
    _, g = ot_bar(240)
    got = {k: g(col7[k]).Value for k in range(1, 8)}
    check("Over time: December 2025 bar = class shares, near normal the rest (shares_class)", got == want, f"{got} vs {want}")
    m = mean_of("ID51", "spi03", "2016-01")
    bad = []  # This month: the 36-month chart is the mean's bar on its side, no slot bars, the axis held at -3 to 3
    for i in range(36):
        g36 = lambda c: lists.getCellRangeByName(f"{c}{L36_HELP + i}").Value
        mean = lists.getCellRangeByName(f"N{i + 2}")
        want = mean.Value if mean.String != "" else 0
        slots_ = [g36(col_name(13 + j)) for j in range(len(SLOT_SERIES))]
        ao, ap, aq, ar = (g36(c) for c in ("AO", "AP", "AQ", "AR"))
        if (any(slots_) or abs(ao + ap - want) > 1e-9 or ao > 0 or ap < 0 or max(ap, 0) + aq < 3 - 1e-9
                or min(ao, 0) + ar > -3 + 1e-9):
            bad.append((i, want, ao, ap, aq, ar))
    check("36-month chart, This month: the mean's bars, no slot bars, axis held at -3 to 3", not bad, str(bad[:3]))
    check("Over time: mean line, January 2016 (means.csv)", abs(ot_bar(1)[1]("BA").Value - m) < 1e-9, f"{ot_bar(1)[1]('BA').Value} {m}")
    check("Over time: December 2025 inside the wet event of the mean (shaded wet, chosen month marked)",
          (g("AW").Value, g("AU").Value, g("AY").Value) == (3, 0, 3), f"{g('AW').Value} {g('AU').Value} {g('AY').Value}")
    st = row_of("All four accumulation periods", "K", 40)
    want = [mean_of("ID51", f"spi{sc:02d}", "2016-01") for sc in (1, 3, 6, 12)]
    got = [dash.getCellRangeByName(f"L{st + 2 + i}").Value for i in range(4)]
    check("Over time strip: first cell of each period = January 2016 mean (means.csv)",
          all(abs(a - b) < 1e-9 for a, b in zip(got, want)), f"{got} vs {want}")
    setp(y0=1950, y1=2025)
    r, g = ot_bar(240)
    a, b = int(g("N").Value), int(g("O").Value)
    with gzip.open(DATA / "means.csv.gz", "rt", encoding="utf-8") as fh:
        vals = [float(x["spi03"]) for x in csv.DictReader(fh) if x["code"] == "ID51" and x["spi03"]][a - 3:b - 2]  # spi03 starts in month 3
    check(f"Over time 1950 to 2025: last bar averages months {a} to {b} (means.csv)", b == 912 and
          abs(g("BA").Value - sum(vals) / len(vals)) < 1e-9, f"{g('BA').Value} vs {sum(vals) / len(vals)}")
    setp(y0=2016, y1=2025)
    picture(doc, "dashboard_1.pdf")

    # Every mode: the largest-share slot of each kabupaten, its legend label, and its colour
    for mode, key, n in (("How long", "howlong", 11), ("Status", "status", 11), ("Pattern", "pattern", 11), ("Driver", "driver", 9)):
        for index, scale, month, year in (("SPI", 3, "December", 2025), ("EDDI", 12, "October", 1997)):
            setp(mode=mode, index=index, scale=scale, month=month, year=year)
            tag = f"s{scale:02d}" if key == "driver" else f"{index.lower()}{scale:02d}"
            when = f"{year}-{['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'].index(month) + 1:02d}"
            rows, legend, fills = map_state(2)
            want = {code: largest(key, tag, code, when, n) for code, _, _ in rows}
            got = {code: slot for code, slot, _ in rows}
            colour_ok = all(fills[c] in legend.get(lab, set()) for c, _, lab in rows)
            check(f"{mode}, {index}-{scale}, {when}: kabupaten slots = largest share (shares_{key})", got == want,
                  "" if got == want else f"{got} vs {want}")
            check(f"{mode}, {index}-{scale}, {when}: {len(legend)} legend labels, every unit in its legend colour",
                  colour_ok and len(legend) >= n, str(sorted(legend))[:300])
            cell_legend(f"{mode}, {index}-{scale}", n)
            want = mode_story(key, index, scale, "ID51", when)
            check(f"{mode}, {index}-{scale}, {when}: In words paragraph, Bali (data/, the site's rules)", cell("B38") == want,
                  "" if cell("B38") == want else f"\n   got  {cell('B38')}\n   want {want}")
        picture(doc, f"dashboard_{key}.pdf")

    # Conditions: dry only leaves no wet slot on the map
    setp(mode="Status", index="SPI", scale=3, month="December", year=2025, cond="Dry only")
    rows, legend, fills = map_state(3)
    check("Dry only: no unit in a wet slot", all(slot <= 6 for _, slot, _ in rows if slot), str({s for _, s, _ in rows}))
    check("Dry only: wet tile not shown", cell("D10") == "-", cell("D10"))
    for mode, key in (("Driver", "driver"), ("Pattern", "pattern")):
        setp(mode=mode, cond="Wet only")
        want = mode_story(key, "SPI", 3, "ID51", "2025-12", side="wet")
        check(f"{mode}, SPI-3, 2025-12, Wet only: In words on the wet side (data/, the site's rules)", cell("B38") == want,
              "" if cell("B38") == want else f"\n   got  {cell('B38')}\n   want {want}")
    setp(cond="Dry and wet", kab="Buleleng", mode="Status", index="EDDI", scale=12, month="October", year=1997)
    for mode, key in (("Status", "status"), ("Driver", "driver")):
        setp(mode=mode)
        want = mode_story(key, "EDDI", 12, "ID5108", "1997-10")
        check(f"{mode}, EDDI-12, 1997-10, Buleleng: In words names its kecamatan (data/, the site's rules)", cell("B38") == want,
              "" if cell("B38") == want else f"\n   got  {cell('B38')}\n   want {want}")
    setp(kab="All Bali", mode="This month", index="SPI", scale=3, month="December", year=2025)

    # EDDI-12, December 2025: the site's own figures for Bali (live page, 2026-12-07)
    setp(index="EDDI", scale=12, month="December", year=2025)
    check("EDDI-12 Dec 2025: 0% high demand, 100% low demand (site)", (cell("B10"), cell("D10")) == ("0%", "100%"),
          f"{cell('B10')} {cell('D10')}")
    check("EDDI-12 Dec 2025: average on the low demand side 4 months since September 2025 (site)",
          (cell("H10"), cell("H12")) == ("4 months", "on the low demand side, since September 2025"), f"{cell('H10')} | {cell('H12')}")
    story = cell("B38")
    check("EDDI-12 Dec 2025: 7th lowest in evaporative demand of 56 (site)",
          "ranks 7th lowest in evaporative demand among the 56 Decembers since 1970" in story)
    check("EDDI-12 Dec 2025: 9 high demand events, longest from October 2002, 39 months (site)",
          "the record holds 9 high demand events for Bali" in story and "began in October 2002 and ran for 39 months" in story)
    check("EDDI-12 trend +0.05 per decade, p = 0.475 (site)", "+0.05 per decade" in cell("B72") and "p = 0.475" in cell("B72"))
    rows, legend, fills = map_state(2)
    check("EDDI This month: 11 class labels in the legend", len(legend) >= 11, str(sorted(legend))[:200])
    cell_legend("This month, EDDI-12", 11)
    inside_check("EDDI-12 Dec 2025", "ID51", "class", "eddi12", "2025-12", 11)

    # Past events of Bali, EDDI-12, against data/events.csv
    evs = events_of("ID51", "eddi12")
    r0 = row_of("Past events: ")
    for i, side in enumerate(("dry", "wet")):
        es = [e for e in evs if e["side"] == side]
        n_all, n_u = len(es), sum(e["flagged"] == "0" for e in es)
        big = max(int(e["duration"]) for e in es)
        first = next(e for e in es if int(e["duration"]) == big)
        share = round(sum(int(e["duration"]) for e in es) / valid_months("ID51", "eddi12") * 100)
        want = (str(n_all), str(n_u), f"{big} months from {label(first['start'])}{', so far' if first['open'] == '1' else ''}",
                f"{share}%")
        got = (cell(f"C{r0 + 2 + i}"), cell(f"D{r0 + 2 + i}"), cell(f"E{r0 + 2 + i}"), cell(f"I{r0 + 2 + i}"))
        check(f"EDDI-12 Bali {side} events: count, outside less reliable, longest, share of months (events.csv)", got == want,
              f"{got} vs {want}")
    check("EDDI-12 Bali: 9 high demand events outside the less reliable periods (site)", cell(f"D{r0 + 2}") == "9")
    top = sorted(evs, key=lambda e: -float(e["magnitude"]))
    t0 = row_of("The ")
    got = [(cell(f"C{t0 + 2 + i}"), cell(f"F{t0 + 2 + i}")) for i in range(10)]
    want = [(label(e["start"]), f"{float(e['magnitude']):.1f}") for e in top[:10]]
    check("EDDI-12 Bali: the 10 largest by magnitude (events.csv)", got == want, f"{got[:2]} vs {want[:2]}")
    d0 = row_of("Events that started")
    got = [[cell(f"{c}{d0 + 2 + i}") for c in "BCDEFGHI"] for i in range(2)]
    want = []
    for side in ("dry", "wet"):
        row = []
        for d in range(1950, 2030, 10):
            es = [e for e in evs if e["side"] == side and d <= int(e["start"][:4]) < d + 10]
            f = sum(e["flagged"] == "1" for e in es)
            row.append(f"{len(es)}" + (f" ({f} early)" if f else ""))
        want.append(row)
    check("EDDI-12 Bali: events per decade (events.csv)", got == want, f"{got} vs {want}")
    picture(doc, "dashboard_eddi.pdf")

    # Driver: a cell dry on one index and wet on another counts on both sides, as on the site
    setp(mode="Driver")
    d, w = side_shares("driver", "s12", "ID51", "2025-12", 9)
    check("Driver 12 months Dec 2025: tiles count mixed on both sides (shares_driver)",
          (cell("B10"), cell("D10")) == (f"{d:.0f}%", f"{w:.0f}%"), f"{cell('B10')} {cell('D10')} vs {d:.0f} {w:.0f}")
    inside_check("Driver 12 months Dec 2025", "ID51", "driver", "s12", "2025-12", 9)
    setp(mode="This month")

    # Before 1970: no shares, no rank, maps of the modes in grey
    setp(index="SPI", scale=3, year=1965, month="October")
    check("1965: not ranked, shares start in 1970", "18th" not in cell("F12") and cell("B10") == "-", f"{cell('F12')} {cell('B10')}")
    setp(mode="How long")
    rows, legend, fills = map_state(2)
    check("1965 How long: no unit has a slot", all(not slot for _, slot, _ in rows))
    setp(mode="This month", year=1997)

    # A kecamatan inside a kabupaten, and the fallback when the kabupaten changes
    setp(kab="Buleleng", kec="Gerokgak")
    check("Gerokgak 1997-10: -0.77 (means.csv)", cell("F10") == "-0.77", cell("F10"))
    check("Gerokgak chosen", names["DW_UNIT"].String.startswith("ID5108"), names["DW_UNIT"].String)
    rows, legend, fills = map_state(3)
    check("kecamatan outside Buleleng have no value", all(not slot for c, slot, _ in rows if not c.startswith("ID5108")))
    check("Gerokgak: Inside table lists the kecamatan of Buleleng", cell(f"B{row_of('Inside ')}").startswith("Inside Buleleng")
          and "Gerokgak" in [cell(f"B{row_of('Inside ') + 2 + i}") for i in range(10)], cell(f"B{row_of('Inside ')}"))
    picture(doc, "dashboard_gerokgak.pdf")
    setp(kab="Badung")
    check("a kecamatan of another kabupaten falls back to the kabupaten", names["DW_UNIT"].String == "ID5103",
          names["DW_UNIT"].String)
    # El Nino and La Nina: RONI bars, the calendar-month averages, episode by episode, the kabupaten differences
    ENSO_HELP = 540  # build_dashboard.ENSO_HELP
    m0, m1 = ENSO_HELP + 5, ENSO_HELP + 5 + 671
    c0, e_head = m1 + 3, m1 + 18
    eps = [e for e in EPISODES if e["end"] >= "1970-01"][::-1]
    d_head = e_head + len(eps) + 3
    ds_head = d_head + 9 + 2
    nice = {"El Nino": "El Niño", "La Nina": "La Niña", "Neutral": "Neutral"}
    L = lambda ref: lists.getCellRangeByName(ref)
    pos_of = lambda ym: (int(ym[:4]) - 1950) * 12 + int(ym[5:])

    def enso_checks(label_, key, tag, side, kids=True):
        """key None: This month on the mean of `tag`; else the side share of mode `key`."""
        n = 9 if key == "driver" else 11
        if key is None:
            ser = {m: v for m, v in means("ID51", tag).items() if m >= "1970-01"}
            val = ser.get
        else:
            val = (lambda m: side_shares(key, tag, "ID51", m, n)[side == "wet"] if has_result(key, tag, "ID51", m) else None)
        months = [ym_of(p) for p in range(241, 913)]
        vals = {m: val(m) for m in months}
        bad = []
        for cal in range(1, 13):
            for c, ph in zip("MNO", ("El Nino", "Neutral", "La Nina")):
                vs = [v for m, v in vals.items() if v is not None and int(m[5:]) == cal and ENSO[m]["phase"] == ph]
                got = L(f"{c}{c0 + cal}")
                if vs and abs(got.Value - sum(vs) / len(vs)) > 1e-9 or not vs and got.String not in ("#N/A", ""):
                    bad.append((cal, ph, got.String, sum(vs) / len(vs) if vs else None))
        check(f"{label_}: mean by calendar month in each phase, 36 points (data/)", not bad, str(bad[:3]))
        bad = []
        for i, e in enumerate(eps):
            r = e_head + 1 + i
            span = [m for m in months if e["start"] <= m <= e["end"] and vals[m] is not None]
            if key is None:
                sgn = 1 if tag.startswith("eddi") else -1
                dry = max(span, key=lambda m: (vals[m] * sgn, -pos_of(m)), default=None)
                wet = min(span, key=lambda m: (vals[m] * sgn, pos_of(m)), default=None)
                nd = sum(vals[m] * sgn >= 1 for m in span)
                nw = sum(vals[m] * sgn <= -1 for m in span)
                want = (vals[dry], pos_of(dry), nd, vals[wet], pos_of(wet), nw, len(span)) if span else None
            else:
                d = {m: side_shares(key, tag, "ID51", m, n) for m in span}
                dry = max(span, key=lambda m: (d[m][0], -pos_of(m)), default=None)
                wet = max(span, key=lambda m: (d[m][1], -pos_of(m)), default=None)
                want = ((d[dry][0], pos_of(dry), sum(d[m][0] > 50 for m in span), d[wet][1], pos_of(wet),
                         sum(d[m][1] > 50 for m in span), len(span)) if span else None)
            got = tuple(L(f"{c}{r}").Value for c in "STUVWXY")
            if want and any(abs(a - b) > 1e-9 for a, b in zip(got, want)):
                bad.append((e["start"], got, want))
        check(f"{label_}: episode by episode, {len(eps)} episodes since 1970 (data/)", not bad, str(bad[:2]))
        if kids:
            bad, diffs = [], {}
            for i, u in enumerate([u for u in UNITS if u["level"] == "2"]):
                if key is None:
                    sv = {m: v for m, v in means(u["code"], tag).items() if m >= "1970-01"}
                else:
                    sv = {m: side_shares(key, tag, u["code"], m, n)[side == "wet"] for m in months if has_result(key, tag, u["code"], m)}
                en = [v for m, v in sv.items() if ENSO[m]["phase"] == "El Nino"]
                ln = [v for m, v in sv.items() if ENSO[m]["phase"] == "La Nina"]
                diff = sum(en) / len(en) - sum(ln) / len(ln)
                if key is None:
                    diff *= 1 if tag.startswith("eddi") else -1
                diffs[u["name"]] = diff
                if abs(L(f"Q{d_head + 1 + i}").Value - diff) > 1e-9:
                    bad.append((u["name"], L(f"Q{d_head + 1 + i}").Value, diff))
            order = [L(f"L{ds_head + 1 + i}").String for i in range(9)]
            check(f"{label_}: El Niño minus La Niña by kabupaten and kota, sorted (data/)",
                  not bad and order == sorted(diffs, key=lambda k: diffs[k]), f"{bad[:2]} {order[:3]}")

    def mode_view_checks(label_, key, tag, eddi, cond, ym):
        """The map modes' own views for All Bali (site/index.md, mode view): heatmap share bands, the 36-month bars,
        the two side lines in Over time, the trend of the annual share, and Past spells, all from data/."""
        n = 9 if key == "driver" else 11
        keep = (cond != "Wet only", cond != "Dry only")
        vals = {p: (side_shares(key, tag, "ID51", ym_of(p), n) if has_result(key, tag, "ID51", ym_of(p)) else None)
                for p in range(241, 913)}
        slots_at = {p: slot_shares(key, tag, "ID51", ym_of(p), n, keep) for p in range(241, 913)}
        bad = []  # heatmap: the slot with the largest share, month by month (Lists AC), by the maps' rule
        for p in range(241, 913):
            want = map_slot(slots_at[p], n) if vals[p] is not None else 0
            if L(f"AC{544 + p - 240}").Value != want:
                bad.append((ym_of(p), L(f"AC{544 + p - 240}").Value, want))
        used = sorted({int(L(f"AC{544 + p - 240}").Value) for p in range(241, 913)})
        check(f"{label_}: heatmap slot = largest share, 672 months from 1970 (data/)", not bad, f"{bad[:3]} slots used {used}")
        bad = []  # the 36-month chart: every slot's share, in the series of the mode's palette size; the mean's bars 0
        for i in range(36):
            r, p = L36_HELP + i, int(L(f"M{i + 2}").Value)
            for j, (n_, k_) in enumerate(SLOT_SERIES):
                want = slots_at[p][k_] if n_ == n and p in slots_at and vals[p] is not None else 0
                got = L(f"{col_name(13 + j)}{r}").Value
                if abs(got - want) > 1e-9:
                    bad.append((ym_of(p), f"{n_}:{k_}", got, want))
            if any(L(f"{c}{r}").Value != 0 for c in ("AO", "AP", "AQ", "AR")):
                bad.append((ym_of(p), "mean bars", [L(f"{c}{r}").Value for c in ("AO", "AP", "AQ", "AR")]))
        check(f"{label_}: 36-month chart, every slot's share of area (data/)", not bad, str(bad[:3]))
        bad = []
        for i in range(1, 241):
            r = OT_HELP + i - 1
            a, b = int(L(f"N{r}").Value), int(L(f"O{r}").Value)
            for si, c in enumerate(("BU", "BV")):
                xs = [vals[p][si] for p in range(max(a, 241), b + 1) if p in vals and vals[p] is not None]
                got = L(f"{c}{r}")
                if keep[si] and xs:
                    if abs(got.Value - sum(xs) / len(xs)) > 1e-9:
                        bad.append((i, c, got.Value, sum(xs) / len(xs)))
                elif got.String != "#N/A":
                    bad.append((i, c, got.String, None))
        check(f"{label_}: Over time, share of area on each side, 240 bars (data/)", not bad, str(bad[:3]))
        dw, ww = ("high demand", "low demand") if eddi else ("dry", "wet")
        names = (("Dry, any index", "Wet, any index") if key == "driver" else
                 tuple(f"In a {w} {'cluster' if key == 'pattern' else 'event'}" for w in (dw, ww)))
        sentences = []
        for si in range(2):
            ys = [(y, sum(vals[p][si] for p in range((y - 1950) * 12 + 1, (y - 1950) * 12 + 13)) / 12) for y in range(1970, 2026)
                  if all(vals[p] is not None for p in range((y - 1950) * 12 + 1, (y - 1950) * 12 + 13))]
            if len(ys) < 20:
                sentences.append(f"{names[si]}: too few complete years for a trend.")
                continue
            sl, p, first, last = theil_sen(ys)
            sentences.append(f"{names[si]}: {'+' if sl >= 0 else '-'}{fix(sl * 10, 1)} points per decade over {len(ys)} years "
                             f"(Theil-Sen slope; Mann-Kendall p {'below 0.001' if p < 0.001 else '= ' + fix(p, 3)}), from "
                             f"{fix(first, 0)}% in the first ten years to {fix(last, 0)}% in the last ten; "
                             f"{'unlikely to be chance alone.' if p < 0.05 else 'this could be chance.'}")
        t = cell("B72")
        want = [s for s, k in zip(sentences, keep) if k]
        check(f"{label_}: trend of the annual share, Theil-Sen and Mann-Kendall (data/)",
              all(s in t for s in want) and cell("B71").startswith("Trend: annual mean share of area, 1970 to 2025"),
              f"\n   got  {cell('B71')} | {t}\n   want {want}")
        sp = spells_of(vals, keep)
        top = sorted(sp, key=lambda s: (-s["dur"], -s["peak"]))[:10]
        e0 = row_of("Past spells: ", start=80)
        t0 = e0 + 7
        side_w = {"dry": dw[0].upper() + dw[1:], "wet": ww[0].upper() + ww[1:]}
        bad = []
        for i in range(10):
            r = t0 + 2 + i
            got = tuple(cell(f"{c}{r}") for c in "BCDEFGHI")
            if i < len(top):
                s = top[i]
                want = (f"{i + 1}. {side_w[s['side']]}", label(ym_of(s["start"])),
                        "running" if s["open"] else label(ym_of(s["end"])), f"{s['dur']} month{'s' if s['dur'] != 1 else ''}",
                        f"{fix(s['peak'], 0)}%", label(ym_of(s["peak_t"])), f"{fix(s['mean'], 0)}%", "so far" if s["open"] else "")
            else:
                want = ("",) * 8
            if got != want:
                bad.append((got, want))
        check(f"{label_}: Past spells, the 10 longest ({len(sp)} spells on record, data/)", not bad and
              cell(f"B{t0}") == f"The {min(10, len(sp))} longest spells", f"{cell(f'B{t0}')} {bad[:2]}")
        bad = []
        for si, side in enumerate(("dry", "wet")):
            r = e0 + 2 + si
            got = tuple(cell(f"{c}{r}") for c in "CDEGI")
            if not keep[si]:
                want = ("",) * 5
            else:
                ss = [s for s in sp if s["side"] == side]
                above = sum(1 for v in vals.values() if v is not None and v[si] > 50)
                have = sum(1 for v in vals.values() if v is not None)
                lg = max(ss, key=lambda s: (s["dur"], -s["start"]), default=None)
                pk = max(ss, key=lambda s: (s["peak"], -s["end"]), default=None)
                want = (str(len(ss)), str(above),
                        f"{lg['dur']} month{'s' if lg['dur'] != 1 else ''} from {label(ym_of(lg['start']))}"
                        f"{', so far' if lg['open'] else ''}" if lg else "none",
                        f"{fix(pk['peak'], 0)}% in {label(ym_of(pk['peak_t']))}" if pk else "none",
                        f"{fix(above / have * 100, 0)}%")
            if got != want:
                bad.append((side, got, want))
        d0 = t0 + 15
        for k, d in enumerate(range(1950, 2030, 10)):
            for si in range(2):
                lo, hi = (d - 1950) * 12 + 1, (d - 1950) * 12 + 120
                want = "" if not keep[si] or d < 1970 else str(sum(1 for p in range(lo, hi + 1) if vals.get(p) and vals[p][si] > 50))
                got = cell(f"{'BCDEFGHI'[k]}{d0 + 2 + si}")
                if got != want:
                    bad.append((d, si, got, want))
        now = next((s for s in sp if s["start"] <= pos_of(ym) <= s["end"]), None)
        note = cell(f"B{e0 + 4}")
        tail = (f"{len(sp)} spells on record; {label(ym)} " + (f"falls in one that began in {label(ym_of(now['start']))}."
                                                               if now else "is not in one."))
        if tail not in note:
            bad.append(("note", note, tail))
        pts = sorted((L(f"T{r}").Value, L(f"U{r}").Value if L(f"U{r}").String != "#N/A" else L(f"W{r}").Value)
                     for r in range(61, 261) if L(f"T{r}").String not in ("#N/A", ""))
        if pts != sorted((s["dur"], s["peak"]) for s in sp)[:200]:
            bad.append(("scatter", len(pts), len(sp)))
        check(f"{label_}: Past spells, per side, by decade, the note and the scatter (data/)", not bad, str(bad[:3]))
        errs = errors(lists, "AC545:BF1216") + errors(lists, "M1400:AT1435") + errors(lists, "L1300:P1390") + errors(dash, "A1:CJ260")
        check(f"{label_}: no formula errors in the map modes' helpers and on the Dashboard", not errs, str(errs[:5]))

    setp(mode="This month", index="SPI", scale=3, month="December", year=2025, kab="All Bali", kec="All kecamatan", y0=2016, y1=2025)
    bad = []
    for i in range(1, 241):
        r = OT_HELP + i - 1
        a, b = int(L(f"N{r}").Value), int(L(f"O{r}").Value)
        roni = sum(float(ENSO[ym_of(p)]["roni"]) for p in range(a, b + 1)) / (b - a + 1)
        mid = ym_of((a + b) // 2)
        en = any(e["phase"] == "El Nino" and e["start"] <= mid <= e["end"] for e in EPISODES)
        ln = any(e["phase"] == "La Nina" and e["start"] <= mid <= e["end"] for e in EPISODES)
        if abs(L(f"BK{r}").Value - roni) > 1e-9 or (L(f"BC{r}").Value == 3) != en or (L(f"BE{r}").Value == 3) != ln:
            bad.append((i, L(f"BK{r}").Value, roni))
    check("RONI, 2016 to 2025: 240 bars, RONI and episode shading (enso.csv, enso_episodes.csv)", not bad, str(bad[:3]))
    check("RONI chart: December 2025 bar = -1.04 (enso.csv)", abs(L(f"BK{OT_HELP + 239}").Value + 1.04) < 1e-9)
    check("Calendar-month chart, December, El Niño = the This month paragraph's El Niño average",
          f"{L(f'M{c0 + 12}').Value:.2f}" in cell("B79"), f"{L(f'M{c0 + 12}').Value} | {cell('B79')}")
    enso_checks("ENSO, This month, SPI-3", None, "spi03", "dry")
    tal = {}
    for ph in ("El Nino", "La Nina"):
        es = [i for i, e in enumerate(eps) if e["phase"] == ph]
        nd = sum(L(f"U{e_head + 1 + i}").Value > 0 for i in es)
        nw = sum(L(f"X{e_head + 1 + i}").Value > 0 for i in es)
        tal[ph] = (nd, nw, len(es))
    t = next(cell(f"K{r}") for r in range(100, 260) if cell(f"K{r}").startswith("Since January 1970"))
    want = (f"Since January 1970: in {tal['El Nino'][0]} of {tal['El Nino'][2]} El Niño episodes the province's mean reached "
            f"the dry onset level (-1.0) in at least one month, and in {tal['El Nino'][1]} of {tal['El Nino'][2]} the wet one. "
            f"In La Niña episodes: dry in {tal['La Nina'][0]} of {tal['La Nina'][2]}, wet in {tal['La Nina'][1]} of "
            f"{tal['La Nina'][2]}. These are counts of what happened, not a forecast.")
    check("ENSO tally sentence, This month SPI-3 (episode table)", t == want, f"\n   got  {t}\n   want {want}")
    setp(index="EDDI", scale=12)
    enso_checks("ENSO, This month, EDDI-12", None, "eddi12", "dry", kids=True)
    setp(mode="Pattern", month="October", year=1997)
    enso_checks("ENSO, Pattern, EDDI-12, dry side", "pattern", "eddi12", "dry")
    check("Pattern EDDI-12: October El Niño average = the paragraph's 39% (16 months)",
          round(L(f"M{c0 + 10}").Value) == 39 and L(f"P{c0 + 10}").Value == 16, f"{L(f'M{c0 + 10}').Value} {L(f'P{c0 + 10}').Value}")
    mode_view_checks("Pattern EDDI-12, October 1997", "pattern", "eddi12", True, "Dry and wet", "1997-10")
    setp(mode="Driver", index="SPI", scale=3, cond="Wet only")
    enso_checks("ENSO, Driver 3 months, wet side", "driver", "s03", "wet")
    mode_view_checks("Driver 3 months, Wet only, October 1997", "driver", "s03", False, "Wet only", "1997-10")
    picture(doc, "dashboard_enso_driver.pdf")
    setp(mode="How long", index="SPI", scale=3, cond="Dry and wet", month="December", year=2025)
    mode_view_checks("How long SPI-3, December 2025", "howlong", "spi03", False, "Dry and wet", "2025-12")
    picture(doc, "dashboard_mode_views.pdf")
    setp(mode="This month", cond="Dry and wet", month="December", year=2025)

    # How to read this: under the event chart and the tables, eight paragraphs, About points to it
    h0 = row_of("How to read this", start=90)
    ev = next(sh for sh in (dash.DrawPage.getByIndex(i) for i in range(dash.DrawPage.Count))
              if getattr(sh, "PersistName", "") == "events")
    paras = [cell(f"{c}{h0 + 3 + 3 * k}") for k in range(4) for c in "BK"]
    check("How to read this: below the event chart, 8 paragraphs, the About sheet points to it",
          dash.getCellRangeByName(f"B{h0}").Position.Y > ev.Position.Y + ev.Size.Height and all(len(t) > 200 for t in paras)
          and "How to read this" in doc.Sheets.getByName("About").getCellRangeByName("A3").String,
          f"row {h0}, {[len(t) for t in paras]}")
    doc.close(True)
print(f"{fails} failures")
