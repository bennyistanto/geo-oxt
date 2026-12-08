"""Build the offline Calc dashboard of dry and wet conditions in Bali from data/ (export_drywet.py). Run with LibreOffice's
Python:

    "C:/Program Files/LibreOffice/program/python.exe" build_dashboard.py [OUT.ods]

Writes bali_drywet_dashboard.ods beside this script, using a private, headless LibreOffice (tests/office.py). The two maps
are Location Maps thematic maps; in a LibreOffice with Location Maps installed they follow the dropdowns. Everything
else is plain Calc: formulas, conditional formatting, a chart. No macros. Needs LibreOffice 24.8 or later (LET).
"""
import csv
import gzip
import json
import shutil
import sys
import tempfile
from pathlib import Path
from statistics import NormalDist

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]  # extensions/location-maps
DATA = HERE / "data"
sys.path[:0] = [str(ROOT / "src" / "pythonpath"), str(ROOT / "tests")]
from office import office, props  # noqa: E402
import uno  # noqa: E402

from locationmaps import calc, core  # noqa: E402

from com.sun.star.beans.PropertyAttribute import REMOVEABLE  # noqa: E402
from com.sun.star.awt import Rectangle  # noqa: E402
from com.sun.star.sheet.ConditionOperator import FORMULA  # noqa: E402
from com.sun.star.sheet.ValidationType import LIST  # noqa: E402
from com.sun.star.table import CellRangeAddress  # noqa: E402
from com.sun.star.table.CellHoriJustify import CENTER, LEFT, RIGHT  # noqa: E402
from com.sun.star.table.CellVertJustify import CENTER as VCENTER  # noqa: E402

OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / "bali_drywet_dashboard.ods"
FONT = "Carlito"
INK, MUTED, RULE, PICK = 0x1F2A36, 0x6B7280, 0xD1D5DB, 0xEEF0F3
DRY, WET = 0x8C510A, 0x01665E
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December"]
YEARS = list(range(1950, 2026))
N_MONTHS = len(YEARS) * 12           # 912
SHARE_FROM = 240                     # shares start after this month position: 1970-01 is position 241
SHARE_MONTHS = N_MONTHS - SHARE_FROM  # 672 rows per unit in the share sheets
RANK_FROM = 1970  # first year drywet-explorer does not flag in Bali
INDICES, SCALES = ["SPI", "SPEI", "EDDI"], [1, 3, 6, 12]
MODES = ["This month", "How long", "Status", "Pattern", "Driver"]
MODE_KEYS = ["class", "howlong", "status", "pattern", "driver"]
CONDITIONS = ["Dry and wet", "Dry only", "Wet only"]
SHEET_OF = {k: f"Shares {k}" for k in MODE_KEYS}
BRBG = json.loads((ROOT / "src" / "pythonpath" / "locationmaps" / "palettes.json").read_text(encoding="utf-8"))["BrBG"]["colours"]
# EDDI classes are percentiles of the normal probability of the index (the source files' bounds, EDDI User Guide v1.0
# p. 16, as drywet-explorer notes them); as index values these are the normal quantiles
Z = {p: round(NormalDist().inv_cdf(p / 100), 6) for p in (2, 5, 10, 20, 30, 70, 80, 90, 95, 98)}
SPI_RANGES = ["-2 or less", "-2 to -1.5", "-1.5 to -1", "-1 to 1", "1 to 1.5", "1.5 to 2", "2 or more"]
EDDI_LEGEND = [("ED4", "98 or more"), ("ED3", "95 to 98"), ("ED2", "90 to 95"), ("ED1", "80 to 90"), ("ED0", "70 to 80"),
               ("Normal", "30 to 70"), ("EW0", "20 to 30"), ("EW1", "10 to 20"), ("EW2", "5 to 10"), ("EW3", "2 to 5"),
               ("EW4", "below 2")]
PHASE = {"El Nino": "El Niño", "La Nina": "La Niña", "Neutral": "Neutral"}
HEAT_COL = 11  # column L: the first year of the calendar heatmap
HEAT_ROW = 10  # row 11: January
OT_HELP, OT_N, OT_STRIP = 271, 240, 520  # Lists rows for the Over time charts (240 bars) and the strip
ENSO_HELP = 540  # Lists rows for El Nino and La Nina: masks, a row per month from 1970 (545-1216), then the tables
ENSO_M0 = ENSO_HELP + 5                   # first of those month rows: 1970-01
ENSO_M1 = ENSO_M0 + SHARE_MONTHS - 1      # last: 2025-12
MODE_HELP = 1300  # Lists rows for the map modes: the annual share by side (trend) and the spell figures
MODE_YEARS = 2025 - 1970 + 1  # years with shares, 1970 to 2025: rows MODE_HELP+1 on
MODE_TS = MODE_HELP + MODE_YEARS + 2  # the trend of the annual share: a row per figure, columns M (dry) and N (wet)
MODE_SS = MODE_TS + 9  # the spell figures, the same way
L36_HELP = 1400  # Lists rows for the 36-month chart: a row per month, the mean bars or every slot's share of area
SLOT_SERIES = [(n, k) for n in (7, 9, 11) for k in range(n, 0, -1)]  # chart series by palette size and slot, wet first
HALF = 50  # a spell is a run of months with more than this share of the area on one side (the site's HALF)


def mcol(c):
    """The month rows of Lists column c, 1970-01 to 2025-12: row k is month position 240 + k."""
    return f"$Lists.${c}${ENSO_M0}:${c}${ENSO_M1}"
EV_HELP, EV_MAX = 61, 200  # Lists rows for the events of the chosen unit and layer (at most 176 in data/events.csv)
LEGEND_ROW, LEGEND_CELLS = 33, 12  # the map legend in cells under the maps: 4 entries a row, 11 slots and no value
NODATA = 0xD0D0D0  # Location Maps' "grey" for no data (calc._paint)
MAP_STYLE = {"symbology": "unique", "scheme": "div", "palette": "BrBG", "reverse": False, "nodata": "grey",
             "neighbours": True, "scalebar": True, "title": ""}
ZWSP = "UNICHAR(8203)"  # slot k is prefixed with k zero-width spaces, so Location Maps sorts the labels dry to wet


def spi_slot(c):
    """Slot 1 (extremely dry) to 7 of an SPI or SPEI value, WMO-No. 1090 Table 1 (as the old dashboard's rules)."""
    return f"(1+({c}>-2)+({c}>-1.5)+({c}>-1)+({c}>=1)+({c}>=1.5)+({c}>=2))"


def eddi_slot(c):
    """Slot 1 (ED4, highest demand) to 11 (EW4) of an EDDI value."""
    return (f"(1+({c}<{Z[98]})+({c}<{Z[95]})+({c}<{Z[90]})+({c}<{Z[80]})+({c}<{Z[70]})+({c}<={Z[30]})+({c}<={Z[20]})"
            f"+({c}<={Z[10]})+({c}<={Z[5]})+({c}<={Z[2]}))")


def ML(pos):
    """Formula text: 'December 2025' for a month position (1 = January 1950)."""
    return f'INDEX($Lists.$D$1:$D$12;MOD(({pos})-1;12)+1)&" "&(1950+INT((({pos})-1)/12))'


def MT(n):
    """Formula text: '1 month', '4 months'."""
    return f'({n})&IF(({n})=1;" month";" months")'


def ORD(x):
    return (f'LET(r;{x};r&IF(AND(MOD(r;100)>=11;MOD(r;100)<=13);"th";'
            f'CHOOSE(MIN(MOD(r;10);4)+1;"th";"st";"nd";"rd";"th")))')


def col_name(c):
    s = ""
    c += 1
    while c:
        c, r = divmod(c - 1, 26)
        s = chr(65 + r) + s
    return s


def hexint(h):
    return int(h, 16)


def ink_on(colour):
    return 0xFFFFFF if (0.299 * (colour >> 16) + 0.587 * (colour >> 8 & 255) + 0.114 * (colour & 255)) < 110 else INK


def month_pos(label):
    return (int(label[:4]) - 1950) * 12 + int(label[5:7])


def read_data():
    units = list(csv.DictReader(open(DATA / "units.csv", encoding="utf-8")))
    for k, u in enumerate(units):
        u["k"], u["level"] = k, int(u["level"])
        u["area"] = ("the province" if u["level"] == 1 else "the city" if u["name"].startswith("Kota ")
                     else "the kabupaten" if u["level"] == 2 else "the kecamatan")
    slots = list(csv.DictReader(open(DATA / "slots.csv", encoding="utf-8")))
    events = []
    for e in csv.DictReader(open(DATA / "events.csv", encoding="utf-8")):
        events.append([f"{e['code']}|{e['layer']}", e["side"], month_pos(e["start"]), month_pos(e["end"]), int(e["duration"]),
                       float(e["magnitude"]), float(e["peak"]), int(e["open"]), int(e["flagged"])])
    events.sort(key=lambda r: (r[0], r[2]))
    trend = [[f"{t['code']}|{t['layer']}", int(t["years"]), int(t["first_year"]), int(t["last_year"]),
              float(t["slope_per_decade"]), float(t["S"]), float(t["z"]), float(t["p"]), float(t["first_ten"]),
              float(t["last_ten"])] for t in csv.DictReader(open(DATA / "trend.csv", encoding="utf-8"))]
    enso = [[month_pos(r["month"]), r["month"], float(r["roni"]), float(r["oni"]), PHASE[r["phase"]]]
            for r in csv.DictReader(open(DATA / "enso.csv", encoding="utf-8"))]
    episodes = [[PHASE[r["phase"]], month_pos(r["start"]), month_pos(r["end"]), int(r["open"]), month_pos(r["peak_month"]),
                 float(r["peak_roni"]), r["strength"], int(r["seasons"])]
                for r in csv.DictReader(open(DATA / "enso_episodes.csv", encoding="utf-8"))]
    return units, slots, events, trend, enso, episodes


def import_csv(desk, doc, gz, name):
    """Copy a gzipped CSV into a new last sheet through Calc's own CSV import: empty fields stay empty cells, which a
    data array cannot do. Columns 1 and 2 (code, month) are read as text."""
    tmp = Path(tempfile.mkdtemp())
    path = tmp / (gz.name[:-3])
    with gzip.open(gz, "rb") as a, open(path, "wb") as b:
        shutil.copyfileobj(a, b)
    src = desk.loadComponentFromURL(path.as_uri(), "_blank", 0, props(
        Hidden=True, FilterName="Text - txt - csv (StarCalc)", FilterOptions="44,34,76,1,1/2/2/2,1033,false,false"))
    try:
        at = doc.Sheets.Count
        doc.Sheets.importSheet(src, src.Sheets.getByIndex(0).Name, at)
        doc.Sheets.getByIndex(at).Name = name
    finally:
        src.close(True)
        shutil.rmtree(tmp, ignore_errors=True)
    return doc.Sheets.getByName(name)


def style(doc, name, **kw):
    styles = doc.StyleFamilies.getByName("CellStyles")
    s = doc.createInstance("com.sun.star.style.CellStyle")
    styles.insertByName(name, s)
    for k, v in kw.items():
        setattr(s, k, v)
    return s


def rules(sheet, rng_name, entries):
    """Conditional formats [(formula, style)], first match wins; formulas are relative to the range's first cell."""
    rng = sheet.getCellRangeByName(rng_name)
    cf = rng.ConditionalFormat
    cf.clear()
    first = sheet.getCellRangeByName(rng_name.split(":")[0]).CellAddress
    for f, s in entries:
        cf.addNew(props(Operator=FORMULA, Formula1=f, StyleName=s, SourcePosition=first))
    rng.ConditionalFormat = cf


def class_rules(c):
    """Background by class of the value in cell c: SPI and SPEI 7 classes, EDDI 11."""
    return ([(f"AND(ISNUMBER({c});NOT(DW_EDDI);{spi_slot(c)}={k})", f"dw{k}") for k in range(1, 8)]
            + [(f"AND(ISNUMBER({c});DW_EDDI;{eddi_slot(c)}={k})", f"de{k}") for k in range(1, 12)])


def put(sheet, ref, value=None, formula=None, size=None, bold=False, colour=None, align=None, merge=None, fmt=None,
        wrap=False):
    cell = sheet.getCellRangeByName(ref)
    if merge:
        sheet.getCellRangeByName(f"{ref}:{merge}").merge(True)
    if formula is not None:
        cell.setFormula(formula)
    elif value is not None:
        if isinstance(value, str):
            cell.setString(value)
        else:
            cell.setValue(value)
    if size:
        cell.CharHeight = size
    if bold:
        cell.CharWeight = 150.0
    if colour is not None:
        cell.CharColor = colour
    if align is not None:
        cell.HoriJustify = align
    if fmt is not None:
        cell.NumberFormat = fmt
    if wrap:
        cell.IsTextWrapped = True
        cell.VertJustify = uno.Enum("com.sun.star.table.CellVertJustify", "TOP")
    else:
        cell.VertJustify = VCENTER
    return cell


def number_format(doc, code):
    formats = doc.NumberFormats
    from com.sun.star.lang import Locale
    loc = Locale("en", "US", "")
    key = formats.queryKey(code, loc, False)
    return key if key != -1 else formats.addNew(code, loc)


def style_lines(chart, specs):
    """The line series of a bar chart with NumberOfLines, in order, through chart2 (the old API's row properties do
    not reach them): each spec is (colour, width, dashed), or None for a line that is there only to hold the axis."""
    lines = [ser for cs in chart.getFirstDiagram().getCoordinateSystems() for ct in cs.getChartTypes()
             if ct.ChartType.endswith("LineChartType") for ser in ct.getDataSeries()]
    for ser, spec in zip(lines, specs):
        try:
            sym = ser.Symbol
            sym.Style = uno.Enum("com.sun.star.chart2.SymbolStyle", "NONE")
            ser.Symbol = sym
        except Exception:
            pass
        if spec is None:
            ser.LineStyle = uno.Enum("com.sun.star.drawing.LineStyle", "NONE")
            continue
        colour, width, dashed = spec
        ser.Color, ser.LineWidth = colour, width
        if dashed:
            dash_ = uno.createUnoStruct("com.sun.star.drawing.LineDash")
            dash_.Style = uno.Enum("com.sun.star.drawing.DashStyle", "RECT")
            dash_.Dashes, dash_.DashLen, dash_.Distance = 1, 120, 120
            ser.LineStyle = uno.Enum("com.sun.star.drawing.LineStyle", "DASH")
            ser.LineDash = dash_


def axis_follows_mode(doc, d):
    """A y axis that scales itself, so one chart serves the mean (an unseen line holds it at -3 to 3) and the map
    modes' shares (-100 to 100, or 0 to 100). In "[>=-9]0;0" Calc keeps the minus in the conditioned section and
    drops it in the other (tested on LibreOffice 26.8 with -3.5: -3 reads -3, -100 reads 100), so share labels (-20
    and below) read as plain percentages while the mean (axis down to -4 or -5) keeps its sign."""
    d.YAxis.AutoMin = d.YAxis.AutoMax = d.YAxis.AutoStepMain = True
    d.YAxis.LinkNumberFormatToSource = False
    d.YAxis.NumberFormat = number_format(doc, "[>=-9]0;0")


def dropdown(sheet, ref, source):
    cell = sheet.getCellRangeByName(ref)
    v = cell.Validation
    v.Type = LIST
    v.Formula1 = source
    v.ShowErrorMessage = True
    v.ErrorMessage = "Choose a value from the list."
    cell.Validation = v


def _line(colour):
    from com.sun.star.table import BorderLine2
    b = BorderLine2()
    b.Color, b.OuterLineWidth, b.LineWidth = colour, 18, 18
    return b


def build(ctx, desk):
    units, slots, events, trend, enso, episodes = read_data()
    n_units = len(units)
    doc = desk.loadComponentFromURL("private:factory/scalc", "_blank", 0, props(Hidden=True))
    doc.lockControllers()
    # Class colours: SPI and SPEI in BrBG-7, EDDI in BrBG-11 (dry first), the colours the maps use for the same slots
    for n, prefix in ((7, "dw"), (11, "de")):
        for k, h in enumerate(BRBG[str(n)]):
            style(doc, f"{prefix}{k + 1}", CellBackColor=hexint(h), CharColor=ink_on(hexint(h)))
    for n in (7, 9, 11):  # text colours for the share bars: the map's colour of slot k when the mode has n slots
        for k, h in enumerate(BRBG[str(n)]):
            style(doc, f"bb{n}_{k + 1}", CharColor=0xB0B0B0 if k + 1 == (n + 1) // 2 else hexint(h))
    for n in (7, 9, 11):  # the map legend in cells: slot k of a mode with n slots, in the map's colour
        for k, h in enumerate(BRBG[str(n)]):
            style(doc, f"lg{n}_{k + 1}", CellBackColor=hexint(h), CharColor=ink_on(hexint(h)))
    style(doc, "lgNone", CellBackColor=NODATA, CharColor=INK)
    style(doc, "lgOff", CellBackColor=0xFFFFFF, CharColor=0xB0B0B0)
    style(doc, "dwPick", CharWeight=150.0, CharColor=INK)
    style(doc, "dwDry", CharColor=DRY)
    style(doc, "dwWet", CharColor=WET)

    sheets = doc.Sheets
    dash = sheets.getByIndex(0)
    dash.Name = "Dashboard"
    for i, name in enumerate(["Map kabupaten", "Map kecamatan", "Now", "Lists", "Units"], start=1):
        sheets.insertNewByName(name, i)
    now, lists, unit_sheet = (sheets.getByName(n) for n in ("Now", "Lists", "Units"))
    import_csv(desk, doc, DATA / "means.csv.gz", "Data")
    for key in MODE_KEYS:
        import_csv(desk, doc, DATA / f"shares_{key}.csv.gz", SHEET_OF[key])
    for name in ("Events", "Trend", "ENSO", "Episodes", "About"):
        sheets.insertNewByName(name, sheets.Count)
    about = sheets.getByName("About")
    for sheet in (dash, about):
        used = sheet.getCellRangeByName("A1:CZ260")
        used.CharFontName, used.CharHeight, used.CharColor = FONT, 9.0, INK

    # Tables -----------------------------------------------------------------------------------------------------------
    def table(sheet, head, rows):
        sheet.getCellRangeByPosition(0, 0, len(head) - 1, len(rows)).setDataArray(tuple(map(tuple, [head] + rows)))
        sheet.getCellRangeByPosition(0, 0, len(head) - 1, 0).CharWeight = 150.0
        return len(rows) + 1  # last row, 1-based

    unit_sheet.getCellRangeByPosition(0, 0, 0, n_units).NumberFormat = 100  # text
    last_unit = table(unit_sheet, ["code", "name", "level", "parent", "first row offset in Data", "index", "cells", "area word"],
                      [[u["code"], u["name"], u["level"], u["parent"], u["k"] * N_MONTHS, u["k"], int(u["cells"]), u["area"]]
                       for u in units])
    ev_last = table(sheets.getByName("Events"), ["key", "side", "start", "end", "months", "magnitude", "peak", "open",
                                                 "flagged"], events)
    tr_last = table(sheets.getByName("Trend"), ["key", "years", "first year", "last year", "slope per decade", "S", "z", "p",
                                                "first ten", "last ten"], trend)
    table(sheets.getByName("ENSO"), ["position", "month", "RONI", "ONI", "phase"], enso)
    ep_last = table(sheets.getByName("Episodes"), ["phase", "start", "end", "open", "peak", "peak RONI", "strength", "seasons"],
                    episodes)
    last_data = 1 + n_units * N_MONTHS
    last_share = 1 + n_units * SHARE_MONTHS
    names = doc.NamedRanges
    origin = dash.getCellByPosition(0, 0).CellAddress

    def name(n, content):
        names.addNewByName(n, content, origin, 0)

    name("DW_DATA", f"$Data.$C$2:$N${last_data}")
    name("DW_UNITS", f"$Units.$A$2:$H${last_unit}")
    def width(key):
        with gzip.open(DATA / f"shares_{key}.csv.gz", "rt", encoding="utf-8") as fh:
            return len(next(csv.reader(fh)))
    share_n = max(width(k) for k in MODE_KEYS)  # widest share table (pattern: 158 with _hd and _hw)
    share_w = col_name(share_n - 1)
    shr = {k: f"$'{SHEET_OF[k]}'.$A$1:${share_w}${last_share}" for k in MODE_KEYS}
    SH = "CHOOSE(DW_MODE;" + ";".join(shr[k] for k in MODE_KEYS) + ")"  # the share sheet of the mode shown
    SHC, SHH = shr["class"], shr["howlong"]
    E = {c: f"$Events.${c}$2:${c}${ev_last}" for c in "ABCDEFGHI"}
    EP = {c: f"$Episodes.${c}$2:${c}${ep_last}" for c in "ABCDEFGH"}

    # Lists: dropdown sources, slot labels and the selection worked out -------------------------------------------------
    kabs = [u for u in units if u["level"] == 2]
    for i, v in enumerate(INDICES):
        put(lists, f"A{i + 1}", v)
    for i, s in enumerate(SCALES):
        put(lists, f"B{i + 1}", s)
    for i, y in enumerate(YEARS):
        put(lists, f"C{i + 1}", y)
    for i, m in enumerate(MONTHS):
        put(lists, f"D{i + 1}", m)
    put(lists, "E1", "All Bali")
    for i, u in enumerate(kabs):
        put(lists, f"E{i + 2}", u["name"])
    put(lists, "F1", "All kecamatan")
    for i in range(sum(u["level"] == 3 for u in units)):
        put(lists, f"F{i + 2}", formula=f"=IF({i + 1}<=DW_KECN;INDEX($Units.$B$2:$B${last_unit};DW_KECSTART+{i});\"\")")
    for i, m in enumerate(MODES):
        put(lists, f"G{i + 1}", m)
    for i, c in enumerate(CONDITIONS):
        put(lists, f"H{i + 1}", c)
    # Slot labels: columns T..AF are the 13 mode-index combinations (mode m, index i at (m - 1) * 3 + i; driver last),
    # rows 1-11 the site's legend words, rows 13-23 the short words for the map legend
    combos = [(m, i) for m in MODE_KEYS[:4] for i in ("spi", "spei", "eddi")] + [("driver", "")]
    for j, (m, i) in enumerate(combos):
        col = col_name(19 + j)
        for s in slots:
            if s["mode"] == m and s["index"] == i:
                put(lists, f"{col}{int(s['slot'])}", s["label"])
                put(lists, f"{col}{12 + int(s['slot'])}", s["short"])
    LONG, SHORT = "$Lists.$T$1:$AF$11", "$Lists.$T$13:$AF$23"

    for n, cell in (("DW_INDEX", "$Dashboard.$B$5"), ("DW_SCALE", "$Dashboard.$C$5"), ("DW_YEAR", "$Dashboard.$D$5"),
                    ("DW_MONTHNAME", "$Dashboard.$E$5"), ("DW_KAB", "$Dashboard.$F$5"), ("DW_KEC", "$Dashboard.$H$5"),
                    ("DW_MODENAME", "$Dashboard.$B$7"), ("DW_COND", "$Dashboard.$D$7"),
                    ("DW_FROMY", "$Dashboard.$F$7"), ("DW_TOY", "$Dashboard.$G$7")):
        name(n, cell)
    U = f"$Units.$A$2:$A${last_unit}"
    rank_row = (f"OFFSET($Dashboard.${col_name(HEAT_COL)}${HEAT_ROW + 1};DW_MONTH-1;{YEARS.index(RANK_FROM)};1;"
                f"{len(YEARS) - YEARS.index(RANK_FROM)})")

    def cls(off, side):
        """Class share of the chosen unit, dry or wet side, `off` months from the chosen month."""
        r = f"(1+DW_K*{SHARE_MONTHS}+DW_POS+({off})-{SHARE_FROM})"
        a, b = ("DW_C1", "DW_C1+DW_CMID-2") if side == "dry" else ("DW_C1+DW_CMID-1", "DW_C1+DW_CN-2")
        return f"=IF(DW_POS+({off})<={SHARE_FROM};\"\";SUM(INDEX({SHC};{r};{a}):INDEX({SHC};{r};{b})))"

    def hl(a, b):
        return f"=IF(DW_SR=0;\"\";SUM(INDEX({SHH};DW_SR;DW_HL1+{a}):INDEX({SHH};DW_SR;DW_HL1+{b})))"

    def ev(col):
        return f"=IF(DW_EROW>0;INDEX({E[col]};DW_EROW);\"\")"

    helpers = [
        ("DW_MONTH", "=MATCH(DW_MONTHNAME;$Lists.$D$1:$D$12;0)"),
        ("DW_POS", "=(DW_YEAR-1950)*12+DW_MONTH"),
        ("DW_INDEXNO", "=MATCH(DW_INDEX;$Lists.$A$1:$A$3;0)"),
        ("DW_MODE", "=MATCH(DW_MODENAME;$Lists.$G$1:$G$5;0)"),
        ("DW_CONDNO", "=MATCH(DW_COND;$Lists.$H$1:$H$3;0)"),
        ("DW_EDDI", "=DW_INDEX=\"EDDI\""),
        ("DW_SIGN", "=IF(DW_EDDI;1;-1)"),
        # Over time: the window of months, either way round
        ("DW_T0", "=(MIN(DW_FROMY;DW_TOY)-1950)*12+1"),
        ("DW_T1", "=(MAX(DW_FROMY;DW_TOY)-1950)*12+12"),
        ("DW_TM", "=DW_T1-DW_T0+1"),
        ("DW_TSTEP", "=IF(DW_TM>480;10;IF(DW_TM>240;5;IF(DW_TM>132;2;1)))"),
        ("DW_TAG", "=LOWER(DW_INDEX)&TEXT(DW_SCALE;\"00\")"),
        ("DW_COL", "=MATCH(DW_TAG;$Data.$C$1:$N$1;0)"),
        ("DW_SERIES", "=DW_INDEX&\"-\"&DW_SCALE"),
        ("DW_WHEN", "=DW_MONTHNAME&\" \"&DW_YEAR"),
        ("DW_KABCODE", f"=IF(DW_KAB=\"All Bali\";\"\";INDEX({U};MATCH(DW_KAB;$Units.$B$2:$B${last_unit};0)))"),
        ("DW_KECSTART", f"=IF(DW_KABCODE=\"\";MATCH(3;$Units.$C$2:$C${last_unit};0);MATCH(DW_KABCODE;$Units.$D$2:$D${last_unit};0))"),
        ("DW_KECN", f"=IF(DW_KABCODE=\"\";COUNTIF($Units.$C$2:$C${last_unit};3);COUNTIF($Units.$D$2:$D${last_unit};DW_KABCODE))"),
        ("DW_KECCODE", f"=IF(DW_KEC=\"All kecamatan\";\"\";IFERROR(INDEX({U};DW_KECSTART-1+"
                       f"MATCH(DW_KEC;OFFSET($Units.$B$2;DW_KECSTART-1;0;DW_KECN;1);0));\"\"))"),
        ("DW_UNIT", "=IF(DW_KECCODE<>\"\";DW_KECCODE;IF(DW_KABCODE<>\"\";DW_KABCODE;\"ID51\"))"),
        ("DW_UNITNAME", "=VLOOKUP(DW_UNIT;DW_UNITS;2;0)"),
        ("DW_FIRST", "=VLOOKUP(DW_UNIT;DW_UNITS;5;0)"),
        ("DW_K", "=VLOOKUP(DW_UNIT;DW_UNITS;6;0)"),
        ("DW_AREA", "=VLOOKUP(DW_UNIT;DW_UNITS;8;0)"),
        ("DW_VALUE", "=LET(v;INDEX(DW_DATA;DW_FIRST+DW_POS;DW_COL);IF(ISNUMBER(v);v;\"\"))"),
        ("DW_VSLOT", f"=IF(ISNUMBER(DW_VALUE);IF(DW_EDDI;{eddi_slot('DW_VALUE')};{spi_slot('DW_VALUE')});\"\")"),
        ("DW_VCLASS", f"=IF(ISNUMBER(DW_VALUE);INDEX({SHORT};DW_VSLOT;DW_INDEXNO);\"\")"),
        ("DW_DRYW", "=IF(DW_EDDI;\"high demand\";\"dry\")"),
        ("DW_WETW", "=IF(DW_EDDI;\"low demand\";\"wet\")"),
        ("DW_SHOW", "=IF(DW_CONDNO=3;\"wet\";\"dry\")"),
        ("DW_DRYWC", "=UPPER(LEFT(DW_DRYW))&MID(DW_DRYW;2;99)"),
        ("DW_WETWC", "=UPPER(LEFT(DW_WETW))&MID(DW_WETW;2;99)"),
        # the mode shown: its slots, share columns and words
        ("DW_NSLOT", "=IF(DW_MODE=5;9;IF(DW_MODE=1;IF(DW_EDDI;11;7);11))"),
        ("DW_MID", "=(DW_NSLOT+1)/2"),
        ("DW_STAG", "=IF(DW_MODE=5;\"s\"&TEXT(DW_SCALE;\"00\");DW_TAG)"),
        ("DW_COMBO", "=IF(DW_MODE=5;13;(DW_MODE-1)*3+DW_INDEXNO)"),
        ("DW_SCNA", f"=IFERROR(MATCH(DW_STAG&\"_na\";INDEX({SH};1;0);0);0)"),
        ("DW_SCMIX", f"=IFERROR(MATCH(DW_STAG&\"_mixed\";INDEX({SH};1;0);0);0)"),
        ("DW_SCHD", f"=IF(DW_MODE=4;IFERROR(MATCH(DW_STAG&\"_hd\";INDEX({SH};1;0);0);0);0)"),
        ("DW_SCHW", f"=IF(DW_MODE=4;IFERROR(MATCH(DW_STAG&\"_hw\";INDEX({SH};1;0);0);0);0)"),
        ("DW_SR", f"=IF(DW_POS>{SHARE_FROM};1+DW_K*{SHARE_MONTHS}+DW_POS-{SHARE_FROM};0)"),
        ("DW_UROW", "=MATCH(DW_UNIT;$Now.$A$9:$A$75;0)"),
        ("DW_SHOK", "=INDEX($Now.$X$9:$X$75;DW_UROW)"),
        ("DW_MDRY", "=INDEX($Now.$V$9:$V$75;DW_UROW)"),
        ("DW_MWET", "=INDEX($Now.$W$9:$W$75;DW_UROW)"),
        ("DW_MPHRD", "=CHOOSE(DW_MODE;\"in a \"&DW_DRYW&\" class\";\"in a \"&DW_DRYW&\" event\";\"in a \"&DW_DRYW&\" event\";"
                     "\"in a \"&DW_DRYW&\" cluster\";\"dry on an index\")"),
        ("DW_MPHRW", "=CHOOSE(DW_MODE;\"in a \"&DW_WETW&\" class\";\"in a \"&DW_WETW&\" event\";\"in a \"&DW_WETW&\" event\";"
                     "\"in a \"&DW_WETW&\" cluster\";\"wet on an index\")"),
        # class shares of the chosen unit this month, a month and a year earlier
        ("DW_CMID", "=IF(DW_EDDI;6;4)"),
        ("DW_CN", "=IF(DW_EDDI;11;7)"),
        ("DW_C1", f"=MATCH(DW_TAG&\"_01\";INDEX({SHC};1;0);0)"),
        ("DW_CDRY0", cls(0, "dry")), ("DW_CWET0", cls(0, "wet")),
        ("DW_CDRY1", cls(-1, "dry")), ("DW_CWET1", cls(-1, "wet")),
        ("DW_CDRY12", cls(-12, "dry")), ("DW_CWET12", cls(-12, "wet")),
        # cells in an event of their own this month (how long), on each side, and for 12 months or more
        ("DW_HL1", f"=MATCH(DW_TAG&\"_01\";INDEX({SHH};1;0);0)"),
        ("DW_HLDRY", hl(0, 4)), ("DW_HLDRY12", hl(0, 1)), ("DW_HLWET", hl(5, 9)), ("DW_HLWET12", hl(8, 9)),
        # events of the unit's mean: the one running this month, and the record outside the less reliable periods
        ("DW_EKEY", "=DW_UNIT&\"|\"&DW_TAG"),
        ("DW_EFIRST", f"=IFERROR(MATCH(DW_EKEY;{E['A']};0);0)"),
        ("DW_ECOUNT", f"=COUNTIF({E['A']};DW_EKEY)"),
        ("DW_ESTART", f"=MAXIFS({E['C']};{E['A']};DW_EKEY;{E['C']};\"<=\"&DW_POS;{E['D']};\">=\"&DW_POS)"),
        ("DW_EROW", "=IF(DW_ESTART>0;DW_EFIRST-1+MATCH(DW_ESTART;OFFSET($Events.$C$2;DW_EFIRST-1;0;DW_ECOUNT;1);0);0)"),
        ("DW_ESIDE", ev("B")), ("DW_EEND", ev("D")), ("DW_EDUR", ev("E")), ("DW_EMAG", ev("F")), ("DW_EPEAK", ev("G")),
        ("DW_EOPEN", ev("H")), ("DW_EFLAG", ev("I")),
        ("DW_ESIDEW", "=IF(DW_ESIDE=\"dry\";DW_DRYW;DW_WETW)"),
        ("DW_EMRANK", f"=IF(AND(DW_EROW>0;DW_EFLAG=0);COUNTIFS({E['A']};DW_EKEY;{E['B']};DW_ESIDE;{E['I']};0;{E['F']};\">\"&DW_EMAG)+1;\"\")"),
    ]
    for s in ("dry", "wet"):
        S = s.upper()
        crit = f"{E['A']};DW_EKEY;{E['B']};\"{s}\";{E['I']};0"
        helpers += [
            (f"DW_N{S}", f"=COUNTIFS({crit})"),
            (f"DW_LONG{S}", f"=MAXIFS({E['E']};{crit})"),
            (f"DW_LONGST{S}", f"=MINIFS({E['C']};{crit};{E['E']};DW_LONG{S})"),
            (f"DW_LONGOPEN{S}", f"=COUNTIFS({crit};{E['E']};DW_LONG{S};{E['H']};1)>0"),
            (f"DW_BIG{S}", f"=MAXIFS({E['F']};{crit})"),
            (f"DW_BIGST{S}", f"=MINIFS({E['C']};{crit};{E['F']};DW_BIG{S})"),
        ]
    T = {c: f"$Trend.${c}$2:${c}${tr_last}" for c in "ABCDEFGHIJ"}
    helpers += [
        ("DW_TROW", f"=IFERROR(MATCH(DW_EKEY;{T['A']};0);0)"),
        ("DW_TYEARS", f"=IF(DW_TROW;INDEX({T['B']};DW_TROW);\"\")"),
        ("DW_TFROM", f"=IF(DW_TROW;INDEX({T['C']};DW_TROW);\"\")"),
        ("DW_TTO", f"=IF(DW_TROW;INDEX({T['D']};DW_TROW);\"\")"),
        ("DW_TSLOPE", f"=IF(DW_TROW;INDEX({T['E']};DW_TROW);\"\")"),
        ("DW_TP", f"=IF(DW_TROW;INDEX({T['H']};DW_TROW);\"\")"),
        ("DW_TFIRST", f"=IF(DW_TROW;INDEX({T['I']};DW_TROW);\"\")"),
        ("DW_TLAST", f"=IF(DW_TROW;INDEX({T['J']};DW_TROW);\"\")"),
        # El Nino and La Nina
        ("DW_RONI", f"=INDEX($ENSO.$C$2:$C${N_MONTHS + 1};DW_POS)"),
        ("DW_EPSTART", f"=MAXIFS({EP['B']};{EP['B']};\"<=\"&DW_POS;{EP['C']};\">=\"&DW_POS)"),
        ("DW_EPROW", f"=IF(DW_EPSTART>0;MATCH(DW_EPSTART;{EP['B']};0);0)"),
        ("DW_EPPHASE", f"=IF(DW_EPROW;INDEX({EP['A']};DW_EPROW);\"\")"),
        ("DW_EPSTR", f"=IF(DW_EPROW;INDEX({EP['G']};DW_EPROW);\"\")"),
        # rank among the same calendar month from 1970, as drywet-explorer ranks: by the side it is nearer
        ("DW_RN", f"=COUNT({rank_row})"),
        ("DW_RDRY", f"=IF(DW_EDDI;COUNTIF({rank_row};\">\"&DW_VALUE);COUNTIF({rank_row};\"<\"&DW_VALUE))+1"),
        ("DW_RWET", f"=IF(DW_EDDI;COUNTIF({rank_row};\"<\"&DW_VALUE);COUNTIF({rank_row};\">\"&DW_VALUE))+1"),
        ("DW_RANKOK", f"=AND(ISNUMBER(DW_VALUE);DW_YEAR>={RANK_FROM};DW_RN>=10)"),
        # the four accumulation periods this month
    ] + [(f"DW_V{s}", f"=LET(v;INDEX(DW_DATA;DW_FIRST+DW_POS;MATCH(LOWER(DW_INDEX)&\"{s:02d}\";$Data.$C$1:$N$1;0));"
                      f"IF(ISNUMBER(v);v;\"\"))") for s in SCALES] + [
        # the places inside the chosen unit, ranked by their class share on the side shown (Now, column AN)
        ("DW_INPARENT", "=IF(DW_KECCODE<>\"\";\"-\";IF(DW_KABCODE<>\"\";DW_KABCODE;\"ID51\"))"),
        ("DW_INMANY", "=IF(DW_KABCODE<>\"\";\"kecamatan\";\"kabupaten and kota\")"),
        ("DW_INONE", "=IF(DW_KABCODE<>\"\";\"kecamatan\";\"kabupaten or kota\")"),
        # the Inside table: the units under the chosen kabupaten (or Bali); a chosen kecamatan shows with its neighbours
        ("DW_INSET", "=IF(DW_KABCODE<>\"\";DW_KABCODE;\"ID51\")"),
        ("DW_INSETN", "=COUNT($Now.$AQ$9:$AQ$75)"),
        ("DW_STRONG", "=CHOOSE(DW_MODE;\"\";\"6 months or more\";\"deepening\";\"new or consecutive\";\"rain and demand together\")"),
        ("DW_DRYCOL", "=CHOOSE(DW_MODE;\"In a \"&DW_DRYW&\" class\";\"In a \"&DW_DRYW&\" event\";\"In a \"&DW_DRYW&\" event\";"
                      "\"In a \"&DW_DRYW&\" cluster\";\"Dry, any index\")"),
        ("DW_WETCOL", "=CHOOSE(DW_MODE;\"In a \"&DW_WETW&\" class\";\"In a \"&DW_WETW&\" event\";\"In a \"&DW_WETW&\" event\";"
                      "\"In a \"&DW_WETW&\" cluster\";\"Wet, any index\")"),
        ("DW_INN", "=COUNT($Now.$AN$9:$AN$75)"),
        ("DW_INOVER", "=COUNTIF($Now.$AN$9:$AN$75;\">50\")"),
    ] + [(f"DW_INNAME{i}", f"=IFERROR(INDEX($Now.$D$9:$D$75;MATCH(LARGE($Now.$AN$9:$AN$75;{i});$Now.$AN$9:$AN$75;0));\"\")")
         for i in (1, 2, 3)] + [(f"DW_INVAL{i}", f"=IFERROR(ROUND(LARGE($Now.$AN$9:$AN$75;{i});0);\"\")") for i in (1, 2, 3)]
    # El Nino and La Nina by year for the chosen calendar month: Lists rows 45-47 from column M, one column per year
    ph0, ph1 = col_name(12 + YEARS.index(RANK_FROM)), col_name(12 + len(YEARS) - 1)
    for y in range(len(YEARS)):
        c = col_name(12 + y)
        put(lists, f"{c}44", YEARS[y])
        put(lists, f"{c}45", formula=f"=INDEX($ENSO.$E$2:$E${N_MONTHS + 1};{y * 12}+DW_MONTH)")
        put(lists, f"{c}46", formula=f"=LET(v;INDEX(DW_DATA;DW_FIRST+{y * 12}+DW_MONTH;DW_COL);IF(ISNUMBER(v);v;\"\"))")
        put(lists, f"{c}47", formula=f"=IF(ISNUMBER({c}46);1;0)")
    put(lists, "L44", "year"), put(lists, "L45", "phase"), put(lists, "L46", "value"), put(lists, "L47", "has value")
    PH, PV, PF = (f"$Lists.${ph0}${r}:${ph1}${r}" for r in (45, 46, 47))
    for key, phase in (("EN", "El Niño"), ("LN", "La Niña"), ("NT", "Neutral")):
        helpers += [(f"DW_PHN{key}", f"=COUNTIFS({PH};\"{phase}\";{PF};1)"),
                    (f"DW_PHM{key}", f"=IF(DW_PHN{key}>0;AVERAGEIFS({PV};{PH};\"{phase}\");\"\")"),
                    (f"DW_PHT{key}", f"=IF(DW_PHN{key}>=3;TEXT(DW_PHM{key};\"0.00\")&\" in {phase if key != 'NT' else 'neutral'} "
                                     f"months (\"&DW_PHN{key}&\")\";\"\")")]

    # Sentences, after drywet-explorer's own (site/index.md): the This month story, then events, trend and ENSO
    poss = "DW_UNITNAME&\"'s area was\""
    helpers += [
        ("DW_S1", "=IF(NOT(ISNUMBER(DW_VALUE));DW_SERIES&\" has no value for \"&DW_UNITNAME&\" in \"&DW_WHEN&\".\";"
                  f"IF(DW_POS<={SHARE_FROM};\"Shares of area start in January 1970.\";\"In \"&DW_WHEN&\", \"&"
                  f"IF(DW_CONDNO=3;TEXT(DW_CWET0;\"0\")&\"% of \"&{poss}&\" in a \"&DW_WETW&\" class\";"
                  f"TEXT(DW_CDRY0;\"0\")&\"% of \"&{poss}&\" in a \"&DW_DRYW&\" class\"&"
                  "IF(DW_CONDNO=1;\" and \"&TEXT(DW_CWET0;\"0\")&\"% in a \"&DW_WETW&\" class\";\"\"))&\" on \"&DW_SERIES&\".\"))"),
        ("DW_S2", "=IF(NOT(ISNUMBER(DW_VALUE));\"\";IF(DW_EROW>0;\"The average over \"&DW_AREA&\" has stayed on the \"&"
                  f"DW_ESIDEW&\" side since \"&{ML('DW_ESTART')}&\", \"&{MT('DW_POS-DW_ESTART+1')}&\" by this month: an event "
                  "of the average. \"&IF(DW_EOPEN=1;IF(DW_POS=" + str(N_MONTHS) + ";\"It was still running at the end of the "
                  f"record.\";\"It was still running at the end of the record, \"&{MT('DW_EDUR')}&\" after it began.\");"
                  f"\"It lasted \"&{MT('DW_EDUR')}&\" in all, until \"&{ML('DW_EEND')}&\".\")&IF(DW_POS>{SHARE_FROM};"
                  "\" That does not mean every place stayed \"&DW_ESIDEW&\", or that the same places did. Cell by cell, \"&"
                  "TEXT(IF(DW_ESIDE=\"dry\";DW_HLDRY;DW_HLWET);\"0\")&\"% of the area was in a \"&DW_ESIDEW&\" event of its "
                  "own this month, and \"&TEXT(IF(DW_ESIDE=\"dry\";DW_HLDRY12;DW_HLWET12);\"0\")&\"% in one that had run 12 "
                  "months or more.\";\"\");\"No event was running on the average over \"&DW_AREA&\" this month.\"&"
                  f"IF(DW_POS>{SHARE_FROM};\" Cell by cell, \"&TEXT(DW_HLDRY;\"0\")&\"% of the area was in a \"&DW_DRYW&"
                  "\" event of its own and \"&TEXT(DW_HLWET;\"0\")&\"% in a \"&DW_WETW&\" one.\";\"\")))"),
        ("DW_S3", "=LET(dry;DW_SHOW=\"dry\";n;IF(dry;DW_NDRY;DW_NWET);w;IF(dry;DW_DRYW;DW_WETW);IF(n>0;\"Outside the less "
                  "reliable periods, the record holds \"&n&\" \"&w&\" \"&IF(n=1;\"event\";\"events\")&\" for \"&DW_UNITNAME&"
                  f"\" at this accumulation period. The longest began in \"&{ML('IF(dry;DW_LONGSTDRY;DW_LONGSTWET)')}&\" and ran "
                  f"for \"&{MT('IF(dry;DW_LONGDRY;DW_LONGWET)')}&IF(IF(dry;DW_LONGOPENDRY;DW_LONGOPENWET);\" and is still "
                  "running, so that length is so far\";\"\")&\".\";\"The record holds no \"&w&\" event for \"&DW_UNITNAME&"
                  "\" outside the less reliable periods at this accumulation period.\"))"),
        ("DW_S4", "=IF(NOT(DW_RANKOK);\"\";IF(DW_EDDI;\"Its mean \"&DW_SERIES&\" of \"&TEXT(DW_VALUE;\"0.00\")&\" ranks \"&"
                  f"IF(DW_RDRY<=DW_RWET;{ORD('DW_RDRY')}&\" highest\";{ORD('DW_RWET')}&\" lowest\")&\" in evaporative demand "
                  f"among the \"&DW_RN&\" \"&DW_MONTHNAME&\"s since {RANK_FROM}.\";\"Its mean \"&DW_SERIES&\" of \"&"
                  "TEXT(DW_VALUE;\"0.00\")&\" makes this the \"&IF(DW_RDRY<=DW_RWET;IF(DW_RDRY=1;\"\";"
                  f"{ORD('DW_RDRY')}&\" \")&\"driest\";IF(DW_RWET=1;\"\";{ORD('DW_RWET')}&\" \")&\"wettest\")&\" \"&"
                  f"DW_MONTHNAME&\" of the \"&DW_RN&\" since {RANK_FROM}.\"))"),
        ("DW_S5", "=IF(OR(NOT(ISNUMBER(DW_VALUE));DW_CDRY1=\"\");\"\";\"A month earlier the \"&DW_DRYW&\" share was \"&"
                  "TEXT(DW_CDRY1;\"0\")&\"% and the \"&DW_WETW&\" share \"&TEXT(DW_CWET1;\"0\")&\"%\"&IF(DW_CDRY12=\"\";\"\";"
                  "\"; a year earlier, \"&TEXT(DW_CDRY12;\"0\")&\"% and \"&TEXT(DW_CWET12;\"0\")&\"%\")&\".\")"),
        ("DW_S6", "=IF(COUNT(DW_V1;DW_V3;DW_V6;DW_V12)<4;\"\";\"Mean \"&DW_INDEX&\" over 1, 3, 6 and 12 months was \"&"
                  "TEXT(DW_V1;\"0.00\")&\", \"&TEXT(DW_V3;\"0.00\")&\", \"&TEXT(DW_V6;\"0.00\")&\" and \"&TEXT(DW_V12;\"0.00\")&"
                  "\".\"&LET(g;(DW_V12-DW_V1)*DW_SIGN;IF(g>0.5;\" The 12-month reading is \"&IF(DW_EDDI;\"higher in demand\";"
                  "\"drier\")&\" than the 1-month one.\";IF(g<-0.5;\" The 12-month reading is \"&IF(DW_EDDI;\"lower in demand\";"
                  "\"wetter\")&\" than the 1-month one.\";\"\"))))"),
        ("DW_S7", f"=IF(OR(DW_INPARENT=\"-\";DW_INN<2;DW_POS<={SHARE_FROM});\"\";LET(w;IF(DW_SHOW=\"dry\";DW_DRYW;DW_WETW);"
                  "nma;DW_INNAME1&\" (\"&DW_INVAL1&\"%)\";nmb;DW_INNAME2&\" (\"&DW_INVAL2&\"%)\";nmc;DW_INNAME3&\" (\"&DW_INVAL3&\"%)\";"
                  "IF(DW_INOVER>0;DW_INOVER&\" of \"&DW_INN&\" \"&DW_INMANY&\" had more than half their area in a \"&w&"
                  "\" class, led by \"&CHOOSE(MIN(DW_INOVER;3);nma;nma&\" and \"&nmb;nma&\", \"&nmb&\" and \"&nmc)&\".\";"
                  "IF(DW_INVAL1>0;\"No \"&DW_INONE&\" had more than half its area in a \"&w&\" class; the highest was \"&"
                  "DW_INNAME1&\" at \"&DW_INVAL1&\"%.\";\"No \"&DW_INONE&\" had any area in a \"&w&\" class.\"))))"),
        ("DW_STORY", "=TEXTJOIN(\" \";1;DW_S1;DW_S2;DW_S3;DW_S4;DW_S5;DW_S6;DW_S7)"),
        ("DW_EV1", f"=IF(DW_EROW>0;\"Running in \"&DW_WHEN&\": an event of the average on the \"&DW_ESIDEW&\" side since \"&"
                   f"{ML('DW_ESTART')}&\", \"&{MT('DW_POS-DW_ESTART+1')}&\" so far; \"&IF(DW_EOPEN=1;\"still running at the end "
                   f"of the record\";{MT('DW_EDUR')}&\" in all, to \"&{ML('DW_EEND')})&\". Magnitude \"&TEXT(DW_EMAG;\"0.00\")&"
                   "\", peak \"&TEXT(DW_EPEAK;\"0.00\")&\".\"&IF(DW_EFLAG=1;\" It falls in a less reliable period.\";\" It "
                   f"ranks \"&{ORD('DW_EMRANK')}&\" of \"&IF(DW_ESIDE=\"dry\";DW_NDRY;DW_NWET)&\" \"&DW_ESIDEW&\" events by "
                   "magnitude.\");\"No event of the average was running in \"&DW_WHEN&\".\")"),
    ]
    for s in ("dry", "wet"):
        S, W = s.upper(), f"DW_{s.upper()}W"
        helpers.append((f"DW_EV{S}", f"=IF(DW_N{S}=0;\"No \"&{W}&\" event outside the less reliable periods.\";DW_N{S}&\" \"&"
                                     f"{W}&IF(DW_N{S}=1;\" event\";\" events\")&\" outside the less reliable periods. Longest: \"&"
                                     f"{MT(f'DW_LONG{S}')}&\" from \"&{ML(f'DW_LONGST{S}')}&IF(DW_LONGOPEN{S};\" (still "
                                     f"running)\";\"\")&\". Largest by magnitude: \"&TEXT(DW_BIG{S};\"0.00\")&\", from \"&"
                                     f"{ML(f'DW_BIGST{S}')}&\".\")"))
    helpers += [
        ("DW_TRHEAD", "=\"Trend: annual mean \"&DW_SERIES&IF(DW_TROW;\", \"&DW_TFROM&\" to \"&DW_TTO;\"\")"),
        ("DW_TR", "=IF(DW_TROW=0;\"No trend: fewer than 20 complete years.\";\"Each year's value is the mean of its twelve "
                  "months. Over these \"&DW_TYEARS&\" years the annual mean moved by \"&IF(DW_TSLOPE>=0;\"+\";\"-\")&"
                  "TEXT(ABS(DW_TSLOPE);\"0.00\")&\" per decade, toward \"&IF(DW_TSLOPE*DW_SIGN>0;IF(DW_EDDI;\"higher "
                  "evaporative demand\";\"drier conditions\");IF(DW_EDDI;\"lower evaporative demand\";\"wetter conditions\"))&"
                  "\" (Theil-Sen slope; Mann-Kendall p \"&IF(DW_TP<0.001;\"below 0.001\";\"= \"&TEXT(DW_TP;\"0.000\"))&\"). The "
                  "first ten of these years average \"&TEXT(DW_TFIRST;\"0.00\")&\" and the last ten \"&TEXT(DW_TLAST;\"0.00\")&"
                  "\". \"&IF(DW_TP<0.05;\"A trend this size is unlikely to be chance alone, but that does not say what caused "
                  f"it.\";\"A trend this size could be chance.\")&\" Years before {RANK_FROM} are left out.\")"),
        ("DW_EN1", "=\"In the tropical Pacific the Relative Oceanic Niño Index stood at \"&TEXT(DW_RONI;\"0.00\")&\", \"&"
                   f"IF(DW_EPROW>0;\"the \"&{ORD('DW_POS-DW_EPSTART+1')}&\" month of a \"&DW_EPSTR&\" \"&DW_EPPHASE&\" episode "
                   f"that began in \"&{ML('DW_EPSTART')};\"in neither an El Niño nor a La Niña episode\")&\".\""),
        ("DW_EN2", "=LET(c;(DW_PHNEN>=3)+(DW_PHNLN>=3)+(DW_PHNNT>=3);IF(c<2;\"\";\"Since " + str(RANK_FROM) + ", \"&"
                   "DW_UNITNAME&\"'s mean \"&DW_SERIES&\" in \"&DW_MONTHNAME&\" has averaged \"&IF(c=3;DW_PHTEN&\", \"&"
                   "DW_PHTNT&\" and \"&DW_PHTLN;TEXTJOIN(\" and \";1;DW_PHTEN;DW_PHTNT;DW_PHTLN))&\".\"))"),
    ]
    # The paragraph of the other map modes, after the site's mode view (site/index.md, "mode view, first section").
    # Lists rows 48-49 from column M: the chosen side's share for the calendar month in every year, and whether it has one.
    def side_sum(row, side):
        """Formula text: the share of area on one side in share row `row` of the mode shown, as the site counts it."""
        sign = -1 if side == "dry" else 1
        terms = [f"IF(AND($Now.${col_name(8 + j)}$3={sign};$Now.${col_name(8 + j)}$2>0);"
                 f"N(INDEX({SH};{row};$Now.${col_name(8 + j)}$2));0)" for j in range(11)]
        hist = "DW_SCHD" if side == "dry" else "DW_SCHW"
        return (f"MIN(100;{'+'.join(terms)}+IF(DW_SCMIX>0;N(INDEX({SH};{row};DW_SCMIX));0)"
                f"-IF({hist}>0;N(INDEX({SH};{row};{hist}));0))")
    for y in range(len(YEARS)):
        c = col_name(12 + y)
        if YEARS[y] < RANK_FROM:
            continue
        row = f"(1+DW_K*{SHARE_MONTHS}+{y * 12}+DW_MONTH-{SHARE_FROM})"
        put(lists, f"{c}48", formula=f"=IF({c}49=1;IF(DW_SHOW=\"wet\";{side_sum(row, 'wet')};{side_sum(row, 'dry')});\"\")")
        put(lists, f"{c}49", formula=f"=IF(AND(DW_MODE>1;{y * 12}+DW_MONTH>{SHARE_FROM};{y * 12}+DW_MONTH<={N_MONTHS});"
                                      f"IF(N(INDEX({SH};{row};DW_SCNA))<100;1;0);0)")
    put(lists, "L48", "side share, mode"), put(lists, "L49", "has a result")
    MSH, MSF = (f"$Lists.${ph0}${r}:${ph1}${r}" for r in (48, 49))
    prev = lambda k, side: (f"=IF(DW_POS-{k}>{SHARE_FROM};{side_sum(f'(1+DW_K*{SHARE_MONTHS}+DW_POS-{k}-{SHARE_FROM})', side)};\"\")")
    pc = lambda x: f"TEXT({x};\"0\")&\"%\""
    one_kid = lambda i: (f"INDEX($Now.$D$9:$D$75;MATCH(LARGE($Now.$AQ$9:$AQ$75;{i});$Now.$AQ$9:$AQ$75;0))&\" (\"&"
                         f"ROUND(LARGE($Now.$AQ$9:$AQ$75;{i});0)&\"%)\"")
    dg = lambda k: pc(f"INDEX($Now.$I$9:$S$75;DW_UROW;{k})")
    helpers += [
        ("DW_MOK", f"=AND(DW_MODE>1;DW_POS>{SHARE_FROM};DW_SHOK)"),
        ("DW_MWD", "=CHOOSE(DW_MODE;\"\";\"in a \"&DW_DRYW&\" event\";\"in a \"&DW_DRYW&\" event\";\"in a \"&DW_DRYW&\" cluster\";"
                   "\"dry on at least one index\")"),
        ("DW_MWW", "=CHOOSE(DW_MODE;\"\";\"in a \"&DW_WETW&\" event\";\"in a \"&DW_WETW&\" event\";\"in a \"&DW_WETW&\" cluster\";"
                   "\"wet on at least one index\")"),
        ("DW_MWS", "=IF(DW_SHOW=\"wet\";DW_MWW;DW_MWD)"),
        ("DW_MSTRT", "=CHOOSE(DW_MODE;\"\";\"that had run 6 months or more\";\"that was deepening\";\"that was new or consecutive\";\"\")"),
        ("DW_MLAB", f"=IF(DW_MODE=5;\"SPI, SPEI and EDDI over \"&{MT('DW_SCALE')};DW_SERIES)"),
        ("DW_MCUR", "=IF(DW_SHOW=\"wet\";DW_MWET;DW_MDRY)"),
        ("DW_MD1", prev(1, "dry")), ("DW_MW1", prev(1, "wet")), ("DW_MD12", prev(12, "dry")), ("DW_MW12", prev(12, "wet")),
        ("DW_MRN", f"=COUNTIF({MSF};1)"),
        ("DW_MRANK", f"=COUNTIFS({MSH};\">\"&DW_MCUR;{MSF};1)+1"),
        ("DW_MOVER", "=COUNTIF($Now.$AQ$9:$AQ$75;\">50\")"),
        ("DW_MKIDS", "=IF(DW_KECCODE<>\"\";0;COUNTIF($Now.$AQ$9:$AQ$75;\">-0.5\"))"),
        ("DW_M1", f"=IF(DW_MODE=1;\"\";IF(DW_POS<={SHARE_FROM};\"Shares of area start in January 1970, so there is no result for \"&"
                  "DW_UNITNAME&\" in \"&DW_WHEN&\".\";IF(NOT(DW_SHOK);\"There is no result for \"&DW_UNITNAME&\" in \"&DW_WHEN&"
                  "\" at this index and accumulation period\"&IF(DW_MODE=4;\": the pattern needs 12 months of values first\";\"\")&\".\";"
                  f"\"In \"&DW_WHEN&\", \"&IF(DW_MODE=5;\"reading \"&DW_MLAB&\" together, \";\"\")&{pc('DW_MDRY')}&\" of \"&"
                  f"DW_UNITNAME&\"'s cell area was \"&DW_MWD&\" and \"&{pc('DW_MWET')}&\" \"&DW_MWW&IF(DW_MODE=5;\"\";\" on \"&"
                  "DW_SERIES)&\".\")))"),
        ("DW_M2", "=IF(NOT(DW_MOK);\"\";IF(DW_MODE=5;IF(DW_SHOW=\"dry\";\"By driver: \"&" + dg(1) + "&\" of the area had a rain "
                  "deficit and high evaporative demand together, \"&" + dg(2) + "&\" a rain deficit without high demand, \"&" + dg(3)
                  + "&\" high demand without a rain deficit, and \"&" + dg(4) + "&\" only the water balance beyond the level.\";"
                  "\"By driver: \"&" + dg(9) + "&\" of the area had excess rain and low evaporative demand together, \"&" + dg(8)
                  + "&\" excess rain without low demand, \"&" + dg(7) + "&\" low demand without excess rain, and \"&" + dg(6)
                  + "&\" only the water balance beyond the level.\")&IF(INDEX($Now.$U$9:$U$75;DW_UROW)>=1;\" A further \"&"
                  + pc("INDEX($Now.$U$9:$U$75;DW_UROW)") + "&\" was dry on one index and wet on another, and is counted on both "
                  "sides in the totals but in none of the drivers.\";\"\");" + pc("INDEX($Now.$AO$9:$AO$75;DW_UROW)")
                  + "&\" of the area was \"&DW_MWD&\" \"&DW_MSTRT&\", and \"&" + pc("INDEX($Now.$AP$9:$AP$75;DW_UROW)")
                  + "&\" \"&DW_MWW&\" \"&DW_MSTRT&\".\"))"),
        ("DW_M3", "=IF(NOT(DW_MOK);\"\";\"The largest single entry of the map's legend was \"&CHAR(34)&"
                  "INDEX($Now.$I$6:$S$6;INDEX($Now.$AJ$9:$AJ$75;DW_UROW))&CHAR(34)&\", covering \"&"
                  "INT(MAX(INDEX($Now.$Y$9:$AI$75;DW_UROW;0))/1000)&\"% of the area.\")"),
        ("DW_M4", "=IF(NOT(DW_MOK);\"\";LET(mb;IF(ISNUMBER(DW_MD1);\"a month earlier the shares were \"&" + pc("DW_MD1")
                  + "&\" and \"&" + pc("DW_MW1") + ";\"\");yb;IF(ISNUMBER(DW_MD12);\"a year earlier, \"&" + pc("DW_MD12")
                  + "&\" and \"&" + pc("DW_MW12") + ";\"\");jn;TEXTJOIN(\"; \";1;mb;yb);IF(jn=\"\";\"\";UPPER(LEFT(jn))&MID(jn;2;999)&\".\")))"),
        ("DW_M5", f"=IF(AND(DW_MOK;DW_MRN>=10;DW_MCUR>0);\"Its share \"&DW_MWS&\" is the \"&IF(DW_MRANK=1;\"largest\";"
                  f"{ORD('DW_MRANK')}&\" largest\")&\" of the \"&DW_MRN&\" \"&DW_MONTHNAME&\"s since {RANK_FROM}.\";\"\")"),
        ("DW_M6", "=IF(OR(NOT(DW_MOK);DW_MKIDS<2);\"\";IF(DW_MOVER>0;DW_MOVER&\" of \"&DW_MKIDS&\" \"&DW_INMANY&\" had more than "
                  "half their area \"&DW_MWS&\", led by \"&CHOOSE(MIN(DW_MOVER;3);" + one_kid(1) + ";" + one_kid(1) + "&\" and \"&"
                  + one_kid(2) + ";" + one_kid(1) + "&\", \"&" + one_kid(2) + "&\" and \"&" + one_kid(3) + ")&\".\";"
                  "IF(LARGE($Now.$AQ$9:$AQ$75;1)>0.5;\"No \"&DW_INONE&\" had more than half its area \"&DW_MWS&\"; the highest was "
                  "\"&INDEX($Now.$D$9:$D$75;MATCH(LARGE($Now.$AQ$9:$AQ$75;1);$Now.$AQ$9:$AQ$75;0))&\" at \"&"
                  "ROUND(LARGE($Now.$AQ$9:$AQ$75;1);0)&\"%.\";\"No \"&DW_INONE&\" had any area \"&DW_MWS&\".\")))"),
    ]
    for key, phase in (("EN", "El Niño"), ("LN", "La Niña"), ("NT", "Neutral")):
        helpers += [(f"DW_MPN{key}", f"=COUNTIFS({PH};\"{phase}\";{MSF};1)"),
                    (f"DW_MPT{key}", f"=IF(DW_MPN{key}>=3;TEXT(AVERAGEIFS({MSH};{PH};\"{phase}\";{MSF};1);\"0\")&\"% in "
                                     f"{phase if key != 'NT' else 'neutral'} months (\"&DW_MPN{key}&\")\";\"\")")]
    helpers += [
        ("DW_M7", "=IF(NOT(DW_MOK);\"\";DW_EN1&LET(c;(DW_MPNEN>=3)+(DW_MPNLN>=3)+(DW_MPNNT>=3);IF(c<2;\"\";\" Since "
                  + str(RANK_FROM) + ", the share of \"&DW_UNITNAME&\"'s area \"&DW_MWS&\" in \"&DW_MONTHNAME&\" has averaged \"&"
                  "IF(c=3;DW_MPTEN&\", \"&DW_MPTNT&\" and \"&DW_MPTLN;TEXTJOIN(\" and \";1;DW_MPTEN;DW_MPTNT;DW_MPTLN))&\".\")))"),
        ("DW_MSTORY", "=TEXTJOIN(\" \";1;DW_M1;DW_M2;DW_M3;DW_M4;DW_M5;DW_M6;DW_M7)"),
    ]
    put(lists, "J1", "Worked out from the dropdowns", bold=True)
    for i, (n, f) in enumerate(helpers):
        put(lists, f"J{i + 2}", n)
        put(lists, f"K{i + 2}", formula=f)
        name(n, f"$Lists.$K${i + 2}")
    # The 36 months up to the chosen one: position, value, label, dry part, wet part (chart source O2:Q37)
    put(lists, "M1", "Last 36 months", bold=True)
    for k in range(36):
        r = k + 2
        put(lists, f"M{r}", formula=f"=DW_POS-36+{k + 1}")
        put(lists, f"N{r}", formula=f"=IF(M{r}>=1;LET(v;INDEX(DW_DATA;DW_FIRST+M{r};DW_COL);IF(ISNUMBER(v);v;\"\"));\"\")")
        put(lists, f"O{r}", formula=f"=IF(M{r}>=1;LEFT({ML(f'M{r}')};3)&\" \"&RIGHT(1950+INT((M{r}-1)/12);2);\"\")")
        # This month: the mean as a bar on its side (EDDI's high demand up)
        put(lists, f"P{r}", formula=f"=IF(OR(DW_MODE>1;NOT(ISNUMBER(N{r})));0;IF(DW_EDDI;MAX(N{r};0);MIN(N{r};0)))")
        put(lists, f"Q{r}", formula=f"=IF(OR(DW_MODE>1;NOT(ISNUMBER(N{r})));0;IF(DW_EDDI;MIN(N{r};0);MAX(N{r};0)))")
    # The chart's own block (L36_HELP): label, every slot of the mode shown as a share of the area (the 27 series of
    # SLOT_SERIES, the ones of the mode's palette size filled, as in Over time's share chart), the mean's two bars, two
    # unseen bars that hold the axis at -3 to 3 for the mean, then the no-value share and the share-table row.
    assert MODE_SS + 19 < L36_HELP - 1, "the 36-month block runs into the map modes' rows on Lists"
    put(lists, f"M{L36_HELP - 2}", "Last 36 months, as charted", bold=True)
    c_mean = 13 + len(SLOT_SERIES)  # AO: the mean, dry; AP wet; AQ, AR the unseen bars; AS no value; AT share row
    for j, h in enumerate(["label"] + [f"{n}:{k}" for n, k in SLOT_SERIES] + ["mean dry", "mean wet", "axis up", "axis down",
                                                                              "no value", "share row"]):
        put(lists, f"{col_name(12 + j)}{L36_HELP - 1}", h)
    NA_, QR = col_name(c_mean + 4), col_name(c_mean + 5)
    l36 = []
    for k in range(36):
        r, src = L36_HELP + k, k + 2
        row = [f"=O{src}"]
        for n, sl in SLOT_SERIES:
            if sl != (n + 1) // 2:
                row.append(f"=IF(OR(DW_MODE=1;DW_NSLOT<>{n};{QR}{r}=0;INDEX($Now.$I$4:$S$4;{sl})=0;INDEX($Now.$I$2:$S$2;{sl})=0);0;"
                           f"N(INDEX({SH};{QR}{r};INDEX($Now.$I$2:$S$2;{sl}))))")
            else:  # the middle: what the other slots and no value leave (driver's mixed, a side Conditions leaves out)
                g0 = 13 + SLOT_SERIES.index((n, n))
                others = [col_name(g0 + x) for x in range(n) if (n, n - x) != (n, sl)]
                row.append(f"=IF(OR(DW_MODE=1;DW_NSLOT<>{n};{QR}{r}=0);0;MAX(0;100-{NA_}{r}-" + "-".join(f"{c}{r}" for c in others) + "))")
        mp, mq = col_name(c_mean), col_name(c_mean + 1)
        row += [f"=P{src}", f"=Q{src}", f"=IF(DW_MODE>1;0;MAX(0;3-MAX(0;{mp}{r})-MAX(0;{mq}{r})))",
                f"=IF(DW_MODE>1;0;MIN(0;-3-MIN(0;{mp}{r})-MIN(0;{mq}{r})))",
                f"=IF(OR({QR}{r}=0;DW_SCNA=0);0;N(INDEX({SH};{QR}{r};DW_SCNA)))",
                f"=IF(AND(DW_MODE>1;M{src}>{SHARE_FROM});1+DW_K*{SHARE_MONTHS}+M{src}-{SHARE_FROM};0)"]
        l36.append(tuple(row))
    lists.getCellRangeByName(f"M{L36_HELP}:{QR}{L36_HELP + 35}").setFormulaArray(tuple(l36))

    # Now: every unit this month in the mode shown (rows 9-75). Columns I..S hold the share of slots 1-11, Y..AI their
    # scores; a unit's map slot is the one with the largest share (ties: the middle slot, then the drier). Rows 1-6 say
    # what each slot column is for the mode shown.
    put(now, "A1", "slot")
    for j in range(11):
        k, c, sc = j + 1, col_name(8 + j), col_name(24 + j)
        put(now, f"{c}1", k)
        put(now, f"{sc}1", k)
        put(now, f"{c}2", formula=f"=IF(OR({c}1>DW_NSLOT;{c}1=DW_MID);0;IFERROR(MATCH(DW_STAG&\"_\"&TEXT({c}1;\"00\");"
                                  f"INDEX({SH};1;0);0);0))")
        put(now, f"{c}3", formula=f"=IF({c}1>DW_NSLOT;0;IF({c}1<DW_MID;IF(AND(DW_MODE=3;{c}1=5);0;-1);"
                                  f"IF({c}1>DW_MID;IF(AND(DW_MODE=3;{c}1=7);0;1);0)))")
        put(now, f"{c}4", formula=f"=IF({c}1<DW_MID;DW_CONDNO<>3;IF({c}1>DW_MID;DW_CONDNO<>2;1))*1")
        put(now, f"{c}5", formula=f"=IF({c}1>DW_NSLOT;\"\";INDEX({SHORT};{c}1;DW_COMBO))")
        put(now, f"{c}6", formula=f"=IF({c}1>DW_NSLOT;\"\";INDEX({LONG};{c}1;DW_COMBO))")
        # the site's second figure per side: how long 6 months or more, status deepening, pattern new or consecutive,
        # driver rain and demand together (palette.js `words.strong`)
        put(now, f"{c}7", formula=f"=IF({c}1>DW_NSLOT;0;CHOOSE(DW_MODE;0;OR({c}1<=3;{c}1>=9);OR({c}1=1;{c}1=11);"
                                  f"OR({c}1=2;{c}1=3;{c}1=9;{c}1=10);OR({c}1=1;{c}1=9))*1)")
    for r, label in enumerate(["share column", "side (-1 dry, 1 wet, 0 neither; status 'ended' is neither)",
                               "kept by Conditions", "map label", "label", "strong (the site's second figure)"], start=2):
        put(now, f"A{r}", label)
    head = (["code", "level", "parent", "name", "index", "mean", "class slot", "share row"] + [f"slot {k}" for k in range(1, 12)]
            + ["no value", "mixed", "side dry", "side wet", "has shares"] + [f"score {k}" for k in range(1, 12)]
            + ["map slot", "map label", "class dry", "class wet", "inside, ranked", "side dry, strong", "side wet, strong",
               "inside table order", "grid cells"])
    now.getCellRangeByPosition(0, 7, len(head) - 1, 7).setDataArray((tuple(head),))
    now.getCellRangeByPosition(0, 7, len(head) - 1, 7).CharWeight = 150.0
    now.getCellRangeByPosition(0, 8, 0, 8 + n_units).NumberFormat = 100
    now.getCellRangeByPosition(0, 8, 4, 7 + n_units).setDataArray(
        tuple((u["code"], u["level"], u["parent"], u["name"], u["k"]) for u in units))
    rows_f = []
    for i in range(n_units):
        r = 9 + i
        f = [f"=LET(v;INDEX(DW_DATA;$E{r}*{N_MONTHS}+DW_POS;DW_COL);IF(ISNUMBER(v);v;\"\"))",
             f"=IF(ISNUMBER($F{r});IF(DW_EDDI;{eddi_slot(f'$F{r}')};{spi_slot(f'$F{r}')});\"\")",
             f"=IF(DW_POS>{SHARE_FROM};1+$E{r}*{SHARE_MONTHS}+DW_POS-{SHARE_FROM};0)"]
        f += [f"=IF(AND($H{r}>0;{col_name(8 + j)}$2>0);N(INDEX({SH};$H{r};{col_name(8 + j)}$2));0)" for j in range(11)]
        f += [f"=IF(AND($H{r}>0;DW_SCNA>0);N(INDEX({SH};$H{r};DW_SCNA));100)",
              f"=IF(AND($H{r}>0;DW_SCMIX>0);N(INDEX({SH};$H{r};DW_SCMIX));0)",
              # driver: mixed is on both sides, as on the site; whole-percent slots can add up to 101
              # pattern: historical is not a cluster in the final month, so it is not on a side (site palette.js)
              f"=MIN(100;SUMPRODUCT($I{r}:$S{r};($I$3:$S$3=-1)*1)+IF(DW_MODE=5;$U{r};0)"
              f"-IF(AND(DW_SCHD>0;$H{r}>0);N(INDEX({SH};$H{r};DW_SCHD));0))",
              f"=MIN(100;SUMPRODUCT($I{r}:$S{r};($I$3:$S$3=1)*1)+IF(DW_MODE=5;$U{r};0)"
              f"-IF(AND(DW_SCHW>0;$H{r}>0);N(INDEX({SH};$H{r};DW_SCHW));0))",
              f"=AND($H{r}>0;$T{r}<100)"]
        for j in range(11):
            k = col_name(24 + j)
            f.append(f"=IF({k}$1>DW_NSLOT;-1;IF({k}$1=DW_MID;MAX(0;100-$T{r}-SUMPRODUCT($I{r}:$S{r};$I$4:$S$4));"
                     f"INDEX($I{r}:$S{r};{k}$1)*INDEX($I$4:$S$4;{k}$1))*1000+IF({k}$1=DW_MID;500;11-{k}$1))")
        f += [f"=IF(DW_MODE=1;IF($G{r}=\"\";\"\";IF(AND(DW_CONDNO=2;$G{r}>DW_MID);DW_MID;IF(AND(DW_CONDNO=3;$G{r}<DW_MID);"
              f"DW_MID;$G{r})));IF($X{r};MATCH(MAX($Y{r}:$AI{r});$Y{r}:$AI{r};0);\"\"))",
              f"=IF($AJ{r}=\"\";\"\";REPT({ZWSP};$AJ{r})&INDEX($I$5:$S$5;$AJ{r}))",
              f"=IF($H{r}=0;\"\";SUM(INDEX({SHC};$H{r};DW_C1):INDEX({SHC};$H{r};DW_C1+DW_CMID-2)))",
              f"=IF($H{r}=0;\"\";SUM(INDEX({SHC};$H{r};DW_C1+DW_CMID-1):INDEX({SHC};$H{r};DW_C1+DW_CN-2)))",
              f"=IF(AND($C{r}=DW_INPARENT;ISNUMBER($AL{r}));IF(DW_SHOW=\"dry\";$AL{r};$AM{r})-ROW()/100000;\"\")",
              f"=IF($X{r};SUMPRODUCT($I{r}:$S{r};($I$3:$S$3=-1)*($I$7:$S$7=1));\"\")",
              f"=IF($X{r};SUMPRODUCT($I{r}:$S{r};($I$3:$S$3=1)*($I$7:$S$7=1));\"\")",
              f"=IF($C{r}=DW_INSET;IF($X{r};IF(DW_SHOW=\"wet\";$W{r};$V{r});-1)-ROW()/100000;\"\")",
              f"={units[i]['cells']}"]
        rows_f.append(tuple(f))
    now.getCellRangeByPosition(5, 8, 5 + len(rows_f[0]) - 1, 7 + n_units).setFormulaArray(tuple(rows_f))

    # Dashboard ------------------------------------------------------------------------------------------------------
    cols, rows = dash.Columns, dash.Rows
    cols.getByIndex(0).Width = 600
    for c in range(1, 9):
        cols.getByIndex(c).Width = 2400
    cols.getByIndex(9).Width = 800
    cols.getByIndex(10).Width = 1100
    for c in range(HEAT_COL, HEAT_COL + len(YEARS)):
        cols.getByIndex(c).Width = 235
    cols.getByIndex(HEAT_COL + len(YEARS)).Width = 600
    rows.getByIndex(0).Height = 1300
    rows.getByIndex(1).Height = 600
    for r in range(2, 160):
        rows.getByIndex(r).Height = 500
    last_heat = col_name(HEAT_COL + len(YEARS) - 1)
    pct = number_format(doc, '0"%"')

    put(dash, "B1", "Dry and wet in Bali, 1950 to 2025", size=20, bold=True)
    put(dash, "B2", "Monthly SPI, SPEI and EDDI for Bali, its 9 kabupaten and kota, and its 57 kecamatan. "
                    "Data: drywet-explorer (TerraClimate). Maps: Location Maps. Choose in the grey boxes.", colour=MUTED)
    # Two rows of boxes on the wide columns B to I. Calc draws a dropdown's arrow just right of the box, cut to the
    # width of the next column, so on the 2.35 mm heatmap columns it showed only a sliver; here every box is followed
    # by a wide column, as Index to Kecamatan are.
    for ref, text in [("B4", "Index"), ("C4", "Months"), ("D4", "Year"), ("E4", "Month"), ("F4", "Kabupaten or kota"),
                      ("H4", "Kecamatan"), ("B6", "Map shows"), ("D6", "Conditions"), ("F6", "From year"),
                      ("G6", "To year")]:
        put(dash, ref, text, size=8, colour=MUTED)
    for ref, value, merge in [("B5", "SPI", None), ("C5", 3, None), ("D5", 2025, None), ("E5", "December", None),
                              ("F5", "All Bali", "G5"), ("H5", "All kecamatan", "I5"), ("B7", "This month", "C7"),
                              ("D7", "Dry and wet", "E7"), ("F7", 2016, None), ("G7", 2025, None)]:
        put(dash, ref, value, size=11, bold=True, align=LEFT, merge=merge).CellBackColor = PICK
    put(dash, "K7", "Driver reads SPI, SPEI and EDDI together. Shares of area start in 1970. The two years set the "
                    "charts under Over time.", size=8, colour=MUTED, merge=f"{last_heat}7")
    # a rule between what you choose (above) and what it shows (below)
    rows.getByIndex(7).Height = 400
    rule = _line(INK)
    rule.OuterLineWidth = rule.LineWidth = 35
    dash.getCellRangeByName(f"B8:{last_heat}8").BottomBorder = rule
    dropdown(dash, "B5", "$Lists.$A$1:$A$3")
    dropdown(dash, "C5", "$Lists.$B$1:$B$4")
    dropdown(dash, "D5", f"$Lists.$C$1:$C${len(YEARS)}")
    dropdown(dash, "E5", "$Lists.$D$1:$D$12")
    dropdown(dash, "F5", f"$Lists.$E$1:$E${len(kabs) + 1}")
    dropdown(dash, "H5", "OFFSET($Lists.$F$1;0;0;DW_KECN+1;1)")
    dropdown(dash, "B7", "$Lists.$G$1:$G$5")
    dropdown(dash, "D7", "$Lists.$H$1:$H$3")
    dropdown(dash, "F7", f"$Lists.$C$1:$C${len(YEARS)}")
    dropdown(dash, "G7", f"$Lists.$C$1:$C${len(YEARS)}")

    # Four tiles: dry share, wet share (of the mode shown), the mean and its class and rank, the event of the mean
    rank_short = (f"IF(DW_RANKOK;\"; \"&IF(DW_RDRY<=DW_RWET;{ORD('DW_RDRY')}&IF(DW_EDDI;\" highest\";\" driest\");"
                  f"{ORD('DW_RWET')}&IF(DW_EDDI;\" lowest\";\" wettest\"))&\" of \"&DW_RN;\"\")")
    tiles = [
        ("B", "=\"Area \"&DW_MPHRD", f"=IF(OR(NOT(DW_SHOK);DW_CONDNO=3);\"-\";TEXT(DW_MDRY;\"0\")&\"%\")",
         f"=IF(DW_POS<={SHARE_FROM};\"shares of area start in 1970\";IF(DW_CONDNO=3;\"not shown: Wet only\";DW_UNITNAME))", DRY),
        ("D", "=\"Area \"&DW_MPHRW", f"=IF(OR(NOT(DW_SHOK);DW_CONDNO=2);\"-\";TEXT(DW_MWET;\"0\")&\"%\")",
         f"=IF(DW_POS<={SHARE_FROM};\"shares of area start in 1970\";IF(DW_CONDNO=2;\"not shown: Dry only\";DW_UNITNAME))", WET),
        ("F", "=DW_SERIES&\", \"&DW_WHEN", "=DW_VALUE",
         f"=IF(ISNUMBER(DW_VALUE);DW_VCLASS&{rank_short};\"no value\")", None),
        ("H", "=\"The average over \"&DW_AREA", f"=IF(DW_EROW>0;{MT('DW_POS-DW_ESTART+1')};\"No event\")",
         f"=IF(DW_EROW>0;\"on the \"&DW_ESIDEW&\" side, since \"&{ML('DW_ESTART')}&IF(DW_EFLAG=1;\" (less reliable)\";\"\");"
         "\"not in an event this month\")", None),
    ]
    nxt = {"B": "C", "D": "E", "F": "G", "H": "I"}
    for c, label, big, small, colour in tiles:
        put(dash, f"{c}9", formula=label, size=8, colour=MUTED, merge=f"{nxt[c]}9")
        put(dash, f"{c}10", formula=big, size=20 if c == "F" else 16, bold=True, align=CENTER, merge=f"{nxt[c]}11",
            colour=colour, fmt=number_format(doc, "0.00") if c == "F" else None)
        put(dash, f"{c}12", formula=small, size=8, colour=MUTED, merge=f"{nxt[c]}12")
        dash.getCellRangeByName(f"{c}10:{nxt[c]}11").CellBackColor = 0xF7F7F8
    rules(dash, "F10:G11", class_rules("$F$10"))
    rules(dash, "H10:I11", [("DW_ESIDE=\"dry\"", "dwDry"), ("DW_ESIDE=\"wet\"", "dwWet")])

    put(dash, "B14", "Kabupaten and kota", size=11, bold=True)
    put(dash, "F14", formula="=\"Kecamatan\"&IF(DW_KAB=\"All Bali\";\"\";\" of \"&DW_KAB&\", the rest in grey\")", size=11,
        bold=True)

    # The maps' legend again, in cells, at a size that can be read: both maps share it. Slot k of n in BrBG-n, as
    # Location Maps colours unique values; the entry after the last slot is no value (and kecamatan not chosen).
    # A slot that Conditions leaves out shows its words in grey on white.
    for e in range(LEGEND_CELLS):
        k, r, c = e + 1, LEGEND_ROW + e // 4, col_name(1 + 2 * (e % 4))
        put(dash, f"{c}{r}", formula=f"=IF({k}<=DW_NSLOT;INDEX($Now.$I$5:$S$5;{k});IF({k}=DW_NSLOT+1;\"No value, or not chosen\";\"\"))",
            merge=f"{col_name(2 + 2 * (e % 4))}{r}", align=CENTER, size=8)
        entries = [(f"AND({k}<=DW_NSLOT;INDEX($Now.$I$4:$S$4;{k})=0)", "lgOff")]
        entries += [(f"DW_NSLOT={n}", f"lg{n}_{k}") for n in (7, 9, 11) if k <= n]
        entries += [(f"DW_NSLOT={n}", "lgNone") for n in (7, 9, 11) if k == n + 1]
        rules(dash, f"{c}{r}", entries)
        rng = dash.getCellRangeByName(f"{c}{r}:{col_name(2 + 2 * (e % 4))}{r}")
        tb = rng.TableBorder2
        gap = _line(0xFFFFFF)
        gap.OuterLineWidth = gap.LineWidth = 70
        tb.RightLine, tb.BottomLine, tb.IsRightLineValid, tb.IsBottomLineValid = gap, gap, True, True
        rng.TableBorder2 = tb  # white gaps between the entries

    # Under the maps: the story, the share of area by slot, events, trend, El Nino and La Nina
    put(dash, "B37", formula="=\"In words: \"&IF(DW_MODE=1;\"\";DW_MODENAME&\", \")&DW_UNITNAME&\", \"&IF(DW_MODE=5;"
                             "DW_SCALE&\" months\";DW_SERIES)&\", \"&DW_WHEN", size=11, bold=True)
    put(dash, "B38", formula="=IF(DW_MODE=1;DW_STORY;DW_MSTORY)", merge="I45", wrap=True)
    put(dash, "B47", formula="=\"Share of area: \"&IF(DW_MODE=1;\"class\";LOWER(DW_MODENAME))&IF(DW_MODE=5;\" at \"&DW_SCALE&"
                             "\" months\";\", \"&DW_SERIES)&\", \"&DW_UNITNAME&\", \"&DW_WHEN", size=11, bold=True)
    sel = "INDEX($Now.$I$9:$S$75;DW_UROW;{k})"
    for j in range(11):
        k, r = j + 1, 48 + j
        put(dash, f"B{r}", formula=f"=IF({k}>DW_NSLOT;\"\";INDEX($Now.$I$6:$S$6;{k}))", merge=f"E{r}")
        put(dash, f"F{r}", formula=f"=IF(OR({k}>DW_NSLOT;NOT(DW_SHOK));\"\";IF(INDEX($Now.$I$4:$S$4;{k})=0;\"not shown\";"
                                   f"IF({k}=DW_MID;MAX(0;100-INDEX($Now.$T$9:$T$75;DW_UROW)-SUM(INDEX($Now.$I$9:$S$75;DW_UROW;0))"
                                   f"-INDEX($Now.$U$9:$U$75;DW_UROW));{sel.format(k=k)})))", align=RIGHT, fmt=pct)
        put(dash, f"G{r}", formula=f"=IF(ISNUMBER(F{r});REPT(\"█\";ROUND(F{r}/4));\"\")", merge=f"I{r}", size=8)
        rules(dash, f"G{r}:I{r}", [(f"DW_NSLOT={n}", f"bb{n}_{k}") for n in (7, 9, 11) if k <= n])
    put(dash, "B59", formula="=IF(NOT(DW_SHOK);\"\";IF(DW_MODE=5;\"Mixed: dry on one index, wet on another\";\"No value\"))",
        merge="E59", colour=MUTED)
    put(dash, "F59", formula="=IF(NOT(DW_SHOK);\"\";INDEX(IF(DW_MODE=5;$Now.$U$9:$U$75;$Now.$T$9:$T$75);DW_UROW))",
        align=RIGHT, fmt=pct, colour=MUTED)
    put(dash, "G59", formula="=IF(ISNUMBER(F59);REPT(\"█\";ROUND(F59/4));\"\")", merge="I59", size=8, colour=0xB0B0B0)
    put(dash, "B60", formula=f"=IF(DW_POS<={SHARE_FROM};\"Shares of area start in January 1970.\";\"Share of the area of "
                             "every grid cell that touches \"&DW_UNITNAME&\", in whole percent. \"&IF(DW_CONDNO>1;\"Conditions "
                             "shows one side; on the map the other side counts as \"&LOWER(INDEX($Now.$I$5:$S$5;DW_MID))&\". \";"
                             "\"\")&IF(DW_MODE=1;\"On the maps a unit takes the class of its mean.\";\"On the maps a unit "
                             "takes the slot with its largest share (a tie goes to the middle, then to the drier).\"))",
        size=7, colour=MUTED, merge="I61", wrap=True)
    put(dash, "B62", formula="=\"Events of the average over \"&DW_AREA&\", \"&DW_SERIES", size=11, bold=True)
    for r, n in ((63, "DW_EV1"), (65, "DW_EVDRY"), (67, "DW_EVWET")):
        put(dash, f"B{r}", formula=f"={n}", merge=f"I{r + 1}", wrap=True)
    put(dash, "B69", "An event of the mean begins when it reaches 1.0 on a side (SPI and SPEI -1.0 dry, EDDI +1.0 high "
                     "demand) and runs until it crosses zero. Magnitude is the sum of the absolute mean over its months. "
                     "drywet-explorer marks the less reliable periods; in Bali, 1950 to 1969.", size=7, colour=MUTED,
        merge="I70", wrap=True)
    # in the map modes, the site's "Trend: annual mean share of area" (Lists from MODE_HELP), as words
    put(dash, "B71", formula=f"=IF(DW_MODE=1;DW_TRHEAD;\"Trend: annual mean share of area, \"&IF(DW_CONDNO=3;$Lists.$N${MODE_TS + 8};"
                             f"$Lists.$M${MODE_TS + 8}))", size=11, bold=True)
    put(dash, "B72", formula=f"=IF(DW_MODE=1;DW_TR;\"Each year's value is the mean of its twelve monthly shares of \"&DW_UNITNAME&"
                             f"\"'s area. \"&IF(DW_CONDNO<>3;$Lists.$M${MODE_TS + 7}&\" \";\"\")&IF(DW_CONDNO<>2;"
                             f"$Lists.$N${MODE_TS + 7}&\" \";\"\")&\"Neither says what caused it. Shares start in 1970.\")",
        merge="I74", wrap=True)
    put(dash, "B76", "El Niño and La Niña", size=11, bold=True)
    put(dash, "B77", formula="=DW_EN1", merge="I78", wrap=True)
    put(dash, "B79", formula="=DW_EN2", merge="I80", wrap=True)
    put(dash, "B81", "RONI from NOAA CPC, as drywet-explorer stores it. An episode is five or more overlapping three-month "
                     "seasons at 0.5 or beyond.", size=7, colour=MUTED, merge="I82", wrap=True)

    # Kabupaten and kota this month, as bars of text
    # Inside: the units under the chosen area this month, sorted by their dry share (wet with Wet only), as the site's
    # "Inside" table. A chosen kecamatan is shown in bold among its neighbours.
    ins = 83
    put(dash, f"B{ins}", formula="=\"Inside \"&VLOOKUP(DW_INSET;DW_UNITS;2;0)&IF(DW_MODE=1;\"\";\": \"&LOWER(DW_MODENAME))&\", \"&DW_WHEN",
        size=11, bold=True)
    rows.getByIndex(ins).Height = 900
    heads = [("B", "=IF(DW_KABCODE<>\"\";\"Kecamatan\";\"Kabupaten or kota\")", "C", LEFT),
             ("D", "=DW_DRYCOL&\", %\"", None, RIGHT),
             ("E", "=IF(DW_MODE=1;\"\";DW_STRONG&\", %\")", None, RIGHT),
             ("F", "=DW_WETCOL&\", %\"", None, RIGHT),
             ("G", "=IF(DW_MODE=1;\"\";DW_STRONG&\", %\")", None, RIGHT),
             ("H", "=\"Mean \"&DW_SERIES", None, CENTER),
             ("I", "Grid cells", None, RIGHT)]
    for c, f, m, al in heads:
        cell = put(dash, f"{c}{ins + 1}", formula=f if f.startswith("=") else None, value=None if f.startswith("=") else f,
                   size=8, colour=MUTED, align=al, merge=f"{m}{ins + 1}" if m else None, wrap=True)
    dash.getCellRangeByName(f"B{ins + 1}:I{ins + 1}").BottomBorder = _line(RULE)
    dash.getCellRangeByName(f"B{ins + 1}:I{ins + 1}").VertJustify = 3  # bottom: wrapped headers sit on their rule
    fmt0, fmt2 = pct, number_format(doc, "0.00")
    for i in range(10):
        r = ins + 2 + i
        at = f"MATCH(LARGE($Now.$AQ$9:$AQ$75;{i + 1});$Now.$AQ$9:$AQ$75;0)"

        def col(c, guard="1"):
            return f"=IF({i + 1}>DW_INSETN;\"\";LET(w;{at};v;INDEX($Now.${c}$9:${c}$75;w);IF({guard};IF(v=\"\";\"no data\";v);\"\")))"
        put(dash, f"B{r}", formula=f"=IF({i + 1}>DW_INSETN;\"\";INDEX($Now.$D$9:$D$75;{at}))", merge=f"C{r}")
        put(dash, f"D{r}", formula=col("V", "DW_CONDNO<>3"), align=RIGHT, fmt=fmt0, colour=DRY)
        put(dash, f"E{r}", formula=col("AO", "AND(DW_MODE>1;DW_CONDNO<>3)"), align=RIGHT, fmt=fmt0, colour=DRY)
        put(dash, f"F{r}", formula=col("W", "DW_CONDNO<>2"), align=RIGHT, fmt=fmt0, colour=WET)
        put(dash, f"G{r}", formula=col("AP", "AND(DW_MODE>1;DW_CONDNO<>2)"), align=RIGHT, fmt=fmt0, colour=WET)
        put(dash, f"H{r}", formula=col("F"), align=CENTER, fmt=fmt2)
        put(dash, f"I{r}", formula=col("AR"), align=RIGHT, colour=MUTED)
        rules(dash, f"H{r}", class_rules(f"$H{r}"))
    first, last_r = ins + 2, ins + 11
    rules(dash, f"B{first}:C{last_r}", [(f"AND($B{first}<>\"\";$B{first}=DW_UNITNAME)", "dwPick")])
    put(dash, f"B{last_r + 1}", formula="=DW_INSETN&\" \"&IF(DW_KABCODE<>\"\";\"kecamatan\";\"kabupaten and kota\")&\". Each figure is "
                                       "the share of that unit's cell area (every grid cell its boundary touches), sorted by the \"&"
                                       "IF(DW_SHOW=\"wet\";DW_WETW;DW_DRYW)&\" side.\"&IF(DW_KABCODE<>\"\";\" A kecamatan touches only a "
                                       "handful of grid cells, most shared with its neighbours: read its percentages as rough.\";\"\")"
                                       "&IF(DW_MODE=5;\" Driver: a cell dry on one index and wet on another counts on both sides.\";\"\")",
        size=7, colour=MUTED, merge=f"I{last_r + 2}", wrap=True)
    foot = last_r + 3

    # Past events of the average: the record per side, the 10 largest, events per decade, and a scatter of every event
    # (the site's "Past events"). Helper rows on Lists from EV_HELP: one row per event of the chosen unit and layer.
    from com.sun.star.awt import Size
    LE = "$Lists.${c}$" + str(EV_HELP) + ":${c}$" + str(EV_HELP + EV_MAX - 1)
    rank_key = LE.format(c="S")
    put(lists, f"M{EV_HELP - 1}", "event")
    for c, h in zip("NOPQRS", ["Events row", "side", "kept by Conditions", "duration", "magnitude", "largest first"]):
        put(lists, f"{c}{EV_HELP - 1}", h)
    put(lists, f"T{EV_HELP - 1}", "duration")
    put(lists, f"U{EV_HELP - 1}", formula="=UPPER(LEFT(DW_DRYW))&MID(DW_DRYW;2;99)")
    put(lists, f"V{EV_HELP - 1}", formula="=UPPER(LEFT(DW_DRYW))&MID(DW_DRYW;2;99)&\", less reliable\"")
    put(lists, f"W{EV_HELP - 1}", formula="=UPPER(LEFT(DW_WETW))&MID(DW_WETW;2;99)")
    put(lists, f"X{EV_HELP - 1}", formula="=UPPER(LEFT(DW_WETW))&MID(DW_WETW;2;99)&\", less reliable\"")
    put(lists, f"Y{EV_HELP - 1}", "flagged")
    rows_e = []
    ND, NW = f"$Lists.$M${MODE_SS}", f"$Lists.$N${MODE_SS}"  # spells on record, dry and wet
    for j in range(1, EV_MAX + 1):
        r = EV_HELP + j - 1
        rows_e.append((j, f"=IF({j}<=DW_ECOUNT;DW_EFIRST+{j}-1;0)",
                       f"=IF(N{r}>0;INDEX({E['B']};N{r});\"\")",
                       f"=IF(N{r}>0;IF(OR(DW_CONDNO=1;AND(DW_CONDNO=2;O{r}=\"dry\");AND(DW_CONDNO=3;O{r}=\"wet\"));1;0);0)",
                       f"=IF(N{r}>0;INDEX({E['E']};N{r});\"\")",
                       f"=IF(N{r}>0;INDEX({E['F']};N{r});\"\")",
                       f"=IF(P{r}=1;R{r}-{j}/1000000;\"\")",
                       # T..X feed the scatter; in the map modes they hold spell j instead (dry spells first, then
                       # wet, each in time order): its duration, and its peak share on its side
                       f"=IF(DW_MODE=1;IF(P{r}=1;Q{r};NA());IF({j}<=nd;INDEX({mcol('AF')};SMALL({mcol('AG')};{j})-{SHARE_FROM});"
                       f"IF({j}<=nd+nw;INDEX({mcol('AN')};SMALL({mcol('AO')};{j}-nd)-{SHARE_FROM});NA())))".replace("nd", ND).replace("nw", NW),
                       f"=IF(DW_MODE=1;IF(AND(P{r}=1;O{r}=\"dry\";Y{r}=0);R{r};NA());IF({j}<=nd;INDEX({mcol('AI')};"
                       f"SMALL({mcol('AG')};{j})-{SHARE_FROM});NA()))".replace("nd", ND),
                       f"=IF(DW_MODE=1;IF(AND(P{r}=1;O{r}=\"dry\";Y{r}=1);R{r};NA());NA())",
                       f"=IF(DW_MODE=1;IF(AND(P{r}=1;O{r}=\"wet\";Y{r}=0);R{r};NA());IF(AND({j}>nd;{j}<=nd+nw);INDEX({mcol('AQ')};"
                       f"SMALL({mcol('AO')};{j}-nd)-{SHARE_FROM});NA()))".replace("nd", ND).replace("nw", NW),
                       f"=IF(DW_MODE=1;IF(AND(P{r}=1;O{r}=\"wet\";Y{r}=1);R{r};NA());NA())",
                       f"=IF(N{r}>0;INDEX({E['I']};N{r});\"\")"))
    lists.getCellRangeByName(f"M{EV_HELP}:Y{EV_HELP + EV_MAX - 1}").setFormulaArray(
        tuple(tuple(v if isinstance(v, str) else f"={v}" for v in row) for row in rows_e))

    # In the map modes the block shows the site's "Past spells" instead (Lists AC..AS on the month rows, and the
    # figures from MODE_SS): runs of months with more than HALF of the area on one side.
    SPF = lambda side, j: f"$Lists.${'M' if side == 'dry' else 'N'}${MODE_SS + j}"
    SP_N = f"({SPF('dry', 0)}+{SPF('wet', 0)})"
    SP_NOW = f"IF({SPF('dry', 8)}<>\"\";{SPF('dry', 8)};{SPF('wet', 8)})"
    ev0 = foot
    put(dash, f"B{ev0}", formula="=IF(DW_MODE=1;\"Past events: \"&DW_UNITNAME&\", \"&DW_SERIES;\"Past spells: \"&DW_UNITNAME&\", \"&"
                                 "LOWER(DW_MODENAME)&IF(DW_MODE=5;\" at \"&DW_SCALE&\" months\";\", \"&DW_SERIES))", size=11, bold=True)
    rows.getByIndex(ev0).Height = 900
    for c, h, hs, m in (("B", "Side", "Side", None), ("C", "Events", "Spells", None),
                        ("D", "Outside less reliable periods", "Months above half", None), ("E", "Longest", "Longest", "F"),
                        ("G", "Longest outside less reliable periods", "Highest share", "H"),
                        ("I", "Share of months inside an event", "Share of months above half", None)):
        put(dash, f"{c}{ev0 + 1}", formula=f"=IF(DW_MODE=1;\"{h}\";\"{hs}\")", size=8, colour=MUTED,
            merge=f"{m}{ev0 + 1}" if m else None, wrap=True, align=LEFT if c in "BEG" else CENTER if c in "CD" else RIGHT)
    dash.getCellRangeByName(f"B{ev0 + 1}:I{ev0 + 1}").BottomBorder = _line(RULE)
    dash.getCellRangeByName(f"B{ev0 + 1}:I{ev0 + 1}").VertJustify = 3
    dash.getCellRangeByName(f"E{ev0 + 1}:H{ev0 + 3}").ParaIndent = 250  # clear of the counts beside them
    valid = f"COUNT(INDEX(DW_DATA;DW_K*{N_MONTHS}+1;DW_COL):INDEX(DW_DATA;DW_K*{N_MONTHS}+{N_MONTHS};DW_COL))"
    for i, side in enumerate(("dry", "wet")):
        r, S, crit = ev0 + 2 + i, side.upper(), f"{E['A']};DW_EKEY;{E['B']};\"{side}\""
        keep = "DW_CONDNO<>3" if side == "dry" else "DW_CONDNO<>2"
        longest = (f"LET(n;MAXIFS({E['E']};{crit});st;MINIFS({E['C']};{crit};{E['E']};n);IF(n=0;\"none\";{MT('n')}&\" from \"&"
                   f"{ML('st')}&IF(COUNTIFS({crit};{E['C']};st;{E['H']};1)>0;\", so far\";\"\")))")
        longest_u = (f"IF(DW_N{S}=0;\"none\";{MT(f'DW_LONG{S}')}&\" from \"&{ML(f'DW_LONGST{S}')}&IF(DW_LONGOPEN{S};\", so far\";\"\"))")
        sw = f"DW_{'DRY' if side == 'dry' else 'WET'}W"
        put(dash, f"B{r}", formula=f"=IF({keep};UPPER(LEFT({sw}))&MID({sw};2;99);\"\")",
            colour=DRY if side == "dry" else WET)
        f_ = lambda j, side=side: SPF(side, j)
        sp_long = (f"IF({f_(2)}=0;\"none\";{MT(f_(2))}&\" from \"&{ML(f_(3))}&IF({f_(4)}=1;\", so far\";\"\"))")
        sp_peak = f"IF({f_(5)}=0;\"none\";TEXT({f_(5)};\"0\")&\"% in \"&{ML(f_(6))})"
        put(dash, f"C{r}", formula=f"=IF({keep};IF(DW_MODE=1;COUNTIFS({crit});{f_(0)});\"\")", align=CENTER)
        put(dash, f"D{r}", formula=f"=IF({keep};IF(DW_MODE=1;DW_N{S};{f_(1)});\"\")", align=CENTER)
        put(dash, f"E{r}", formula=f"=IF({keep};IF(DW_MODE=1;{longest};{sp_long});\"\")", merge=f"F{r}")
        put(dash, f"G{r}", formula=f"=IF({keep};IF(DW_MODE=1;{longest_u};{sp_peak});\"\")", merge=f"H{r}")
        put(dash, f"I{r}", formula=f"=IF({keep};IF(DW_MODE=1;IFERROR(ROUND(SUMIFS({E['E']};{crit})/{valid}*100;0);\"no data\");"
                                   f"IFERROR(ROUND({f_(1)}/{f_(7)}*100;0);\"no data\"));\"\")", align=RIGHT, fmt=pct)
    put(dash, f"B{ev0 + 4}", formula="=IF(DW_MODE=1;\"These are events of the average over \"&DW_AREA&\": an event runs from the "
                                     "first month the average is at the onset level until it crosses zero. Being inside one is not the "
                                     "same as being \"&DW_DRYW&\" this month, and it does not mean every place inside stayed on that "
                                     "side. For what each place did, choose How long or Status in Map shows.\";\"A spell here is a run of "
                                     f"months in which more than {HALF}% of \"&DW_UNITNAME&\"'s cell area was on one side. That level is "
                                     "drywet-explorer's own choice. \"&" + SP_N + "&\" spells on record; \"&DW_WHEN&IF(" + SP_NOW +
                                     "<>\"\";\" falls in one that began in \"&" + ML(SP_NOW) + ";\" is not in one\")&\". Shares start "
                                     "in 1970.\")", size=7, colour=MUTED, merge=f"I{ev0 + 5}", wrap=True)

    top0 = ev0 + 7
    SPK = f"({mcol('AH')}~{mcol('AP')})"  # every spell's rank key, both sides
    SPR = f"$Lists.$AD${ENSO_M0}:$AS${ENSO_M1}"
    put(dash, f"B{top0}", formula=f"=IF(DW_MODE=1;\"The \"&MIN(10;COUNT({rank_key}))&\" largest by magnitude\";"
                                  f"\"The \"&MIN(10;COUNT({SPK}))&\" longest spells\")", bold=True)
    for c, h, hs in zip("BCDEFGHI", ["Rank, side", "From", "To", "Duration", "Magnitude", "Intensity", "Peak", "Note"],
                        ["Rank, side", "From", "To", "Duration", "Peak share", "Peak month", "Mean share", "Note"]):
        put(dash, f"{c}{top0 + 1}", formula=f"=IF(DW_MODE=1;\"{h}\";\"{hs}\")", size=8, colour=MUTED,
            align=LEFT if c in "BCDI" else RIGHT)
    dash.getCellRangeByName(f"B{top0 + 1}:I{top0 + 1}").BottomBorder = _line(RULE)
    for i in range(10):
        r = top0 + 2 + i
        w = f"INDEX({LE.format(c='N')};MATCH(LARGE({rank_key};{i + 1});{rank_key};0))"

        def evf(expr, w=w, i=i):
            return f"IF({i + 1}>COUNT({rank_key});\"\";LET(w;{w};{expr}))"

        # Spell i+1 is looked up on Lists (MODE_SS+10 on: key, dry or not, row, column offset), not in a LET here:
        # Calc 26.8 gives #NAME? (Err:525) for a formula with a LET in each branch of an IF.
        sr = MODE_SS + 10 + i
        sd = f"$Lists.$N${sr}"

        def spf(expr, sr=sr):
            return f"IF($Lists.$M${sr}=\"\";\"\";{expr})"
        F = lambda j, sr=sr: f"INDEX({SPR};$Lists.$O${sr};{j + 1}+$Lists.$P${sr})"  # j: 1 start, 2 length, 3 end, 5 peak, 6 peak month, 7 mean

        def both(ev_expr, sp_expr, **kw):
            return dict(formula=f"=IF(DW_MODE=1;{evf(ev_expr)};{spf(sp_expr)})", **kw)
        put(dash, f"B{r}", **both(f"\"{i + 1}. \"&IF(INDEX({E['B']};w)=\"dry\";DW_DRYWC;DW_WETWC)",
                                  f"\"{i + 1}. \"&IF({sd};DW_DRYWC;DW_WETWC)", size=8, align=LEFT))
        put(dash, f"C{r}", **both(ML(f"INDEX({E['C']};w)"), ML(F(1))))
        end = ML(f"INDEX({E['D']};w)")
        put(dash, f"D{r}", **both(f"IF(INDEX({E['H']};w)=1;\"running\";{end})",
                                  f"IF({F(3)}={N_MONTHS};\"running\";{ML(F(3))})"))
        put(dash, f"E{r}", **both(MT(f"INDEX({E['E']};w)"), MT(F(2)), align=RIGHT))
        put(dash, f"F{r}", **both(f"INDEX({E['F']};w)", f"TEXT({F(5)};\"0\")&\"%\"", align=RIGHT,
                                  fmt=number_format(doc, "0.0")))
        put(dash, f"G{r}", **both(f"INDEX({E['F']};w)/INDEX({E['E']};w)", ML(F(6)), align=RIGHT,
                                  fmt=number_format(doc, "0.00")))
        put(dash, f"H{r}", **both(f"INDEX({E['G']};w)", f"TEXT({F(7)};\"0\")&\"%\"", align=RIGHT,
                                  fmt=number_format(doc, "0.00")))
        put(dash, f"I{r}", **both(f"IF(INDEX({E['I']};w)=1;\"less reliable\";\"\")&IF(AND(INDEX({E['I']};w)=1;"
                                  f"INDEX({E['H']};w)=1);\"; \";\"\")&IF(INDEX({E['H']};w)=1;\"so far\";\"\")",
                                  f"IF({F(3)}={N_MONTHS};\"so far\";\"\")", size=8, colour=MUTED))
        now_d, now_w = SPF("dry", 8), SPF("wet", 8)
        rules(dash, f"B{r}:H{r}", [(f"AND(DW_MODE=1;DW_EROW>0;$B{r}<>\"\";{w}=DW_EROW)", "dwPick"),
                                   (f"AND(DW_MODE>1;$B{r}<>\"\";OR(AND({now_d}<>\"\";$C{r}={ML(now_d)};ISNUMBER(SEARCH("
                                    f"DW_DRYWC;$B{r})));AND({now_w}<>\"\";$C{r}={ML(now_w)};ISNUMBER(SEARCH(DW_WETWC;$B{r})))))",
                                    "dwPick")])
    put(dash, f"B{top0 + 12}", formula="=IF(DW_MODE>1;\"Longest first, then the higher peak. Peak share is the largest monthly share "
                                       "of the area inside the spell, mean share the average over its months.\"&IF(" + SP_NOW + "<>\"\";"
                                       "\" In bold: the spell running in \"&DW_WHEN&\".\";\"\")&IF(" + SP_N + "=0;\" No month on record "
                                       "had more than half of the area on \"&IF(DW_CONDNO=1;\"either side\";\"this side\")&\".\";\"\");"
                                       "\"In bold: the event running in \"&DW_WHEN&\". Magnitude is the sum of the absolute mean index over "
                                       "the event's months, so a long mild event and a short sharp one can match; intensity is magnitude "
                                       "divided by duration; peak is the most extreme monthly mean, without its sign.\"&IF(DW_EMRANK<>\"\";"
                                       "\" The running event ranks \"&DW_EMRANK&\" of \"&IF(DW_ESIDE=\"dry\";DW_NDRY;DW_NWET)&\" outside the less "
                                       "reliable periods by magnitude.\";\"\"))",
        size=7, colour=MUTED, merge=f"I{top0 + 13}", wrap=True)

    dec0 = top0 + 15
    put(dash, f"B{dec0}", formula="=IF(DW_MODE=1;\"Events that started in each decade\";\"Months above one half, by decade\")",
        bold=True)
    for k in range(8):
        c, d = col_name(1 + k), 1950 + 10 * k
        put(dash, f"{c}{dec0 + 1}", f"{d}s", size=8, colour=MUTED, align=RIGHT)
        lo, hi = (d - 1950) * 12 + 1, (d - 1950) * 12 + 120
        for i, side in enumerate(("dry", "wet")):
            crit = f"{E['A']};DW_EKEY;{E['B']};\"{side}\";{E['C']};\">={lo}\";{E['C']};\"<={hi}\""
            keep = "DW_CONDNO<>3" if side == "dry" else "DW_CONDNO<>2"
            above = mcol("AD" if side == "dry" else "AL")
            months = "\"\"" if d < RANK_FROM else f"COUNTIFS({above};1;{mcol('M')};\">={lo}\";{mcol('M')};\"<={hi}\")"
            put(dash, f"{c}{dec0 + 2 + i}", formula=f"=IF({keep};IF(DW_MODE=1;LET(n;COUNTIFS({crit});f;COUNTIFS({crit};{E['I']};1);"
                                                  f"n&IF(f>0;\" (\"&f&\" early)\";\"\"));{months});\"\")",
                align=RIGHT, colour=DRY if side == "dry" else WET)
    dash.getCellRangeByName(f"B{dec0 + 1}:I{dec0 + 1}").BottomBorder = _line(RULE)
    put(dash, f"B{dec0 + 4}", formula="=IF(DW_MODE=1;\"Brown: \"&DW_DRYW&\" events; teal: \"&DW_WETW&\". In brackets, how many "
                                      "began in the less reliable periods (1950 to 1969). A count, not a rate of return: \"&DW_ECOUNT&"
                                      "\" events in 76 years is too few to estimate one. The 2020s hold six years only.\";\"The "
                                      "number of months in each decade with more than half of the area \"&DW_MWD&\" (brown) or \"&"
                                      "DW_MWW&\" (teal). Shares start in 1970, so the 1950s and 1960s are empty. The 2020s hold six "
                                      "years only.\")",
        size=7, colour=MUTED, merge=f"I{dec0 + 5}", wrap=True)
    foot = dec0 + 6

    # The scatter on the right, beside the tables: every event, duration against magnitude
    put(dash, f"K{ev0}", formula="=IF(DW_MODE=1;\"How severe: every event of \"&DW_UNITNAME&\", \"&DW_SERIES&\", magnitude "
                                 "against duration\";\"How long and how large: every spell of \"&DW_UNITNAME&\", peak share "
                                 "against duration\")", size=11, bold=True)
    top = dash.getCellRangeByName(f"L{ev0 + 1}").Position
    right = dash.getCellRangeByName(f"{last_heat}{ev0 + 1}")
    rect = Rectangle(top.X, top.Y, right.Position.X + right.Size.Width - top.X, 9000)
    dash.Charts.addNewByName("events", rect, (CellRangeAddress(lists.RangeAddress.Sheet, 19, EV_HELP - 2, 23,
                                                               EV_HELP + EV_MAX - 2),), True, False)
    ev_bottom = rect.Y + rect.Height  # How to read this starts under this and under the tables
    chart = dash.Charts.getByName("events").EmbeddedObject
    chart.Diagram = chart.createInstance("com.sun.star.chart.XYDiagram")
    d = chart.Diagram
    d.Lines = False
    for i, colour in enumerate((DRY, 0xE3CFA6, WET, 0xA9D6CF)):
        rp = d.getDataRowProperties(i + 1)  # row 0 is the x column
        rp.SymbolType = 8  # circle
        rp.SymbolSize = Size(220, 220)
        rp.FillColor = rp.LineColor = colour
        rp.LineStyle = uno.Enum("com.sun.star.drawing.LineStyle", "NONE")
    chart.HasMainTitle = False
    chart.HasLegend = True
    chart.Legend.Alignment = uno.Enum("com.sun.star.chart.ChartLegendPosition", "BOTTOM")
    d.XAxis.LabelPosition = uno.Enum("com.sun.star.chart.ChartAxisLabelPosition", "OUTSIDE_START")  # months under the chart
    chart.Legend.CharHeight = 7.0
    chart.Legend.LineStyle = uno.Enum("com.sun.star.drawing.LineStyle", "NONE")
    d.HasXAxisTitle, d.HasYAxisTitle = True, False  # the y axis changes with the mode: the heading above names it
    d.XAxisTitle.String = "Duration, months"
    d.XAxisTitle.CharHeight = 7.0
    d.YAxis.CharHeight = d.XAxis.CharHeight = 7.0
    d.Wall.FillStyle = uno.Enum("com.sun.star.drawing.FillStyle", "NONE")
    d.Wall.LineStyle = uno.Enum("com.sun.star.drawing.LineStyle", "NONE")
    d.HasXAxisGrid = True
    d.XMainGrid.LineColor = d.YMainGrid.LineColor = RULE
    d.XAxis.LineColor = d.YAxis.LineColor = RULE
    d.XAxis.CharColor = d.YAxis.CharColor = MUTED
    put(dash, f"K{ev0 + 20}", formula="=IF(DW_MODE=1;\"Each dot is one event of the average; up is magnitude, in index-months. Faded "
                                      "dots fall in less reliable periods (1950 to 1969). \";\"Each dot is one spell; up is its peak "
                                      "share of the area, in %. \")&IF(DW_CONDNO>1;\"Conditions shows one side.\";\"\")", size=7, colour=MUTED,
        merge=f"{last_heat}{ev0 + 20}")

    # Calendar heatmap: one cell per month, a column per year ---------------------------------------------------------
    put(dash, f"K{HEAT_ROW - 1}", formula="=IF(DW_MODE=1;\"Every month since 1950: \"&DW_SERIES&\", \"&DW_UNITNAME;\"Every month "
                                          "since 1970: the \"&LOWER(DW_MODENAME)&\" slot with the largest share of \"&DW_UNITNAME&"
                                          "\"'s area\"&IF(DW_MODE=5;\" at \"&DW_SCALE&\" months\";\", \"&DW_SERIES))", size=11, bold=True)
    for k, y in enumerate(YEARS):
        if y % 10 == 0:
            put(dash, f"{col_name(HEAT_COL + k)}{HEAT_ROW}", y, size=7, colour=MUTED, merge=f"{col_name(HEAT_COL + k + 4)}{HEAT_ROW}")
    for m in range(12):
        put(dash, f"K{HEAT_ROW + 1 + m}", MONTHS[m][:3], size=7, colour=MUTED)
    first_heat = f"{col_name(HEAT_COL)}{HEAT_ROW + 1}"
    heat_rng = f"{first_heat}:{last_heat}{HEAT_ROW + 12}"
    heat = dash.getCellRangeByName(heat_rng)
    heat.setFormulaArray(tuple(tuple(
        f"=LET(v;INDEX(DW_DATA;DW_FIRST+{k * 12 + m + 1};DW_COL);IF(ISNUMBER(v);v;\"\"))" for k in range(len(YEARS)))
        for m in range(12)))
    heat.NumberFormat = number_format(doc, ";;;")
    # In the map modes a cell takes the slot with the largest share of the area that month (Lists column AC), by the
    # rule the maps use for a place, in the map's colour; the values stay the mean, which the This month rank reads. A
    # cell's month position is worked out from its row and column.
    pos = f"((COLUMN()-{HEAT_COL + 1})*12+ROW()-{HEAT_ROW})"
    slot = f"INDEX({mcol('AC')};MAX(1;{pos}-{SHARE_FROM}))"
    mode_heat = ([(f"AND(DW_MODE>1;{pos}<={SHARE_FROM})", "lgNone")]
                 + [(f"AND(DW_MODE>1;DW_NSLOT={n};{slot}={k})", f"lg{n}_{k}") for n in (9, 11) for k in range(1, n + 1)]
                 + [("DW_MODE>1", "lgNone")])
    rules(dash, heat_rng, mode_heat + class_rules(first_heat))  # relative: each cell itself
    rules(dash, f"K{HEAT_ROW + 1}:K{HEAT_ROW + 12}", [(f"ROW()-{HEAT_ROW}=DW_MONTH", "dwPick")])
    mark_row = HEAT_ROW + 13
    for k in range(len(YEARS)):
        put(dash, f"{col_name(HEAT_COL + k)}{mark_row}", formula=f"=IF(DW_YEAR={YEARS[k]};\"▲\";\"\")", size=6, align=CENTER)
    # Legends: SPI and SPEI (7 classes, rows +1 and +2) or EDDI (11 classes by percentile, rows +3 and +4); in the map
    # modes the EDDI rows carry the mode's slots in the map's colours, each label split into what the slot is (in the
    # colour) and its side (under it), and the label cell after them says what grey is.
    spi_names = [s["short"] for s in slots if s["mode"] == "class" and s["index"] == "spi"]
    for k, (label, limits) in enumerate(zip(spi_names, SPI_RANGES)):
        a, b = col_name(HEAT_COL + k * 10), col_name(HEAT_COL + k * 10 + 9)
        put(dash, f"{a}{mark_row + 1}", formula=f"=IF(OR(DW_EDDI;DW_MODE>1);\"\";\"{label}\")", size=7, align=CENTER,
            merge=f"{b}{mark_row + 1}")
        rules(dash, f"{a}{mark_row + 1}:{b}{mark_row + 1}", [("AND(NOT(DW_EDDI);DW_MODE=1)", f"dw{k + 1}")])
        put(dash, f"{a}{mark_row + 2}", formula=f"=IF(OR(DW_EDDI;DW_MODE>1);\"\";\"{limits}\")", size=7, colour=MUTED,
            align=CENTER, merge=f"{b}{mark_row + 2}")
    for k, (label, limits) in enumerate(EDDI_LEGEND):
        a, b = col_name(HEAT_COL + k * 6), col_name(HEAT_COL + k * 6 + 5)
        sl = f"INDEX({SHORT};{k + 1};DW_COMBO)"
        part = f"IFERROR(MID({sl};FIND(\": \";{sl})+2;99);IFERROR(MID({sl};FIND(\", \";{sl})+2;99);{sl}))"
        side = f"IFERROR(LEFT({sl};FIND(\": \";{sl})-1);IFERROR(LEFT({sl};FIND(\", \";{sl})-1);\"\"))"
        put(dash, f"{a}{mark_row + 3}", formula=f"=IF(DW_MODE>1;IF({k + 1}>DW_NSLOT;\"\";{part});IF(DW_EDDI;\"{label}\";\"\"))",
            size=7, align=CENTER, merge=f"{b}{mark_row + 3}").ShrinkToFit = True
        rules(dash, f"{a}{mark_row + 3}:{b}{mark_row + 3}",
              [(f"AND(DW_MODE>1;DW_NSLOT={n})", f"lg{n}_{k + 1}") for n in (9, 11) if k + 1 <= n]
              + [("AND(DW_EDDI;DW_MODE=1)", f"de{k + 1}")])
        put(dash, f"{a}{mark_row + 4}", formula=f"=IF(DW_MODE>1;IF({k + 1}>DW_NSLOT;\"\";{side});IF(DW_EDDI;\"{limits}\";\"\"))",
            size=7, colour=MUTED, align=CENTER, merge=f"{b}{mark_row + 4}").ShrinkToFit = True
    put(dash, f"{col_name(HEAT_COL + 67)}{mark_row + 3}",
        formula="=IF(DW_MODE>1;\"Grey: before 1970\";IF(DW_EDDI;\"EDDI percentile\";\"\"))", size=7, colour=MUTED)

    # The last 36 months, as bars on the dry side and the wet side
    chart_row = mark_row + 6
    put(dash, f"K{chart_row}", formula="=\"The 36 months up to \"&DW_WHEN&IF(DW_MODE=1;IF(DW_EDDI;\", high demand up\";\"\");"
                                       "\": share of area by \"&LOWER(DW_MODENAME)&\" slot\"&IF(DW_MODE=5;\" at \"&DW_SCALE&\" months\";"
                                       "\"\"))", size=11, bold=True)
    top = dash.getCellRangeByName(f"L{chart_row + 1}").Position
    right = dash.getCellRangeByName(f"{last_heat}{chart_row + 1}")
    rect = Rectangle(top.X, top.Y, right.Position.X + right.Size.Width - top.X, 5200)
    # One stacked chart serves both: in This month the mean's two bars and two unseen bars that hold the axis at -3 to
    # 3 (Calc stacks the negative values down and the positive up, apart); in the map modes every slot of the mode, in
    # the map's colours, to 100%. The axis scales itself, and a stack that reaches 100 gets an axis to 120 (tested on
    # LibreOffice 26.8; no property turns that off), so the number format leaves labels above 100 blank.
    dash.Charts.addNewByName("last36", rect, (CellRangeAddress(lists.RangeAddress.Sheet, 12, L36_HELP - 1, 12 + len(SLOT_SERIES) + 4,
                                                               L36_HELP + 34),), False, True)
    chart = dash.Charts.getByName("last36").EmbeddedObject
    chart.Diagram = chart.createInstance("com.sun.star.chart.BarDiagram")
    d = chart.Diagram
    d.Stacked = True
    d.YAxis.GapWidth, d.YAxis.Overlap = 30, 100
    for j, (n, k) in enumerate(SLOT_SERIES):
        rp = d.getDataRowProperties(j)
        rp.FillColor = hexint(BRBG[str(n)][k - 1])
        rp.LineStyle = uno.Enum("com.sun.star.drawing.LineStyle", "NONE")
    for j, colour in enumerate((DRY, WET, None, None)):
        rp = d.getDataRowProperties(len(SLOT_SERIES) + j)
        rp.LineStyle = uno.Enum("com.sun.star.drawing.LineStyle", "NONE")
        if colour is None:
            rp.FillTransparence = 100
        else:
            rp.FillColor = colour
    chart.HasLegend = False
    chart.HasMainTitle = False
    d.HasXAxisGrid = False
    d.YAxis.AutoMin = d.YAxis.AutoMax = d.YAxis.AutoStepMain = True
    d.YAxis.LinkNumberFormatToSource = False
    d.YAxis.NumberFormat = number_format(doc, '[>100]"";[>=-1000]0;0')
    d.YAxis.CharHeight = d.XAxis.CharHeight = 7.0
    d.XAxis.TextRotation = 9000
    d.XAxis.LabelPosition = uno.Enum("com.sun.star.chart.ChartAxisLabelPosition", "OUTSIDE_START")  # below the bars
    d.Wall.FillStyle = uno.Enum("com.sun.star.drawing.FillStyle", "NONE")
    d.Wall.LineStyle = uno.Enum("com.sun.star.drawing.LineStyle", "NONE")
    d.YMainGrid.LineColor = RULE
    d.XAxis.LineColor = d.YAxis.LineColor = RULE
    d.XAxis.CharColor = d.YAxis.CharColor = MUTED
    try:
        d.GapWidth = 30
    except Exception:
        pass
    note_row = chart_row + 13
    put(dash, f"K{note_row}", merge=f"{last_heat}{note_row + 2}", wrap=True, size=7, colour=MUTED,
        value="SPI, SPEI and EDDI are the unit's area-weighted mean index from drywet-explorer, monthly from 1950 "
              "(TerraClimate; drywet-explorer flags 1950 to 1969 as reading drier than gauges, so ranks start in 1970). "
              "Classes: WMO-No. 1090 for SPI, applied to SPEI as drywet-explorer does; EDDI by the percentile of the index. "
              "EDDI's dry side is high evaporative demand, so its bars go up. Boundaries: BIG kecamatan 2026-06-01, "
              "simplified. More under How to read this, at the foot of the page.")

    # Over time (the site's "Over time"), on the right under the 36-month chart, for the years in From year and To year.
    # A chart has a fixed number of bars, so the window is spread over OT_N bars: with 10 years each month gets two,
    # with 20 years one, and a longer window averages several months a bar. The strip below has a cell per heat column.
    ot = note_row + 4
    put(dash, f"K{ot}", formula="=\"Over time: \"&DW_UNITNAME&\", \"&DW_SERIES&\", \"&" + ML("DW_T0") + "&\" to \"&" + ML("DW_T1"),
        size=11, bold=True)
    put(lists, f"M{OT_HELP - 1}", "bar")
    for c, h in zip("NOPQ", ["first month", "last month", "share row", "label"]):
        put(lists, f"{c}{OT_HELP - 1}", h)
    series = []  # (palette size, slot), wet slots first so that the dry side ends on top, as on the site
    for n in (7, 9, 11):
        series += [(n, k) for k in range(n, 0, -1)]
    first_s = 17  # column R
    for j, (n, k) in enumerate(series):
        put(lists, f"{col_name(first_s + j)}{OT_HELP - 1}", f"{n}:{k}")
    na_c, mean_lab = col_name(first_s + len(series)), col_name(first_s + len(series) + 1)  # AS: no value, AT: labels again
    bar_cols = [col_name(first_s + len(series) + 2 + i) for i in range(6)]  # AU..AZ: event shading and the chosen month
    mean_c = col_name(first_s + len(series) + 8)  # BA: the mean, drawn as a line
    for c, h in zip([na_c, mean_lab] + bar_cols + [mean_c],
                    ["no value", "label", "dry event", "dry event, less reliable", "wet event", "wet event, less reliable",
                     "chosen month", "chosen month", "mean"]):
        put(lists, f"{c}{OT_HELP - 1}", h)
    span = "OFFSET($Events.${c}$2;MAX(0;DW_EFIRST-1);0;MAX(1;DW_ECOUNT);1)"
    ev_at = (lambda side, flag, r: f"IF(DW_ECOUNT=0;0;COUNTIFS({span.format(c='C')};\"<=\"&INT((N{r}+O{r})/2);"
                                   f"{span.format(c='D')};\">=\"&INT((N{r}+O{r})/2);{span.format(c='B')};\"{side}\";"
                                   f"{span.format(c='I')};{flag}))")
    ot_rows = []
    for i in range(1, OT_N + 1):
        r = OT_HELP + i - 1
        a, b, q = f"N{r}", f"O{r}", f"P{r}"
        row = [f"={i}", f"=DW_T0+INT(({i}-1)*DW_TM/{OT_N})", f"=MAX(N{r};DW_T0+INT({i}*DW_TM/{OT_N})-1)",
               f"=IF(N{r}>{SHARE_FROM};1+DW_K*{SHARE_MONTHS}+N{r}-{SHARE_FROM};0)",
               f"=IF(AND(MOD(N{r}-1;12)=0;{'TRUE()' if i == 1 else f'N{r}<>N{r - 1}'};MOD(1950+INT((N{r}-1)/12);DW_TSTEP)=0);"
               f"1950+INT((N{r}-1)/12);\"\")"]
        avg = (lambda col: f"SUM(INDEX({SH};{q};{col}):INDEX({SH};{q}+{b}-{a};{col}))/({b}-{a}+1)")
        for j, (n, k) in enumerate(series):
            mid = (n + 1) // 2
            if k != mid:
                row.append(f"=IF(OR(DW_NSLOT<>{n};{q}=0;INDEX($Now.$I$4:$S$4;{k})=0;INDEX($Now.$I$2:$S$2;{k})=0);0;"
                           + avg(f"INDEX($Now.$I$2:$S$2;{k})") + ")")
            else:  # the middle: what the other slots and "no value" leave (driver's mixed, a side Conditions leaves out)
                g0 = first_s + series.index((n, n))
                others = [col_name(g0 + x) for x in range(n) if g0 + x != first_s + j]
                row.append(f"=IF(OR(DW_NSLOT<>{n};{q}=0);0;MAX(0;100-{na_c}{r}-" + "-".join(f"{c}{r}" for c in others) + "))")
        row.append(f"=IF(OR({q}=0;DW_SCNA=0);0;" + avg("DW_SCNA") + ")")
        row.append(f"=Q{r}")
        row += [f"=IF({ev_at('dry', 0, r)}>0;3*DW_SIGN;0)", f"=IF({ev_at('dry', 1, r)}>0;3*DW_SIGN;0)",
                f"=IF({ev_at('wet', 0, r)}>0;-3*DW_SIGN;0)", f"=IF({ev_at('wet', 1, r)}>0;-3*DW_SIGN;0)",
                f"=IF(AND(DW_POS>=N{r};DW_POS<=O{r});3;0)", f"=IF(AND(DW_POS>=N{r};DW_POS<=O{r});-3;0)",
                f"=IFERROR(AVERAGE(INDEX(DW_DATA;DW_FIRST+N{r};DW_COL):INDEX(DW_DATA;DW_FIRST+O{r};DW_COL));NA())"]
        ot_rows.append(tuple(row))
    lists.getCellRangeByName(f"M{OT_HELP}:{mean_c}{OT_HELP + OT_N - 1}").setFormulaArray(tuple(ot_rows))

    def ot_chart(name, top_row, height, first_col, last_col):
        top = dash.getCellRangeByName(f"L{top_row}").Position
        right = dash.getCellRangeByName(f"{last_heat}{top_row}")
        rect = Rectangle(top.X, top.Y, right.Position.X + right.Size.Width - top.X, height)
        dash.Charts.addNewByName(name, rect, (CellRangeAddress(lists.RangeAddress.Sheet, first_col, OT_HELP - 1, last_col,
                                                               OT_HELP + OT_N - 2),), False, True)
        chart = dash.Charts.getByName(name).EmbeddedObject
        chart.Diagram = chart.createInstance("com.sun.star.chart.BarDiagram")
        d = chart.Diagram
        chart.HasLegend = chart.HasMainTitle = False
        d.HasXAxisGrid = False
        d.YAxis.CharHeight = d.XAxis.CharHeight = 7.0
        d.XAxis.TextCanOverlap = True  # every label shows; most are empty
        d.XAxis.TextBreak = False
        d.XAxis.Marks = 0
        d.Wall.FillStyle = uno.Enum("com.sun.star.drawing.FillStyle", "NONE")
        d.Wall.LineStyle = uno.Enum("com.sun.star.drawing.LineStyle", "NONE")
        d.YMainGrid.LineColor = RULE
        d.XAxis.LineColor = d.YAxis.LineColor = RULE
        d.XAxis.CharColor = d.YAxis.CharColor = MUTED
        return chart, d

    # 1. Share of area by slot of the mode shown, every bar to 100%
    put(dash, f"K{ot + 1}", formula="=\"Share of area by \"&IF(DW_MODE=1;\"class\";LOWER(DW_MODENAME)&\" slot\")&IF(DW_MODE=5;"
                                    "\" at \"&DW_SCALE&\" months\";\"\")", bold=True)
    chart, d = ot_chart("overtime_share", ot + 2, 5600, first_s - 1, first_s + len(series) - 1)
    d.Stacked = True
    d.YAxis.Min, d.YAxis.Max, d.YAxis.StepMain = 0.0, 100.0, 25.0
    d.YAxis.GapWidth, d.YAxis.Overlap = 0, 100
    for j, (n, k) in enumerate(series):
        rp = d.getDataRowProperties(j)
        rp.FillColor = hexint(BRBG[str(n)][k - 1])
        rp.LineStyle = uno.Enum("com.sun.star.drawing.LineStyle", "NONE")
    put(dash, f"K{ot + 14}", formula="=\"Each bar is how the cell area divides among the slots of the map, in the colours of the legend "
                                     "under the maps; the \"&IF(DW_EDDI;\"high demand\";\"dry\")&\" side on top. Shares start in "
                                     "1970: earlier bars are empty. \"&IF(DW_TM>"
                                     + str(OT_N) + ";\"Each bar averages \"&ROUND(DW_TM/" + str(OT_N) + ";1)&\" months.\";\"\")",
        size=7, colour=MUTED, merge=f"{last_heat}{ot + 15}", wrap=True)

    # 2. The mean, with the months inside an event of the mean shaded on their side, and the chosen month; in the map
    # modes, the site's "Share of area dry and wet": a line per side, the dashed half, and the years without shares
    # greyed. The chart reads BL..BX, which switch by mode: label, 7 bars (no shares, 4 event shadings, the chosen
    # month up and down), then 5 lines (mean, dry share, wet share, one half, an unseen line that holds the axis).
    sw0 = 63  # BL
    sw = [col_name(sw0 + i) for i in range(13)]
    for c, h in zip(sw, ["label", "no shares", "dry event", "dry event, less reliable", "wet event", "wet event, less reliable",
                         "chosen month", "chosen month", "mean", "dry share", "wet share", "half", "axis"]):
        put(lists, f"{c}{OT_HELP - 1}", h)
    sw_rows = []
    for i in range(1, OT_N + 1):
        r = OT_HELP + i - 1
        on = f"AND(DW_POS>=N{r};DW_POS<=O{r})"
        side_avg = (lambda src, keep: f"=IF(AND(DW_MODE>1;{keep};O{r}>{SHARE_FROM});IFERROR(AVERAGE(INDEX({mcol(src)};"
                                      f"MAX(1;N{r}-{SHARE_FROM})):INDEX({mcol(src)};O{r}-{SHARE_FROM}));NA());NA())")
        sw_rows.append((f"={mean_lab}{r}", f"=IF(AND(DW_MODE>1;N{r}<={SHARE_FROM});100;0)",
                        *(f"=IF(DW_MODE=1;{c}{r};0)" for c in bar_cols[:4]),
                        f"=IF(DW_MODE=1;{bar_cols[4]}{r};IF({on};100;0))", f"=IF(DW_MODE=1;{bar_cols[5]}{r};0)",
                        f"=IF(DW_MODE=1;{mean_c}{r};NA())", side_avg("Q", "DW_CONDNO<>3"), side_avg("R", "DW_CONDNO<>2"),
                        f"=IF(DW_MODE>1;{HALF};NA())",
                        "=IF(DW_MODE>1;100;3)" if i == 1 else "=IF(DW_MODE>1;0;-3)" if i == 2 else "=NA()"))
    lists.getCellRangeByName(f"{sw[0]}{OT_HELP}:{sw[-1]}{OT_HELP + OT_N - 1}").setFormulaArray(tuple(sw_rows))
    put(dash, f"K{ot + 16}", formula="=IF(DW_MODE=1;\"Mean \"&DW_SERIES&\" over \"&DW_AREA&\", with events\";\"Share of area \"&"
                                     "IF(DW_CONDNO=1;DW_MWD&\" and \"&DW_MWW;IF(DW_CONDNO=2;DW_MWD;DW_MWW)))", bold=True)
    chart, d = ot_chart("overtime_mean", ot + 17, 5000, sw0, sw0 + len(sw) - 1)
    d.NumberOfLines = 5
    axis_follows_mode(doc, d)
    d.XAxis.LabelPosition = uno.Enum("com.sun.star.chart.ChartAxisLabelPosition", "OUTSIDE_START")  # years under the chart
    d.YAxis.GapWidth, d.YAxis.Overlap = 0, 100
    for j, colour in enumerate((0xE8E7E3, 0xE9D9B8, 0xF4EDE0, 0xBFE0DA, 0xE2F0ED, 0x1F2A36, 0x1F2A36)):
        rp = d.getDataRowProperties(j)
        rp.FillColor = colour
        rp.LineStyle = uno.Enum("com.sun.star.drawing.LineStyle", "NONE")
    style_lines(chart, [(INK, 35, False), (DRY, 30, False), (WET, 30, False), (0x9CA3AF, 15, True), None])
    put(dash, f"K{ot + 27}", formula="=IF(DW_MODE=1;\"The line is the mean (a bar's months averaged). Shading marks the months "
                                     "inside an event of the mean: \"&IF(DW_EDDI;\"high demand up\";\"dry down\")&\", paler in the "
                                     "less reliable periods (1950 to 1969).\";\"The same months as lines: the share of \"&DW_UNITNAME&"
                                     "\"'s cell area on each side shown, brown \"&DW_DRYW&\", teal \"&DW_WETW&\" (a bar's months "
                                     "averaged). The dashed line is one half, the level that marks a spell under Past spells. Shares "
                                     "start in 1970: grey bars have none.\")&\" The dark bar is \"&DW_WHEN&IF(OR(DW_POS<DW_T0;"
                                     "DW_POS>DW_T1);\", outside these years\";\"\")&\".\"", size=7, colour=MUTED,
        merge=f"{last_heat}{ot + 28}", wrap=True)

    # 3. All four accumulation periods as coloured cells, classed as the heatmap is
    st = ot + 29
    put(dash, f"K{st}", formula="=\"All four accumulation periods, \"&DW_INDEX", bold=True)
    for c in range(len(YEARS)):
        put(lists, f"{col_name(12 + c)}{OT_STRIP}", formula=f"=DW_T0+INT({c}*DW_TM/{len(YEARS)})")
        put(lists, f"{col_name(12 + c)}{OT_STRIP + 1}",
            formula=f"=MAX({col_name(12 + c)}{OT_STRIP};DW_T0+INT({c + 1}*DW_TM/{len(YEARS)})-1)")
    put(lists, f"L{OT_STRIP}", "strip: first month")
    put(lists, f"L{OT_STRIP + 1}", "strip: last month")
    for i, sc in enumerate(SCALES):
        r = st + 2 + i
        put(dash, f"K{r}", formula=f"=IF(DW_SCALE={sc};\"▸ \";\"\")&\"{sc} mo\"", size=7, colour=MUTED)
        col = f"MATCH(LOWER(DW_INDEX)&\"{sc:02d}\";$Data.$C$1:$N$1;0)"
        rng = f"{col_name(HEAT_COL)}{r}:{last_heat}{r}"
        dash.getCellRangeByName(rng).setFormulaArray((tuple(
            f"=IFERROR(AVERAGE(INDEX(DW_DATA;DW_FIRST+$Lists.{col_name(12 + c)}${OT_STRIP};{col}):"
            f"INDEX(DW_DATA;DW_FIRST+$Lists.{col_name(12 + c)}${OT_STRIP + 1};{col}));\"\")" for c in range(len(YEARS))),))
        dash.getCellRangeByName(rng).NumberFormat = number_format(doc, ";;;")
        rules(dash, rng, class_rules(f"{col_name(HEAT_COL)}{r}"))
    rules(dash, f"K{st + 2}:K{st + 5}", [(f"ROW()-{st + 1}=MATCH(DW_SCALE;$Lists.$B$1:$B$4;0)", "dwPick")])
    for c in range(len(YEARS)):
        put(dash, f"{col_name(HEAT_COL + c)}{st + 6}", formula=f"=IF(AND(DW_POS>=$Lists.{col_name(12 + c)}${OT_STRIP};"
                                                              f"DW_POS<=$Lists.{col_name(12 + c)}${OT_STRIP + 1});\"▲\";\"\")",
            size=6, align=CENTER)
    ends = ((HEAT_COL, "DW_T0", LEFT), (HEAT_COL + len(YEARS) - 10, "DW_T1", RIGHT))
    for c0, t, al in ends:
        put(dash, f"{col_name(c0)}{st + 1}", formula="=" + ML(t), size=7, colour=MUTED, align=al,
            merge=f"{col_name(c0 + 9)}{st + 1}")
    put(dash, f"K{st + 7}", formula="=\"Mean \"&DW_INDEX&\" over \"&DW_AREA&\" at 1, 3, 6 and 12 months, in the classes of the "
                                    "heatmap legend above; the marked row is the period chosen. A short period can read as calm "
                                    "while a longer one still shows the deficit.\"&IF(DW_TM>" + str(len(YEARS)) +
                                    ";\" Each cell averages \"&ROUND(DW_TM/" + str(len(YEARS)) + ";1)&\" months.\";\"\")",
        size=7, colour=MUTED, merge=f"{last_heat}{st + 8}", wrap=True)

    # Maps -----------------------------------------------------------------------------------------------------------
    packs = ROOT / "packs"
    maps = []
    for sheet_name, level, labels_on in (("Map kabupaten", 2, "names"), ("Map kecamatan", 3, "none")):
        sheet = sheets.getByName(sheet_name)
        link, n, last = map_on(ctx, doc, sheet, dash, packs, level, {**MAP_STYLE, "labels": labels_on})
        lc = col_name(last)
        value = "IFERROR(INDEX($Now.$AK$9:$AK$75;MATCH($A{r};$Now.$A$9:$A$75;0));\"\")"
        if level == 3:
            value = f"IF(OR(DW_KABCODE=\"\";VLOOKUP($A{{r}};DW_UNITS;4;0)=DW_KABCODE);{value};\"\")"
        sheet.getCellByPosition(last, 0).setFormula(
            "=IF(DW_MODE=1;DW_SERIES;IF(DW_MODE=5;\"Driver at \"&DW_SCALE&\" months\";DW_MODENAME&\", \"&DW_SERIES))&\", \"&DW_WHEN")
        sheet.getCellRangeByName(f"{lc}2:{lc}{n + 1}").setFormulaArray(tuple((f"={value.format(r=r)}",) for r in range(2, n + 2)))
        for k in range(11):  # rows with codes not on the map hold every slot of the mode, so colours never shift
            r = n + 2 + k
            sheet.getCellByPosition(0, r - 1).setString(f"slot{k + 1:02d}")
            sheet.getCellByPosition(last, r - 1).setFormula(
                f"=REPT({ZWSP};MIN({k + 1};DW_NSLOT))&INDEX($Now.$I$5:$S$5;MIN({k + 1};DW_NSLOT))")
        put(sheet, f"{col_name(last + 2)}1", "The last column follows the dropdowns on the Dashboard (worked out on the Now "
                                            "sheet). The rows slot01 to slot11 are not on the map: they keep every slot of the "
                                            "mode in the legend, so a slot's colour never changes.", colour=MUTED, size=8)
        maps.append(link)
    doc.calculateAll()

    # El Nino and La Nina (the site's section of that name, site/index.md "ENSO and the selected unit" and the mode
    # view's): RONI over the Over time years, the mean (or, in the map modes, the share of area on the side shown) by
    # calendar month in each phase, episode by episode, and where the phases differ most among the kabupaten and kota.
    # Lists, from row ENSO_HELP: masks over the share table's columns, one row per month from 1970, and the tables.
    PHC = {"El Niño": 0xC0392B, "Neutral": 0x898781, "La Niña": 0x2563C9}
    m0, m1 = ENSO_HELP + 5, ENSO_HELP + 5 + SHARE_MONTHS - 1  # months 241..912
    mask = {side: f"$Lists.$M${ENSO_HELP + i}:${col_name(11 + share_n)}${ENSO_HELP + i}"
            for i, side in enumerate(("shown", "dry", "wet"), start=1)}
    put(lists, f"L{ENSO_HELP}", "ENSO helpers", bold=True)
    for i, side in enumerate(("shown", "dry", "wet"), start=1):
        put(lists, f"L{ENSO_HELP + i}", f"mask {side}")
    mrow = {"dry": [], "wet": [], "shown": []}
    for j in range(1, share_n + 1):
        for side, sign, hist in (("dry", -1, "DW_SCHD"), ("wet", 1, "DW_SCHW")):
            mrow[side].append(f"=IF(ISNUMBER(MATCH({j};$Now.$I$2:$S$2;0));IF(INDEX($Now.$I$3:$S$3;MATCH({j};$Now.$I$2:$S$2;0))"
                              f"={sign};1;0);0)+IF(DW_SCMIX={j};1;0)-IF({hist}={j};1;0)")
        c = col_name(11 + j)
        mrow["shown"].append(f"=IF(DW_SHOW=\"wet\";{c}{ENSO_HELP + 3};{c}{ENSO_HELP + 2})")
    lists.getCellRangeByName(f"M{ENSO_HELP + 1}:{col_name(11 + share_n)}{ENSO_HELP + 3}").setFormulaArray(
        (tuple(mrow["shown"]), tuple(mrow["dry"]), tuple(mrow["wet"])))
    kabs2 = [u for u in units if u["level"] == 2]
    heads = ["month", "phase", "calendar month", "mean", "dry share", "wet share", "value shown"] + [u["name"] for u in kabs2]
    for i, h in enumerate(heads):
        put(lists, f"{col_name(12 + i)}{m0 - 1}", h)
    side_of = (lambda q, m: f"IF(N(INDEX({SH};{q};DW_SCNA))<100;MIN(100;SUMPRODUCT(INDEX({SH};{q};0);{m}));\"\")")
    rows_ = []
    for i in range(SHARE_MONTHS):
        r, pos = m0 + i, SHARE_FROM + 1 + i
        q = f"(1+DW_K*{SHARE_MONTHS}+{i + 1})"
        row = [f"={pos}", f"=INDEX($ENSO.$E$2:$E${N_MONTHS + 1};M{r})", f"={(pos - 1) % 12 + 1}",
               f"=IF(DW_MODE=1;LET(v;INDEX(DW_DATA;DW_FIRST+M{r};DW_COL);IF(ISNUMBER(v);v;\"\"));\"\")",
               f"=IF(DW_MODE=1;\"\";{side_of(q, mask['dry'])})", f"=IF(DW_MODE=1;\"\";{side_of(q, mask['wet'])})",
               f"=IF(DW_MODE=1;P{r};IF(DW_SHOW=\"wet\";R{r};Q{r}))"]
        for u in kabs2:
            qk = f"(1+{u['k']}*{SHARE_MONTHS}+{i + 1})"
            row.append(f"=IF(OR(DW_MODE=1;DW_KABCODE<>\"\");\"\";{side_of(qk, mask['shown'])})")
        rows_.append(tuple(row))
    last_k = col_name(12 + len(heads) - 1)
    lists.getCellRangeByName(f"M{m0}:{last_k}{m1}").setFormulaArray(tuple(rows_))
    EM, EN_, EO, EP_, EQ, ER, ES = (f"$Lists.${c}${m0}:${c}${m1}" for c in "MNOPQRS")
    assert (m0, m1, last_k) == (ENSO_M0, ENSO_M1, "AB")

    # The map modes on the same month rows (site/index.md, "mode view, the past"): AC the heatmap's share band; then
    # for each side, from AD (dry) and AL (wet): above half (1/0), the start of the run so far, its length, and at a
    # run's last month its end, a rank key (longest first, then the higher peak, then dry before wet and earlier
    # first, as the site's stable sort leaves them), the peak share, the peak month and the mean share.
    SP = {"dry": ("Q", "DW_CONDNO<>3", "0.0001", 29), "wet": ("R", "DW_CONDNO<>2", "0", 37)}
    sp_heads = ["above half", "start", "length", "end", "rank key", "peak", "peak month", "mean"]
    put(lists, f"AC{m0 - 1}", "heatmap slot")
    for side, (_, _, _, c0_) in SP.items():
        for j, h in enumerate(sp_heads):
            put(lists, f"{col_name(c0_ + j)}{m0 - 1}", f"{side} {h}")
    sp_rows = []
    for i in range(SHARE_MONTHS):
        r = m0 + i
        row = [f"=IF(OR(DW_MODE=1;BE{r}>=100);0;IF(BF{r}>=MAX(AT{r}:BD{r});DW_MID;MATCH(MAX(AT{r}:BD{r});AT{r}:BD{r};0)))"]
        for side, (src, keep, tie, c0_) in SP.items():
            A, St, L, En, K, P, PM, Mn = (col_name(c0_ + j) for j in range(8))
            within = f"{EM};\">=\"&{St}{r};{EM};\"<=\"&M{r}"
            row += [f"=IF(AND(DW_MODE>1;{keep};ISNUMBER({src}{r}));IF({src}{r}>{HALF};1;0);0)",
                    f"=IF({A}{r}=1;M{r};\"\")" if i == 0 else f"=IF({A}{r}=1;IF({A}{r - 1}=1;{St}{r - 1};M{r});\"\")",
                    f"={A}{r}" if i == 0 else f"=IF({A}{r}=1;{L}{r - 1}+1;0)",
                    f"=IF(AND({A}{r}=1;N({A}{r + 1})<>1);M{r};\"\")",
                    f"=IF({En}{r}=\"\";\"\";{L}{r}*1000+{P}{r}+{tie}-ROW()/1000000000)",
                    f"=IF({En}{r}=\"\";\"\";MAXIFS({mcol(src)};{within}))",
                    f"=IF({En}{r}=\"\";\"\";MINIFS({EM};{within};{mcol(src)};{P}{r}))",
                    f"=IF({En}{r}=\"\";\"\";AVERAGEIFS({mcol(src)};{within}))"]
        sp_rows.append(tuple(row))
    lists.getCellRangeByName(f"AC{m0}:AS{m1}").setFormulaArray(tuple(sp_rows))
    # The heatmap's slot (AC), worked out as the maps do for a place: the share of each slot Conditions keeps (AT..BD,
    # slot 1 to 11; the middle is 0 there), no value (BE), and the middle, what the rest leaves (BF). The largest share
    # wins; a tie goes to the middle, then to the drier slot (the first).
    for j in range(11):
        put(lists, f"{col_name(45 + j)}{m0 - 1}", f"slot {j + 1}")
    put(lists, f"BE{m0 - 1}", "no value")
    put(lists, f"BF{m0 - 1}", "middle")
    hs_rows = []
    for i in range(SHARE_MONTHS):
        r, q = m0 + i, f"(1+DW_K*{SHARE_MONTHS}+{i + 1})"
        hs_rows.append(tuple(f"=IF(OR(DW_MODE=1;$Now.${col_name(8 + j)}$2=0;$Now.${col_name(8 + j)}$4=0);0;"
                             f"N(INDEX({SH};{q};$Now.${col_name(8 + j)}$2)))" for j in range(11))
                       + (f"=IF(DW_MODE=1;100;IF(DW_SCNA>0;N(INDEX({SH};{q};DW_SCNA));0))",
                          f"=IF(DW_MODE=1;0;MAX(0;100-BE{r}-SUM(AT{r}:BD{r})))"))
    lists.getCellRangeByName(f"AT{m0}:BF{m1}").setFormulaArray(tuple(hs_rows))

    # Lists from MODE_HELP: the annual mean share by side (years with all twelve months), the trend of each, and the
    # spell figures the Dashboard reads
    put(lists, f"L{MODE_HELP}", "Map modes: annual share", bold=True)
    put(lists, f"M{MODE_HELP}", "dry"), put(lists, f"N{MODE_HELP}", "wet")
    y_first, y_last = MODE_HELP + 1, MODE_HELP + MODE_YEARS
    for y in range(RANK_FROM, YEARS[-1] + 1):
        r, a = MODE_HELP + 1 + y - RANK_FROM, m0 + (y - RANK_FROM) * 12
        put(lists, f"L{r}", y)
        for c, src in (("M", "Q"), ("N", "R")):
            put(lists, f"{c}{r}", formula=f"=IF(COUNT({src}{a}:{src}{a + 11})=12;AVERAGE({src}{a}:{src}{a + 11});\"\")")
    ts = MODE_TS
    for j, h in enumerate(["years", "Theil-Sen slope a year", "Mann-Kendall S", "z", "p", "first ten", "last ten",
                           "sentence", "years shown"]):
        put(lists, f"L{ts + j}", h)
    for c, word in (("M", "DW_DRYCOL"), ("N", "DW_WETCOL")):
        Y, V = f"$L${y_first}:$L${y_last}", f"${c}${y_first}:${c}${y_last}"
        pair = f"ISNUMBER({V})*ISNUMBER(TRANSPOSE({V}))*({Y}<TRANSPOSE({Y}))"
        put(lists, f"{c}{ts}", formula=f"=COUNT({V})")
        lists.getCellRangeByName(f"{c}{ts + 1}").setArrayFormula(
            f"IF({c}{ts}<20;\"\";MEDIAN(IF({pair};(TRANSPOSE({V})-{V})/(TRANSPOSE({Y})-{Y});\"\")))")
        lists.getCellRangeByName(f"{c}{ts + 2}").setArrayFormula(f"SUM(IF({pair};SIGN(TRANSPOSE({V})-{V});0))")
        put(lists, f"{c}{ts + 3}", formula=f"=IF({c}{ts}<20;\"\";LET(n;{c}{ts};s;{c}{ts + 2};sd;SQRT(n*(n-1)*(2*n+5)/18);"
                                           f"IF(s>0;(s-1)/sd;IF(s<0;(s+1)/sd;0))))")
        put(lists, f"{c}{ts + 4}", formula=f"=IF({c}{ts}<20;\"\";2*(1-NORM.S.DIST(ABS({c}{ts + 3});1)))")
        lists.getCellRangeByName(f"{c}{ts + 5}").setArrayFormula(
            f"IF({c}{ts}<20;\"\";AVERAGE(IF(ISNUMBER({V})*({Y}<=SMALL(IF(ISNUMBER({V});{Y});10));{V})))")
        lists.getCellRangeByName(f"{c}{ts + 6}").setArrayFormula(
            f"IF({c}{ts}<20;\"\";AVERAGE(IF(ISNUMBER({V})*({Y}>=LARGE(IF(ISNUMBER({V});{Y});10));{V})))")
        slope, p = f"{c}{ts + 1}*10", f"{c}{ts + 4}"
        put(lists, f"{c}{ts + 7}", formula=f"=IF({c}{ts}<20;{word}&\": too few complete years for a trend.\";{word}&\": \"&"
                                           f"IF({slope}>=0;\"+\";\"-\")&TEXT(ABS({slope});\"0.0\")&\" points per decade over \"&"
                                           f"{c}{ts}&\" years (Theil-Sen slope; Mann-Kendall p \"&IF({p}<0.001;\"below 0.001\";"
                                           f"\"= \"&TEXT({p};\"0.000\"))&\"), from \"&TEXT({c}{ts + 5};\"0\")&\"% in the first "
                                           f"ten years to \"&TEXT({c}{ts + 6};\"0\")&\"% in the last ten; \"&IF({p}<0.05;"
                                           f"\"unlikely to be chance alone.\";\"this could be chance.\"))")
        put(lists, f"{c}{ts + 8}", formula=f"=MINIFS({Y};{V};\">=0\")&\" to \"&MAXIFS({Y};{V};\">=0\")")
    # spell figures, a column per side
    ss = MODE_SS
    for j, h in enumerate(["spells", "months above half", "longest", "longest from", "longest still running",
                           "highest share", "its month", "months with a share", "spell holding the month: start"]):
        put(lists, f"L{ss + j}", h)
    for c, side in (("M", "dry"), ("N", "wet")):
        src, _, _, c0_ = SP[side]
        A, St, L, En, K, P, PM, Mn = (mcol(col_name(c0_ + j)) for j in range(8))
        put(lists, f"{c}{ss}", formula=f"=COUNT({En})")
        put(lists, f"{c}{ss + 1}", formula=f"=SUM({A})")
        put(lists, f"{c}{ss + 2}", formula=f"=MAX({L})")
        put(lists, f"{c}{ss + 3}", formula=f"=IF({c}{ss + 2}=0;\"\";INDEX({St};MATCH({c}{ss + 2};{L};0)))")
        put(lists, f"{c}{ss + 4}", formula=f"=IF({c}{ss + 2}=0;0;IF(AND(INDEX({A};{SHARE_MONTHS})=1;INDEX({St};{SHARE_MONTHS})="
                                           f"{c}{ss + 3});1;0))")
        put(lists, f"{c}{ss + 5}", formula=f"=MAX({P})")
        put(lists, f"{c}{ss + 6}", formula=f"=IF({c}{ss + 5}=0;\"\";INDEX({PM};MATCH({c}{ss + 5};{P};0)))")
        put(lists, f"{c}{ss + 7}", formula=f"=COUNT({mcol(src)})")
        put(lists, f"{c}{ss + 8}", formula=f"=IF(DW_POS<={SHARE_FROM};\"\";IF(INDEX({A};DW_POS-{SHARE_FROM})=1;"
                                           f"INDEX({St};DW_POS-{SHARE_FROM});\"\"))")
    # the 10 longest spells, both sides together: rank key, dry or not, row on the month rows, column offset (0 or 8)
    SPK_ = f"({mcol('AH')}~{mcol('AP')})"
    for c, h in zip("LMNOP", ["longest spells", "key", "dry", "row", "offset"]):
        put(lists, f"{c}{ss + 9}", h)
    for i in range(10):
        r = ss + 10 + i
        put(lists, f"L{r}", i + 1)
        put(lists, f"M{r}", formula=f"=IF({i + 1}>COUNT({SPK_});\"\";LARGE({SPK_};{i + 1}))")
        put(lists, f"N{r}", formula=f"=IF(M{r}=\"\";\"\";ISNUMBER(MATCH(M{r};{mcol('AH')};0)))")
        put(lists, f"O{r}", formula=f"=IF(M{r}=\"\";\"\";IF(N{r};MATCH(M{r};{mcol('AH')};0);MATCH(M{r};{mcol('AP')};0)))")
        put(lists, f"P{r}", formula=f"=IF(M{r}=\"\";\"\";IF(N{r};0;8))")

    # the mean or the share by calendar month, in each phase (chart source L..O, counts P..R)
    c0 = m1 + 3
    put(lists, f"L{c0}", "")
    for c, h in zip("MNOPQR", ["El Niño", "Neutral", "La Niña", "n El Niño", "n neutral", "n La Niña"]):
        put(lists, f"{c}{c0}", h)
    for m in range(1, 13):
        r = c0 + m
        put(lists, f"L{r}", formula=f"=LEFT(INDEX($Lists.$D$1:$D$12;{m});3)")
        for c, cn, ph in (("M", "P", "El Niño"), ("N", "Q", "Neutral"), ("O", "R", "La Niña")):
            put(lists, f"{cn}{r}", formula=f"=COUNTIFS({EN_};\"{ph}\";{EO};{m};{ES};\">-1000\")")
            put(lists, f"{c}{r}", formula=f"=IF({cn}{r}=0;NA();AVERAGEIFS({ES};{EN_};\"{ph}\";{EO};{m}))")

    # episode by episode, newest first: static from Episodes, then what the unit did in it (from 1970)
    e_head = m1 + 18
    eps = [e for e in episodes if e[2] > SHARE_FROM][::-1]
    for c, h in zip("MNOPQRSTUVWXY", ["phase", "start", "end", "peak RONI", "strength", "open", "dry extreme", "its month",
                                      "dry months", "wet extreme", "its month", "wet months", "months"]):
        put(lists, f"{c}{e_head}", h)
    inside = lambda r: f"{EM};\">=\"&MAX(N{r};{SHARE_FROM + 1});{EM};\"<=\"&MIN(O{r};{N_MONTHS})"
    ep_rows = []
    for i, e in enumerate(eps):
        r = e_head + 1 + i
        ep_rows.append((e[0], e[1], e[2], e[5], e[6], e[3],
            f"=IF(Y{r}=0;\"\";IF(DW_MODE=1;IF(DW_SIGN=-1;MINIFS({EP_};{inside(r)});MAXIFS({EP_};{inside(r)}));MAXIFS({EQ};{inside(r)})))",
            f"=IF(S{r}=\"\";\"\";IF(DW_MODE=1;MINIFS({EM};{inside(r)};{EP_};S{r});MINIFS({EM};{inside(r)};{EQ};S{r})))",
            f"=IF(Y{r}=0;\"\";IF(DW_MODE=1;COUNTIFS({inside(r)};{EP_};IF(DW_SIGN=-1;\"<=-1\";\">=1\"));COUNTIFS({inside(r)};{EQ};\">50\")))",
            f"=IF(Y{r}=0;\"\";IF(DW_MODE=1;IF(DW_SIGN=-1;MAXIFS({EP_};{inside(r)});MINIFS({EP_};{inside(r)}));MAXIFS({ER};{inside(r)})))",
            f"=IF(V{r}=\"\";\"\";IF(DW_MODE=1;MINIFS({EM};{inside(r)};{EP_};V{r});MINIFS({EM};{inside(r)};{ER};V{r})))",
            f"=IF(Y{r}=0;\"\";IF(DW_MODE=1;COUNTIFS({inside(r)};{EP_};IF(DW_SIGN=-1;\">=1\";\"<=-1\"));COUNTIFS({inside(r)};{ER};\">50\")))",
            f"=IF(DW_MODE=1;COUNTIFS({inside(r)};{EP_};\">-1000\");COUNTIFS({inside(r)};{EQ};\">=0\"))"))
    for i, row in enumerate(ep_rows):
        r = e_head + 1 + i
        for c, v in zip("MNOPQR", row[:6]):
            put(lists, f"{c}{r}", v)
        for c, f in zip("STUVWXY", row[6:]):
            put(lists, f"{c}{r}", formula=f)
    e_last = e_head + len(eps)
    EA, EU, EX, EY = (f"$Lists.${c}${e_head + 1}:${c}${e_last}" for c in "MUXY")
    tally = lambda ph, col: (f"COUNTIFS({EA};\"{ph}\";{col};\">0\";{EY};\">0\")&\" of \"&COUNTIFS({EA};\"{ph}\";{EY};\">0\")")

    # where El Nino and La Nina differ most among the kabupaten and kota (All Bali only), sorted for the chart
    d_head = e_last + 3
    for c, h in zip("LMNOPQRS", ["kabupaten or kota", "El Niño mean", "La Niña mean", "n El Niño", "n La Niña", "difference",
                                  "sort key", "drier colour"]):
        put(lists, f"{c}{d_head}", h)
    for i, u in enumerate(kabs2):
        r, kc = d_head + 1 + i, col_name(19 + i)
        block_ = f"INDEX(DW_DATA;{u['k'] * N_MONTHS + SHARE_FROM + 1};DW_COL):INDEX(DW_DATA;{u['k'] * N_MONTHS + N_MONTHS};DW_COL)"
        kcol = f"$Lists.${kc}${m0}:${kc}${m1}"
        put(lists, f"L{r}", u["name"])
        for c, ph in (("M", "El Niño"), ("N", "La Niña")):
            put(lists, f"{c}{r}", formula=f"=IF(DW_KABCODE<>\"\";\"\";IFERROR(IF(DW_MODE=1;AVERAGEIFS({block_};{EN_};\"{ph}\");"
                                          f"AVERAGEIFS({kcol};{EN_};\"{ph}\"));\"\"))")
        for c, ph in (("O", "El Niño"), ("P", "La Niña")):
            put(lists, f"{c}{r}", formula=f"=IF(DW_MODE=1;COUNTIFS({EN_};\"{ph}\";{block_};\">-1000\");COUNTIFS({EN_};\"{ph}\";{kcol};\">=0\"))")
        put(lists, f"Q{r}", formula=f"=IF(AND(ISNUMBER(M{r});ISNUMBER(N{r}));IF(DW_MODE=1;(M{r}-N{r})*DW_SIGN;M{r}-N{r});\"\")")
        put(lists, f"R{r}", formula=f"=IF(ISNUMBER(Q{r});Q{r}+ROW()/1000000;\"\")")
        put(lists, f"S{r}", formula=f"=IF(ISNUMBER(Q{r});IF(DW_MODE=1;Q{r}>=0;(Q{r}>=0)=(DW_SHOW=\"dry\"));\"\")")
    d_last = d_head + len(kabs2)
    DL, DQ, DR, DS = (f"$Lists.${c}${d_head + 1}:${c}${d_last}" for c in "LQRS")
    ds_head = d_last + 2  # sorted, smallest first: Calc draws the first category of a bar chart at the bottom
    put(lists, f"M{ds_head}", "drier"), put(lists, f"N{ds_head}", "wetter")
    for i in range(len(kabs2)):
        r = ds_head + 1 + i
        at = f"MATCH(SMALL({DR};{i + 1});{DR};0)"
        put(lists, f"L{r}", formula=f"=IFERROR(INDEX({DL};{at});\"\")")
        put(lists, f"M{r}", formula=f"=IFERROR(IF(INDEX({DS};{at});INDEX({DQ};{at});0);NA())")
        put(lists, f"N{r}", formula=f"=IFERROR(IF(INDEX({DS};{at});0;INDEX({DQ};{at}));NA())")
    ds_last = ds_head + len(kabs2)
    assert ds_last < MODE_HELP, "the ENSO tables run into the map modes' rows on Lists"

    # RONI for the Over time bars: beside the Over time table, from column BB
    r_cols = [col_name(53 + i) for i in range(10)]  # BB..BK
    for c, h in zip(r_cols, ["label", "El Niño", "El Niño", "La Niña", "La Niña", "chosen month", "chosen month", "+0.5", "-0.5",
                             "RONI"]):
        put(lists, f"{c}{OT_HELP - 1}", h)
    ep_at = (lambda ph, r: f"COUNTIFS({EP['A']};\"{ph}\";{EP['B']};\"<=\"&INT((N{r}+O{r})/2);{EP['C']};\">=\"&INT((N{r}+O{r})/2))")
    ro = []
    for i in range(1, OT_N + 1):
        r = OT_HELP + i - 1
        ro.append((f"=Q{r}", f"=IF({ep_at('El Niño', r)}>0;3;0)", f"=IF({ep_at('El Niño', r)}>0;-3;0)",
                   f"=IF({ep_at('La Niña', r)}>0;3;0)", f"=IF({ep_at('La Niña', r)}>0;-3;0)",
                   f"=IF(AND(DW_POS>=N{r};DW_POS<=O{r});3;0)", f"=IF(AND(DW_POS>=N{r};DW_POS<=O{r});-3;0)", "=0.5", "=-0.5",
                   f"=AVERAGE(INDEX($ENSO.$C$2:$C${N_MONTHS + 1};N{r}):INDEX($ENSO.$C$2:$C${N_MONTHS + 1};O{r}))"))
    lists.getCellRangeByName(f"{r_cols[0]}{OT_HELP}:{r_cols[-1]}{OT_HELP + OT_N - 1}").setFormulaArray(tuple(ro))

    # On the Dashboard, under Past events and the event chart
    e0 = foot + 1
    while dash.getCellRangeByName(f"B{e0}").Position.Y < ev_bottom:
        e0 += 1
    e0 += 2
    put(dash, f"B{e0}", formula="=\"El Niño and La Niña: \"&DW_UNITNAME&\", \"&IF(DW_MODE=1;DW_SERIES;LOWER(DW_MODENAME)&\", \"&DW_MLAB)",
        size=11, bold=True)
    dash.getCellRangeByName(f"B{e0}:{last_heat}{e0}").BottomBorder = _line(RULE)

    def left_chart(name, top_row, height, rng, kind):
        top = dash.getCellRangeByName(f"B{top_row}").Position
        right = dash.getCellRangeByName(f"I{top_row}")
        rect = Rectangle(top.X, top.Y, right.Position.X + right.Size.Width - top.X, height)
        dash.Charts.addNewByName(name, rect, (lists.getCellRangeByName(rng).RangeAddress,), True, True)
        chart = dash.Charts.getByName(name).EmbeddedObject
        chart.Diagram = chart.createInstance(f"com.sun.star.chart.{kind}")
        d = chart.Diagram
        chart.HasMainTitle = False
        d.YAxis.CharHeight = d.XAxis.CharHeight = 7.0
        d.Wall.FillStyle = uno.Enum("com.sun.star.drawing.FillStyle", "NONE")
        d.Wall.LineStyle = uno.Enum("com.sun.star.drawing.LineStyle", "NONE")
        d.YMainGrid.LineColor = RULE
        d.XAxis.LineColor = d.YAxis.LineColor = RULE
        d.XAxis.CharColor = d.YAxis.CharColor = MUTED
        return chart, d

    # left: by calendar month in each phase
    put(dash, f"B{e0 + 1}", formula="=IF(DW_MODE=1;\"Mean \"&DW_SERIES;\"Share of area \"&DW_MWS)&\" by calendar month, in each phase\"",
        bold=True)
    chart, d = left_chart("enso_months", e0 + 2, 5600, f"L{c0}:O{c0 + 12}", "LineDiagram")
    chart.HasLegend = True
    chart.Legend.CharHeight = 7.0
    chart.Legend.Alignment = uno.Enum("com.sun.star.chart.ChartLegendPosition", "BOTTOM")
    d.XAxis.LabelPosition = uno.Enum("com.sun.star.chart.ChartAxisLabelPosition", "OUTSIDE_START")  # months under the chart
    for j, ph in enumerate(("El Niño", "Neutral", "La Niña")):
        rp = d.getDataRowProperties(j)
        rp.LineColor, rp.LineWidth, rp.FillColor = PHC[ph], 50, PHC[ph]
        try:
            rp.SymbolType, rp.SymbolSize = 8, uno.createUnoStruct("com.sun.star.awt.Size", 180, 180)  # circles
        except Exception:
            pass
    put(dash, f"B{e0 + 15}", formula="=IF(DW_MODE=1;\"Each point is the average of \"&DW_AREA&\"'s mean \"&DW_SERIES&\" over every month of "
                                     "that name that fell in the phase, from January 1970 on (earlier months are in a less reliable period). "
                                     "Where the red and blue lines part, the phase has gone with a different outcome here; where they run "
                                     "together, it has not. \"&IF(DW_SCALE>1;\"A \"&DW_SCALE&\"-month value covers the \"&DW_SCALE&\" months "
                                     "ending in the month named. \";\"\")&IF(DW_EDDI;\"Positive is high evaporative demand.\";\"Negative is "
                                     "dry.\");\"Each point is the average share of \"&DW_UNITNAME&\"'s cell area \"&DW_MWS&\" over every month "
                                     "of that name that fell in the phase, from January 1970 on. Where the red and blue lines part, the phase "
                                     "has gone with a different outcome here.\"&IF(DW_COND=\"Dry and wet\";\" The dry side is shown; Wet "
                                     f"only shows the wet one.\";\"\"))&\" The fewest months behind a point: \"&MIN($Lists.$P${c0 + 1}:$R${c0 + 12})&\".\"",
        size=7, colour=MUTED, merge=f"I{e0 + 17}", wrap=True)

    # left: where the phases differ most, among the kabupaten and kota
    put(dash, f"B{e0 + 19}", formula="=\"Where El Niño and La Niña differ most: \"&IF(DW_MODE=1;DW_SERIES;\"share of area \"&DW_MWS)&"
                                     "\", by kabupaten or kota\"", bold=True)
    chart, d = left_chart("enso_diff", e0 + 20, 4600, f"L{ds_head}:N{ds_last}", "BarDiagram")
    chart.HasLegend = False
    d.Vertical = True  # bars run across
    d.Stacked = True
    d.XAxis.LabelPosition = uno.Enum("com.sun.star.chart.ChartAxisLabelPosition", "OUTSIDE_START")  # names left, clear of bars
    d.YAxis.GapWidth, d.YAxis.Overlap = 40, 100
    for j, colour in enumerate((DRY, WET)):
        rp = d.getDataRowProperties(j)
        rp.FillColor = colour
        rp.LineStyle = uno.Enum("com.sun.star.drawing.LineStyle", "NONE")
    put(dash, f"B{e0 + 31}", formula="=IF(DW_KABCODE<>\"\";\"Shown for All Bali: choose All Bali under Kabupaten or kota to compare "
                                     "its 9 kabupaten and kota.\";IF(DW_MODE=1;\"For each kabupaten or kota: its mean \"&DW_SERIES&\" "
                                     "over all El Niño months minus its mean over all La Niña months, with the sign arranged so that a bar to "
                                     "the right means \"&IF(DW_EDDI;\"higher evaporative demand\";\"drier\")&\" in El Niño. All calendar "
                                     "months are pooled, so a place whose response is confined to one season shows a shorter bar than that "
                                     "season alone would give.\";\"For each kabupaten or kota: the mean share of its cell area \"&DW_MWS&\" "
                                     "over all El Niño months minus the mean over all La Niña months, in percentage points. A bar to the "
                                     "right means more of the area \"&DW_MWS&\" in El Niño. All calendar months are pooled.\")&\" From "
                                     "1970; a difference, not a test of significance.\")",
        size=7, colour=MUTED, merge=f"I{e0 + 33}", wrap=True)

    # right: RONI over the Over time years
    put(dash, f"K{e0 + 1}", formula="=\"Relative Oceanic Niño Index, \"&" + ML("DW_T0") + "&\" to \"&" + ML("DW_T1"), bold=True)
    chart, d = ot_chart("enso_roni", e0 + 2, 4200, 53, 62)
    d.NumberOfLines = 3
    d.YAxis.Min, d.YAxis.Max, d.YAxis.StepMain = -3.0, 3.0, 1.0
    d.XAxis.LabelPosition = uno.Enum("com.sun.star.chart.ChartAxisLabelPosition", "OUTSIDE_START")
    d.YAxis.GapWidth, d.YAxis.Overlap = 0, 100
    for j, colour in enumerate((0xF3D9D5, 0xF3D9D5, 0xD8E2F5, 0xD8E2F5, INK, INK)):
        rp = d.getDataRowProperties(j)
        rp.FillColor = colour
        rp.LineStyle = uno.Enum("com.sun.star.drawing.LineStyle", "NONE")
    # the three lines (+0.5, -0.5, RONI): the old API's row properties do not reach them here, chart2 does
    lines = [ser for cs in chart.getFirstDiagram().getCoordinateSystems() for ct in cs.getChartTypes()
             if ct.ChartType.endswith("LineChartType") for ser in ct.getDataSeries()]
    for ser, (colour, width) in zip(lines, ((0x9CA3AF, 15), (0x9CA3AF, 15), (INK, 35))):
        ser.Color, ser.LineWidth = colour, width
    put(dash, f"K{e0 + 12}", formula="=\"The Relative Oceanic Niño Index (RONI) measures how warm or cold the central equatorial Pacific is "
                                     "against the rest of the tropics. An episode is five or more overlapping three-month seasons at or beyond "
                                     "+0.5 (El Niño, red) or -0.5 (La Niña, blue). The years are those of From year and To year; the dark bar is "
                                     "\"&DW_WHEN&\".\"", size=7, colour=MUTED, merge=f"{last_heat}{e0 + 13}", wrap=True)

    # right: episode by episode
    put(dash, f"K{e0 + 15}", "Episode by episode", bold=True)
    put(dash, f"K{e0 + 16}", formula="=IF(DW_MODE=1;\"Since January 1970: in \"&" + tally("El Niño", EU) + "&\" El Niño episodes \"&"
                                     "DW_AREA&\"'s mean reached the \"&DW_DRYW&\" onset level (\"&IF(DW_SIGN=-1;\"-1.0\";\"1.0\")&\") in at "
                                     "least one month, and in \"&" + tally("El Niño", EX) + "&\" the \"&DW_WETW&\" one. In La Niña "
                                     "episodes: \"&DW_DRYW&\" in \"&" + tally("La Niña", EU) + "&\", \"&DW_WETW&\" in \"&"
                                     + tally("La Niña", EX) + "&\". These are counts of what happened, not a forecast.\";\"Since January "
                                     "1970: in \"&" + tally("El Niño", EU) + "&\" El Niño episodes more than half of the area was \"&DW_MWD&\" "
                                     "in at least one month, and in \"&" + tally("El Niño", EX) + "&\" more than half was \"&DW_MWW&\". In "
                                     "La Niña episodes: \"&" + tally("La Niña", EU) + "&\" and \"&" + tally("La Niña", EX) + "&\". Counts "
                                     "of what happened, not a forecast.\")",
        size=8, merge=f"{last_heat}{e0 + 17}", wrap=True)
    widths = [8, 7, 7, 6, 9, 12, 8, 12, 8]
    starts = [10 + sum(widths[:i]) for i in range(len(widths))]
    span_of = lambda i, r: (f"{col_name(starts[i])}{r}", f"{col_name(starts[i] + widths[i] - 1)}{r}")
    th = e0 + 19
    hdr = ["\"Episode\"", "\"From\"", "\"To\"", "\"Peak RONI\"", "\"Strength\"",
           "IF(DW_MODE=1;IF(DW_EDDI;\"Highest demand\";\"Driest month\");\"Largest share \"&DW_MWD)",
           "IF(DW_MODE=1;\"Months at \"&DW_DRYW&\" level\";\"Months above half\")",
           "IF(DW_MODE=1;IF(DW_EDDI;\"Lowest demand\";\"Wettest month\");\"Largest share \"&DW_MWW)",
           "IF(DW_MODE=1;\"Months at \"&DW_WETW&\" level\";\"Months above half\")"]
    for i, h in enumerate(hdr):
        a, b = span_of(i, th)
        put(dash, a, formula="=" + h, size=7, colour=MUTED, merge=b, wrap=True)
        dash.getCellRangeByName(a).VertJustify = 3
    dash.getCellRangeByName(f"K{th}:{last_heat}{th}").BottomBorder = _line(RULE)
    rows.getByIndex(th - 1).Height = 650
    YM = lambda x: f"(1950+INT(({x}-1)/12))&\"-\"&TEXT(MOD({x}-1;12)+1;\"00\")"
    for i, e in enumerate(eps):
        r, lr = th + 1 + i, e_head + 1 + i
        vals = [e[0], f"{1950 + (e[1] - 1) // 12}-{(e[1] - 1) % 12 + 1:02d}",
                "running" if e[3] else f"{1950 + (e[2] - 1) // 12}-{(e[2] - 1) % 12 + 1:02d}", f"{e[5]:.2f}", e[6]]
        for j, v in enumerate(vals):
            a, b = span_of(j, r)
            put(dash, a, v, size=8, merge=b, bold=j == 0, colour=PHC[e[0]] if j == 0 else None)
        L = lambda c: f"$Lists.${c}${lr}"
        ext = lambda v, t: (f"=IF({L(v)}=\"\";\"-\";IF(DW_MODE=1;IF(ROUND({L(v)};2)=0;\"0.00\";TEXT({L(v)};\"0.00\"));"
                            f"TEXT({L(v)};\"0\")&\"%\")&\" in \"&{YM(L(t))})")
        cnt = lambda c: f"=IF({L('Y')}=0;\"-\";{L(c)}&\" of \"&{L('Y')})"
        for j, f in zip(range(5, 9), (ext("S", "T"), cnt("U"), ext("V", "W"), cnt("X"))):
            a, b = span_of(j, r)
            put(dash, a, formula=f, size=8, merge=b)
    foot = th + len(eps)
    foot = max(foot, e0 + 33)

    # How to read this (the site's section of that name and its "i" texts, site/index.md), across the foot of the page.
    # Four rows of two paragraphs, left B:I and right K to the heatmap's edge. Merged wrapped cells do not grow, so each
    # row is given the height its longer paragraph needs (Carlito 8 pt: measured in the PDF, about 0.75 mm a
    # letter on average, 0.8 kept for room; 3.6 mm a line).
    hr = foot + 3
    put(dash, f"B{hr}", "How to read this", size=11, bold=True)
    dash.getCellRangeByName(f"B{hr}:{last_heat}{hr}").BottomBorder = _line(RULE)
    pairs = [
        (("The three indices",
          "SPI standardises rainfall; negative is dry. SPEI standardises rainfall minus potential evapotranspiration; "
          "negative is dry. EDDI standardises evaporative demand alone: positive is high demand, its dry side, and its "
          "other side, low demand, is not the same as wet. For all three, 0 is normal for that place and time of year "
          "against 1991 to 2020, and a step of 1 is about one standard deviation. SPEI shares its rainfall with SPI and its "
          "demand with EDDI, so two of them agreeing is not independent confirmation."),
         ("Classes and share of area",
          "SPI classes follow WMO-No. 1090, Table 1: moderately dry from -1.0, severely dry from -1.5, extremely dry from "
          "-2.0, and the same on the wet side. drywet-explorer applies them to SPEI as a working choice, not a published "
          "standard. EDDI classes are its percentile categories (ED0 to ED4, EW0 to EW4). A share of area counts every "
          "1/24 degree grid cell (about 21 square kilometres) that a boundary touches, each at its full area, so a cell on "
          "a border counts for both neighbours. Bali has 319 cells; its kabupaten and kota have 12 (Kota Denpasar) to 103 "
          "(Buleleng), 436 between them; its kecamatan 4 (Denpasar Utara) to 39 (Gerokgak). A small place moves in large "
          "steps. Shares are whole percent and start in 1970.")),
        (("Months: the accumulation period",
          "The number of months summed, ending in the month shown: a 3-month value for September covers July, August "
          "and September. 1 month is quick to change, 3 months a season, 6 months two seasons, 12 months a full year. It "
          "is the window being summed, not how long a dry or wet spell has lasted. Where a season is normally almost dry, "
          "a short period has little room to move and can read near normal while a longer one shows the deficit "
          "(drywet-explorer, after WMO-No. 1090): compare the four periods in the strip under Over time."),
         ("Events of the average",
          "An event is found on the mean index of the chosen place. It starts in the first month the mean reaches 1.0 on "
          "one side and runs until the mean crosses zero (WMO-No. 1090, section 6.1, here extended to wet events and to "
          "SPEI and EDDI). Duration is months from start to end; magnitude the sum of the absolute monthly mean over "
          "them. Being inside an event is not the same as being dry this month: an event lasts until the index is back "
          "to zero. Nor does an event of the average mean every place inside stayed dry or wet, or that the same places "
          "did: the cell-by-cell shares stand beside it, and How long maps them.")),
        (("Map shows",
          "This month: each place in the class of its mean. How long: how many months the event running in each grid "
          "cell has lasted. Status: what that event is doing (new, deepening, persisting, easing, just ended). Pattern: "
          "the space-time pattern of the 12 months up to the month shown (emerging hot spot analysis); the site's 8 "
          "patterns a side are grouped into 5 here. Driver: which of SPI, SPEI and EDDI are at 1.0 or beyond on each side "
          "this month, read together, whatever the Index choice; it does not say which moved first. In the last four a "
          "place's figures are shares of its cells, and on the maps a place takes the slot with its largest share (a tie "
          "goes to the middle, then to the drier slot): that rule is this dashboard's, the site colours cells. The "
          "heatmap colours each month by the same rule, and the 36-month chart stacks every slot's share."),
         ("Less reliable periods",
          "Before 1970, everywhere: at the cells that hold rain gauges, TerraClimate's annual rainfall is about 10% of "
          "normal below the gauges in the 1950s and 4% in the 1960s (drywet-explorer's check; its 1950s gauges are almost "
          "all in Java). Those months are kept and shown, but ranks, shares and the paragraph's averages start in 1970, "
          "and Past events counts them apart as early. drywet-explorer also marks months before 1984 in northern and "
          "central Sumatra and West Kalimantan; no place in Bali is in that region.")),
        (("Conditions",
          "Dry and wet: both sides in colour. Dry only: the wet side goes to the middle slot on the maps and its tile "
          "shows a dash, and the paragraph speaks of the dry side. Wet only: the reverse. For EDDI the two sides are high "
          "and low evaporative demand."),
         ("Over time, El Niño and La Niña",
          "From year and To year set the window of the Over time charts. A chart holds 240 bars, so 10 years give each "
          "month two bars, 20 years one, and a longer window averages several months a bar. ENSO is the Relative Oceanic "
          "Niño Index (RONI) of NOAA's Climate Prediction Center: an episode is five or more overlapping three-month "
          "seasons at or beyond +0.5 (El Niño) or -0.5 (La Niña), 22 of each in the record. The averages by phase are "
          "counts and means from 1970, with no test of significance and no forecast.")),
    ]
    width_mm = {side: dash.getCellRangeByName(rng).Size.Width / 100 for side, rng in (("L", "B1:I1"), ("R", f"K1:{last_heat}1"))}
    r = hr + 2
    for (lh, lt), (rh, rt) in pairs:
        put(dash, f"B{r}", lh, size=9, bold=True)
        put(dash, f"K{r}", rh, size=9, bold=True)
        put(dash, f"B{r + 1}", lt, size=8, merge=f"I{r + 1}", wrap=True)
        put(dash, f"K{r + 1}", rt, size=8, merge=f"{last_heat}{r + 1}", wrap=True)
        lines = max(-(-len(lt) // int(width_mm["L"] / 0.8)), -(-len(rt) // int(width_mm["R"] / 0.8)))
        dash.getRows().getByIndex(r).Height = (lines + 1) * 360 + 150  # a spare line: the screen wraps wider
        r += 3
    put(dash, f"B{r}", "Baseline 1991 to 2020. Boundaries are present-day (BIG kecamatan, 2026-06-01) and are applied to "
                       "every month back to 1950. Sources, the maps and how the sheets work: the About sheet.",
        size=7, colour=MUTED, merge=f"{last_heat}{r}")
    foot = r

    # About ----------------------------------------------------------------------------------------------------------
    text = [
        ("Dry and wet in Bali: an offline dashboard in LibreOffice Calc", True),
        ("", False),
        ("What the indices, classes, map modes, events and less reliable periods mean: How to read this, at the foot of "
         "the Dashboard. This sheet keeps the sources, the maps and how the workbook is built.", False),
        ("", False),
        ("Data", True),
        ("drywet-explorer, https://bennyistanto.github.io/drywet-explorer/, from TerraClimate. Exported with "
         "export_drywet.py into data/: the means, events and ENSO as the site stores them; the shares of area and the "
         "trend computed there the way the site does (checked against the site's own files).", False),
        ("Maps", True),
        ("Location Maps thematic maps (Indonesia from BIG kecamatan 2026-06-01, simplified at 250 m), unique values in "
         "ColorBrewer BrBG. With Location Maps installed they recolour when the dropdowns change; without it they stay as "
         "last drawn. Their tables are on the sheets Map kabupaten and Map kecamatan.", False),
        ("How it works", True),
        ("No macros. The dropdowns feed the named cells on the Lists sheet (DW_POS, DW_MODE, DW_UNIT...), the Now sheet "
         "works out every unit in the mode shown, and every number and sentence on the Dashboard is a formula over the "
         "sheets Data, Shares, Events, Trend, ENSO and Episodes.", False),
    ]
    about.Columns.getByIndex(0).Width = 18000
    for i, (line, bold) in enumerate(text):
        put(about, f"A{i + 1}", line, bold=bold, size=12 if i == 0 else 9).IsTextWrapped = True

    # View: dashboard first, no grid, controls frozen ---------------------------------------------------------------
    doc.unlockControllers()
    # Maps at dashboard size, placed under their headings. Location Maps keeps this size when settings redraw a map.
    from com.sun.star.awt import Point, Size
    top = dash.getCellRangeByName("B15").Position
    for link, col in zip(maps, ("B", "F")):
        group = calc._find_group(doc, link.name)
        paper = calc._paper(group)  # the map's background: scale and place by it
        scale = 9400 / paper.Size.Width
        size = group.Size
        group.setSize(Size(round(size.Width * scale), round(size.Height * scale)))
        # Resizing shrinks the legend's text boxes but not their 7 pt letters, so a label wrapped into the row below.
        # Scale the letters too; a refresh changes only the words, so the size stays.
        for i in range(group.Count):
            s = group.getByIndex(i)
            if calc._key(s).startswith("label:"):
                s.CharHeight = round(s.CharHeight * scale, 1)
        p, g = paper.Position, group.Position
        target = Point(dash.getCellRangeByName(f"{col}15").Position.X, top.Y)
        group.setPosition(Point(g.X + target.X - p.X, g.Y + target.Y - p.Y))
        print(f"     {link.name}: group {size.Width} x {size.Height} -> {group.Size.Width} x {group.Size.Height}")
    view = doc.CurrentController
    for s in (dash, about):
        view.setActiveSheet(s)
        view.ShowGrid = False
    view.setActiveSheet(dash)
    view.HasColumnRowHeaders = False
    view.freezeAtPosition(0, 7)
    view.select(dash.getCellRangeByName("B5"))
    page_style = doc.StyleFamilies.getByName("PageStyles").getByName(dash.PageStyle)
    page_style.IsLandscape = False
    page_style.Width, page_style.Height = 29700, 42000  # A3 portrait: the sheet is long now
    page_style.ScaleToPagesX, page_style.ScaleToPagesY = 1, 1
    page_style.HeaderIsOn = page_style.FooterIsOn = False
    dash.setPrintAreas((CellRangeAddress(0, 0, 0, HEAT_COL + len(YEARS), foot),))
    doc.calculateAll()
    return doc, maps


def map_on(ctx, doc, table_sheet, map_sheet, packs, level, style):
    """A Location Maps thematic map of Bali: its table on table_sheet (with 11 slot rows below it), the map drawn on
    map_sheet. Location Maps finds a map by its name on any sheet, so it reconnects and recolours it there.
    Returns the link, the number of units and the value column."""
    feats = core.select(core.pack(packs, "idn", level), "ID51")
    _, n, cols = calc._table(table_sheet, feats, level, "Value")
    for k in range(11):  # the slot rows must exist before the first paint, so the legend holds every slot
        table_sheet.getCellByPosition(0, n + 1 + k).setString(f"slot{k + 1:02d}")
    name = calc._new_name(doc)
    info = {"iso": "idn", "level": level, "area": "ID51", "styles": []}
    # Location Maps writes its texts in the Default cell style's font. Lend it the dashboard font while drawing only,
    # so the dashboard's own cells keep their fonts.
    default = doc.StyleFamilies.getByName("CellStyles").getByName("Default")
    was, default.CharFontName = default.CharFontName, FONT
    try:
        calc._draw(ctx, doc, map_sheet.DrawPage, packs, name, info, style, 1000, 90000)  # out of the way until placed
    finally:
        default.CharFontName = was
    doc.DocumentProperties.UserDefinedProperties.addProperty(name, REMOVEABLE, json.dumps(info))
    doc.NamedRanges.addNewByName(name, table_sheet.getCellRangeByPosition(0, 0, cols - 1, n + 11).AbsoluteName,
                                 table_sheet.getCellByPosition(0, 0).CellAddress, 0)
    return calc.MapLink(doc, name), n, cols - 1


if __name__ == "__main__":
    import time
    t0 = time.time()
    with office() as (ctx, desk):
        doc, maps = build(ctx, desk)
        doc.storeToURL(OUT.as_uri(), props(FilterName="calc8"))
        print(f"{OUT} ({OUT.stat().st_size / 1e6:.1f} MB, {time.time() - t0:.0f} s)")
        doc.close(True)
