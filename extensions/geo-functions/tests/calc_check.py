"""End-to-end check in a real LibreOffice: install the built extension into a private, headless LibreOffice and use the
functions in a sheet. Run with LibreOffice's Python, after tools/build_oxt.py:

    "C:/Program Files/LibreOffice/program/python.exe" tests/calc_check.py [language]

language: a user interface language for the private profile, such as id. Prints one line per check.
"""
import math
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import uno
from com.sun.star.beans import PropertyValue

ROOT = Path(__file__).resolve().parents[1]
LANGUAGE = sys.argv[1] if len(sys.argv) > 1 else None
fails = 0

SETTINGS = """<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry">
<item oor:path="/org.openoffice.Office.Update/Update"><prop oor:name="Enabled" oor:op="fuse"><value>false</value></prop></item>
{}</oor:items>
"""
UI = ('<item oor:path="/org.openoffice.Office.Linguistic/General"><prop oor:name="UILocale" oor:op="fuse">'
      '<value>{}</value></prop></item>\n')


def props(**kw):
    out = []
    for k, v in kw.items():
        p = PropertyValue()
        p.Name, p.Value = k, v
        out.append(p)
    return tuple(out)


def check(label, ok, extra=""):
    global fails
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {label} {extra}", flush=True)


def run(ctx, desktop):
    doc = desktop.loadComponentFromURL("private:factory/scalc", "_blank", 0, props(Hidden=True))
    sheet = doc.Sheets.getByIndex(0)
    jakarta = -(6 + 12 / 60 + 30 / 3600)
    cases = [  # (cell contents in column A, formula in column B, expected value or text, or "error")
        ("6°12'30\"S", "=GEO_PARSE(A{r})", jakarta),
        ("6,2083 LS", "=GEO_PARSE(A{r})", -6.2083),
        ("106°49' BT", "=GEO_PARSE(A{r})", 106 + 49 / 60),
        ("-6.2, 106.8", '=GEO_PARSE(A{r};"lon")', 106.8),
        ("-6.2, 106.8", '=GEO_PARSE(A{r};"lintang")', -6.2),
        (-6.25, "=GEO_PARSE(A{r})", -6.25),
        ("6°61'S", "=GEO_PARSE(A{r})", "error"),
        ("-6.2, 106.8", "=GEO_PARSE(A{r})", "error"),
        (None, "=GEO_PARSE(A{r})", 0.0),  # Calc passes an empty cell as 0
        (None, "=GEO_PARSE(\"6°12'S\")", -6.2),
        (None, "=GEO_CHECK(-6.2;106.8)", "ok"),
        (None, "=GEO_CHECK(A{r};0)", "zero"),
        (None, '=GEO_CHECK(A{r};"")', "empty"),
        ("-6.2", '=GEO_CHECK(A{r};"106.8")', "ok"),
        (106.8, "=GEO_CHECK(A{r};-6.2)", "swapped"),
        (0, "=GEO_CHECK(A{r};0)", "zero"),
        (None, "=GEO_CHECK(A{r};106.8)", "zero"),
        ("abc", "=GEO_CHECK(A{r};106.8)", "unreadable"),
        (-6.2, "=GEO_CHECK(A{r};250)", "lon 0-360"),
        ("6°12'S", "=GEO_CHECK(A{r};\"106°49'E\")", "ok"),
    ]
    for i, (a, formula, _) in enumerate(cases):
        r = i + 1
        cell = sheet.getCellByPosition(0, i)
        if isinstance(a, str):
            cell.setString(a)
        elif a is not None:
            cell.setValue(a)
        sheet.getCellByPosition(1, i).setFormula(formula.format(r=r))
    doc.calculateAll()
    for i, (a, formula, want) in enumerate(cases):
        cell = sheet.getCellByPosition(1, i)
        label = f"{formula.format(r=i + 1)} with A={a!r}"
        error = cell.getError()
        if want == "error":
            check(label, error != 0, f"-> error {error}")
        elif isinstance(want, str):
            check(label, error == 0 and cell.getString() == want, f"-> {cell.getString()!r} (error {error})")
        else:
            check(label, error == 0 and math.isclose(cell.getValue(), want, abs_tol=1e-9), f"-> {cell.getValue()!r} (error {error})")

    # A range: one result per cell, a bad cell gives an error only in its own place
    for i, text in enumerate(("6°12'S", "abc", "106.8 E")):
        sheet.getCellByPosition(3, i).setString(text)
    sheet.getCellRangeByName("E1:E3").setArrayFormula("GEO_PARSE(D1:D3)")
    doc.calculateAll()
    got = [(sheet.getCellByPosition(4, i).getValue(), sheet.getCellByPosition(4, i).getError()) for i in range(3)]
    check("array GEO_PARSE(D1:D3)", math.isclose(got[0][0], -6.2) and got[1][1] != 0 and math.isclose(got[2][0], 106.8),
          f"-> {got}")
    sheet.getCellRangeByName("F1:F3").setArrayFormula("GEO_CHECK(D1:D3;106.8)")
    doc.calculateAll()
    got = [sheet.getCellByPosition(5, i).getString() for i in range(3)]
    check("array GEO_CHECK(D1:D3;106.8)", got == ["ok", "unreadable", "unreadable"], f"-> {got}")

    geodesy_checks(doc)
    weather_checks(doc)
    batch_c_checks(doc)
    batch_d_checks(doc)

    # The help in Insert > Function
    names = ctx.ServiceManager.createInstanceWithContext("com.sun.star.sheet.FunctionDescriptions", ctx)
    found = {}
    for i in range(names.getCount()):
        d = {p.Name: p.Value for p in names.getByIndex(i)}
        if d.get("Name", "") in ALL:
            found[d["Name"]] = d
    check(f"all {len(ALL)} functions listed in Insert > Function", set(found) == set(ALL), f"-> {sorted(found)}")
    for name, d in found.items():
        args = [a.Name for a in d.get("Arguments", ())]
        print(f"     {name}: {d.get('Description', '')[:90]}... args {args}", flush=True)
    doc.close(True)


ALL = ["GEO_PARSE", "GEO_CHECK", "GEO_FORMAT", "GEO_DIST", "GEO_BEARING", "GEO_DEST", "GEO_AREA", "GEO_LENGTH",
       "GEO_IN_POLY", "GEO_CELL_AREA", "GEO_DEG_LEN", "GEO_UTM", "GEO_FROM_UTM", "GEO_WEBMERC", "GEO_FROM_WEBMERC",
       "SUN_RISE", "SUN_SET", "SUN_NOON", "SUN_ELEV", "SUN_AZIMUTH", "SUN_DAYLENGTH", "SUN_RA", "SUN_RSO", "SUN_RS",
       "CAL_DEKAD", "MET_ES", "MET_EA", "MET_VPD", "MET_DEWPOINT", "MET_RH", "MET_PRESSURE", "MET_PSYCHRO", "MET_WIND2M",
       "MET_WIND_UV", "MET_WIND_SD", "MET_WIND_MEAN", "CLIM_ET0", "CLIM_ET0_HS",
       "CLIM_SPI", "CLIM_SPI_CLASS", "CLIM_ANOM", "CLIM_SEN", "CLIM_MK", "CLIM_ETCCDI", "HYD_SCS", "HYD_RATIONAL",
       "HYD_TC", "HYD_IDF", "HYD_MANNING", "HYD_SECTION", "HYD_PLOTPOS", "HYD_GUMBEL", "HYD_LP3", "HYD_NSE", "HYD_KGE",
       "HYD_PBIAS", "GEO_TM", "GEO_FROM_TM", "GEO_ECEF", "GEO_FROM_ECEF", "GEO_ALONG", "GEO_XTRACK", "GEO_NEAREST",
       "GEO_CENTROID", "GEO_IN_BBOX", "GEO_TILE", "GEO_FROM_TILE", "GEO_GEOHASH", "GEO_FROM_GEOHASH", "GEO_WKT",
       "GEO_GEOJSON", "GEO_MAGDEC"]


def geodesy_checks(doc):
    """Batch A in a second sheet. Expected values from pyproj 3.7.2 / PROJ 9.5.1 where PROJ has the function, else
    from tests/test_geodesy.py's references (cell area: numerical integral; degree length: published WGS84 values)."""
    doc.Sheets.insertNewByName("geo", 1)
    sh = doc.Sheets.getByName("geo")
    # A polygon around Jakarta in H1:I4, a track in the same cells
    for i, (y, x) in enumerate([(-6.1, 106.7), (-6.1, 107.0), (-6.4, 107.0), (-6.4, 106.7)]):
        sh.getCellByPosition(7, i).setValue(y)
        sh.getCellByPosition(8, i).setValue(x)
    sh.getCellByPosition(9, 0).setString("-6.2")  # J1: a latitude as text
    tol_m = 1e-6
    cases = [  # (formula, expected, absolute tolerance)
        ("=GEO_DIST(-6.2;106.8;-8.65;115.2)", 965985.6551094676, tol_m),
        ('=GEO_DIST(J1;"106°48\'E";-8.65;115.2)', 965985.6551094676, tol_m),
        ('=GEO_DIST(-6.2;106.8;-8.65;115.2;"sphere")', 965356.1871739059, 1e-3),
        ("=GEO_AREA(H1:H5;I1:I5)", 1101407986.153984, 1e-3),  # the empty row 5 is skipped
        ("=GEO_DIST(-6.2;106.8;Z1;115.2)", 1158021.5015683328, 1e-6),  # one empty cell arrives as 0 (Calc), not empty
        ('=GEO_DIST(-6.2;106.8;-8.65;115.2;"flat")', "error", 0),
        ("=GEO_BEARING(-6.2;106.8;-8.65;115.2)", 106.80306959137326, 1e-9),
        ("=GEO_BEARING(-6.2;106.8;-8.65;115.2;TRUE())", 105.71537376069135, 1e-9),
        ('=GEO_DEST(-6.2;106.8;45;100000;"lat")', -5.5602102575493335, 1e-9),
        ('=GEO_DEST(-6.2;106.8;45;100000;"lon")', 107.43817455114049, 1e-9),
        ("=GEO_DEST(-6.2;106.8;45;100000)", -5.5602102575493335, 1e-9),  # not an array formula: the first part
        ("=GEO_AREA(H1:H4;I1:I4)", 1101407986.153984, 1e-3),
        ("=GEO_LENGTH(H1:H4;I1:I4)", 99573.34614281151, tol_m),
        ("=GEO_AREA(H1:H2;I1:I2)", "error", 0),
        ("=GEO_IN_POLY(-6.2;106.8;H1:H4;I1:I4)", 1, 0),
        ("=GEO_IN_POLY(-6.2;107.1;H1:H4;I1:I4)", 0, 0),
        ("=GEO_CELL_AREA(0.125;0.25)", 769314629.2063975, 1e-3),
        ("=GEO_DEG_LEN(0)", 110574.27582159435, 1e-6),
        ('=GEO_DEG_LEN(-6.2;"lon")', 110672.6999557845, 1e-6),
        ('=GEO_UTM(-6.2;106.8;"zone")', 48, 0),
        ('=GEO_UTM(-6.2;106.8;"hemisphere")', "S", 0),
        ('=GEO_UTM(-6.2;106.8;"easting")', 699163.3905646855, tol_m),
        ('=GEO_UTM(-6.2;106.8;"northing")', 9314348.96157999, tol_m),
        ('=GEO_UTM(85;106.8;"zone")', "error", 0),
        ('=GEO_FROM_UTM(48;"S";699163.3905646855;9314348.96157999;"lat")', -6.2, 1e-10),
        ('=GEO_FROM_UTM(48;"S";699163.3905646855;9314348.96157999;"lon")', 106.8, 1e-10),
        ('=GEO_WEBMERC(-6.2;106.8;"x")', 11888921.616721617, tol_m),
        ('=GEO_WEBMERC(-6.2;106.8;"y")', -691531.7440853078, tol_m),
        ('=GEO_FROM_WEBMERC(11888921.616721617;-691531.7440853078;"lat")', -6.2, 1e-10),
        ('=GEO_FORMAT(-6.208333333;"lat")', "6°12'30.0\"S", 0),
        ('=GEO_FORMAT(106.8;"lon";"dm";2;"id")', "106°48.00'BT", 0),
        ('=GEO_PARSE(GEO_FORMAT(-73.123456;"lon";"dms";3))', -73.123456, 2e-7),
    ]
    for i, (formula, _, _) in enumerate(cases):
        sh.getCellByPosition(1, i).setFormula(formula)
    doc.calculateAll()
    for i, (formula, want, tol) in enumerate(cases):
        cell = sh.getCellByPosition(1, i)
        error = cell.getError()
        if want == "error":
            check(formula, error != 0, f"-> error {error}")
        elif isinstance(want, str):
            check(formula, error == 0 and cell.getString() == want, f"-> {cell.getString()!r} (error {error})")
        else:
            check(formula, error == 0 and abs(cell.getValue() - want) <= tol, f"-> {cell.getValue()!r} (error {error})")

    # Several results as an array formula: a row for one point, a block for a column of points
    sh.getCellRangeByName("D1:G1").setArrayFormula("GEO_UTM(-6.2;106.8)")
    sh.getCellRangeByName("D3:E6").setArrayFormula("GEO_DEST(H1:H4;I1:I4;90;1000)")
    sh.getCellRangeByName("K1:K4").setArrayFormula("GEO_LENGTH(H1:H4;I1:I4;TRUE())")
    sh.getCellRangeByName("L1:L4").setArrayFormula("GEO_IN_POLY(H1:H4+0.01;I1:I4+0.01;H1:H4;I1:I4)")
    doc.calculateAll()
    row = [sh.getCellByPosition(c, 0) for c in range(3, 7)]
    got = (row[0].getValue(), row[1].getString(), row[2].getValue(), row[3].getValue())
    check("array GEO_UTM -> zone, hemisphere, easting, northing",
          got[0] == 48 and got[1] == "S" and abs(got[2] - 699163.3905646855) < tol_m, f"-> {got}")
    block = [[sh.getCellByPosition(c, r).getValue() for c in (3, 4)] for r in range(2, 6)]
    check("array GEO_DEST over a column -> lat and lon columns",
          all(abs(b[0] - y) < 0.001 and b[1] > x for b, y, x in zip(block, (-6.1, -6.1, -6.4, -6.4), (106.7, 107.0, 107.0, 106.7))),
          f"-> {block}")
    run = [sh.getCellByPosition(10, r).getValue() for r in range(4)]
    check("array GEO_LENGTH cumulative", run[0] == 0 and abs(run[3] - 99573.34614281151) < tol_m and run == sorted(run),
          f"-> {run}")
    inside = [sh.getCellByPosition(11, r).getValue() for r in range(4)]
    check("array GEO_IN_POLY (only the corner moved inwards is inside)", inside == [0, 0, 0, 1], f"-> {inside}")


def weather_checks(doc):
    """Batch B in a third sheet. Expected values are FAO-56 worked examples (printed, rounded) and US Naval Observatory
    times (printed to the minute), as in tests/test_weather.py."""
    doc.Sheets.insertNewByName("weather", 2)
    sh = doc.Sheets.getByName("weather")
    sh.getCellByPosition(13, 0).setValue(350)  # N1:N2 two wind directions
    sh.getCellByPosition(13, 1).setValue(10)
    jkt = "-6.2;106.8;DATE(2026;12;8);7"
    cases = [  # (formula, expected, absolute tolerance)
        ("=CLIM_ET0(12.3;21.5;50.8;100;DATE(2026;7;6);63;84;0.748*2.78;22.07)", 3.88, 0.01),   # FAO-56 example 18
        ("=CLIM_ET0(14.8;26.6;45.72;200;DATE(2026;7;15))", 4.56, 0.02),                       # example 20
        ("=CLIM_ET0(14.8;26.6;45.72;200;DATE(2026;7;15);;;1)", 4.2, 0.05),
        ("=CLIM_ET0_HS(14.8;26.6;45.72;DATE(2026;7;15))", 5.0, 0.05),
        ("=CLIM_ET0(26.6;14.8;45.72;200;DATE(2026;7;15))", "error", 0),                       # Tmin above Tmax
        ("=SUN_RA(-20;DATE(2026;9;3))", 32.2, 0.05),                                         # example 8
        ("=SUN_DAYLENGTH(-20;DATE(2026;9;3))", 11.7, 0.05),                                  # example 9
        ("=SUN_RS(-22.9;DATE(2026;5;15);220/31)", 14.5, 0.1),                                 # example 10
        ("=SUN_RSO(13.7333;DATE(2026;4;15);2)", 28.5, 0.06),                                  # example 16
        (f"=SUN_RISE({jkt})*1440", 5 * 60 + 30, 1.5),                                         # USNO 05:30
        (f"=SUN_SET({jkt})*1440", 17 * 60 + 59, 1.5),                                         # USNO 17:59
        ("=SUN_NOON(106.8;DATE(2026;12;8);7)*1440", 11 * 60 + 45, 1.5),                       # USNO 11:45
        ('=SUN_RISE(-6.2;106.8;"2026-12-08";7;-6)*1440', 5 * 60 + 8, 1.5),                    # civil, USNO 05:08
        ("=SUN_RISE(78.2;15.6;DATE(2026;6;21);2)", "error", 0),                              # midnight sun
        (f"=SUN_ELEV(-6.2;106.8;DATE(2026;12;8)+SUN_RISE({jkt});7;FALSE())", -0.833, 0.01),
        ("=SUN_AZIMUTH(51.5;-0.13;DATE(2026;6;21)+SUN_NOON(-0.13;DATE(2026;6;21);1);1)", 180, 0.5),
        ("=CAL_DEKAD(DATE(2026;12;31))", 36, 0),
        ('=CAL_DEKAD(DATE(2026;1;15);"month")', 2, 0),
        ("=MET_ES(24.5)", 3.075, 0.0005),                                                    # example 3
        ("=MET_EA(25;54)", 3.168 * 0.54, 0.001),
        ("=MET_VPD(25;60)", 3.168 * 0.4, 0.001),
        ("=MET_RH(25;MET_DEWPOINT(25;60))", 60, 1e-9),
        ("=MET_DEWPOINT(25;0)", "error", 0),
        ("=MET_PRESSURE(1800)", 81.8, 0.05),                                                 # example 2
        ("=MET_PSYCHRO(MET_PRESSURE(1800))", 0.054, 0.0005),
        ("=MET_WIND2M(3.2;10)", 2.4, 0.05),                                                  # example 14
        ('=MET_WIND_UV(10;90;"u")', -10, 1e-9),
        ('=MET_WIND_SD(-10;0;"direction")', 90, 1e-9),
        ('=MOD(MET_WIND_MEAN(N1:N2;;"direction")+180;360)', 180, 1e-6),                       # 350° and 10°: north
        ('=MET_WIND_MEAN(N1:N2;;"speed")', 0.984807753, 1e-6),
    ]
    for i, (formula, _, _) in enumerate(cases):
        sh.getCellByPosition(1, i).setFormula(formula)
    doc.calculateAll()
    for i, (formula, want, tol) in enumerate(cases):
        cell = sh.getCellByPosition(1, i)
        error = cell.getError()
        if want == "error":
            check(formula, error != 0, f"-> error {error}")
        else:
            check(formula, error == 0 and abs(cell.getValue() - want) <= tol, f"-> {cell.getValue()!r} (error {error})")
    sh.getCellRangeByName("D1:E1").setArrayFormula("MET_WIND_UV(10;90)")
    sh.getCellRangeByName("D3:F3").setArrayFormula("MET_WIND_MEAN(N1:N2)")
    doc.calculateAll()
    uv = [sh.getCellByPosition(c, 0).getValue() for c in (3, 4)]
    check("array MET_WIND_UV -> u, v", abs(uv[0] + 10) < 1e-9 and abs(uv[1]) < 1e-9, f"-> {uv}")
    mean = [sh.getCellByPosition(c, 2).getValue() for c in (3, 4, 5)]
    check("array MET_WIND_MEAN -> direction, speed, steadiness", min(mean[0], 360 - mean[0]) < 1e-6
          and abs(mean[1] - 0.984807753) < 1e-6, f"-> {mean}")


def _column(sh, col, values):
    for i, v in enumerate(values):
        if v is not None:
            sh.getCellByPosition(col, i).setValue(v)


def _same(cell, want, tol=1e-9):
    """A result cell against the Python module's value: None empty, NaN an error."""
    if want is None:
        return cell.getError() == 0 and cell.getString() == ""
    if isinstance(want, float) and math.isnan(want):
        return cell.getError() != 0
    return cell.getError() == 0 and abs(cell.getValue() - want) <= tol


def batch_c_checks(doc):
    """Batch C in a fourth sheet. Expected values come from the extension's own Python modules (tested against scipy
    and the precip-index package in tests/), so this checks that Calc passes ranges and options through intact; plus
    the NEH 630 and TxDOT worked examples, as in tests/test_hydro.py."""
    sys.path.insert(0, str(ROOT / "src" / "pythonpath"))
    import random
    from geofunctions import hydro, indices, stats

    doc.Sheets.insertNewByName("batchc", 3)
    sh = doc.Sheets.getByName("batchc")
    rng = random.Random(3)
    n = 480  # 40 years of months from January 1981, in A (precipitation) and B (dates)
    precip, when = [], []
    for k in range(n):
        y, m = 1981 + k // 12, k % 12 + 1
        mean = 120 + 100 * math.sin((m - 1) / 12 * 2 * math.pi)
        precip.append(0.0 if rng.random() < 0.15 else round(rng.gammavariate(2.0, mean / 2), 1))
        sh.getCellByPosition(1, k).setFormula(f"=DATE({y};{m};15)")
    precip[100] = None
    _column(sh, 0, precip)
    doc.calculateAll()
    when = [sh.getCellByPosition(1, k).getValue() for k in range(n)]

    sh.getCellRangeByName(f"C1:C{n}").setArrayFormula(f"CLIM_SPI(A1:A{n};3;B1:B{n};1991;2020)")
    sh.getCellRangeByName(f"D1:D{n}").setArrayFormula(f'CLIM_ANOM(A1:A{n};B1:B{n};1991;2020;"z")')
    annual = [round(rng.gammavariate(4, 50), 1) for _ in range(30)]       # H1:H30 annual maxima
    sim = [round(a * 0.9 + rng.gauss(0, 15), 1) for a in annual]          # I1:I30 a simulation of them
    days = [0, 0.4, 1.0, 12, 25, 0, 0, 0, 0.9, 3, 3, 3, 0, 21, 0]        # J1:J15 daily rain
    _column(sh, 7, annual)
    _column(sh, 8, sim)
    _column(sh, 9, days)
    sh.getCellRangeByName("K1:M30").setArrayFormula("HYD_PLOTPOS(H1:H30)")
    sh.getCellRangeByName("N1:Q1").setArrayFormula("CLIM_MK(H1:H30)")
    sh.getCellRangeByName("N3:Q3").setArrayFormula('HYD_SECTION("trapezoid";3;1.5;2)')
    doc.calculateAll()

    spi = indices.spi(precip, 3, when, 1991, 2020)
    bad = [k for k in range(n) if not _same(sh.getCellByPosition(2, k), spi[k])]
    check(f"array CLIM_SPI(A1:A{n};3;B1:B{n};1991;2020) like indices.spi", not bad, f"-> rows differing {bad[:5]}")
    anom = indices.anomaly(precip, when, 1991, 2020, "z")
    bad = [k for k in range(n) if not _same(sh.getCellByPosition(3, k), anom[k])]
    check("array CLIM_ANOM z like indices.anomaly", not bad, f"-> rows differing {bad[:5]}")
    pp = stats.plotting_positions(annual)
    bad = [k for k in range(30) for c in range(3) if not _same(sh.getCellByPosition(10 + c, k), pp[k][c])]
    check("array HYD_PLOTPOS(H1:H30) -> p, exceedance, period", not bad, f"-> {bad[:5]}")
    mk = stats.mann_kendall(annual)
    got = [sh.getCellByPosition(13 + c, 0).getValue() for c in range(4)]
    check("array CLIM_MK(H1:H30) -> p, z, s, tau", all(abs(a - b) < 1e-9 for a, b in zip(got, mk)), f"-> {got}")
    sec = hydro.section("trapezoid", 3, 1.5, 2)
    got = [sh.getCellByPosition(13 + c, 2).getValue() for c in range(4)]
    check("array HYD_SECTION trapezoid -> area, perimeter, radius, top", all(abs(a - b) < 1e-9 for a, b in zip(got, sec)),
          f"-> {got}")

    cases = [  # (formula, expected, absolute tolerance)
        ("=CLIM_SPI_CLASS(1.6)", "Very wet", 0),
        ('=CLIM_SPI_CLASS(-2;"number")', -3, 0),
        ('=CLIM_SPI_CLASS(0;"id")', "Mendekati normal", 0),
        ('=CLIM_SEN(H1:H30;;"slope")', stats.sen_slope(annual)[0], 1e-9),
        ('=CLIM_SEN(H1:H30;ROW(H1:H30)+1990;"intercept")', stats.sen_slope(annual, list(range(1991, 2021)))[1], 1e-6),
        ('=CLIM_MK(H1:H30;"p")', stats.mann_kendall(annual)[0], 1e-12),
        ('=CLIM_ETCCDI(J1:J15;"rx5day")', 38.4, 1e-9),
        ('=CLIM_ETCCDI(J1:J15;"cdd")', 4, 0),
        ('=CLIM_ETCCDI(J1:J15;"rnnmm";3)', 6, 0),
        ('=CLIM_ETCCDI(J1:J15;"r95p")', "error", 0),
        ("=HYD_SCS(4.3*25.4;74)/25.4", 1.82, 0.005),                       # NEH 630 example 10-1
        ("=HYD_SCS(5.1*25.4;73)/25.4", 2.36, 0.005),                       # example 10-4
        ("=HYD_SCS(50;101)", "#NUM!", 0),
        ("=HYD_RATIONAL(0.5;100;36)", 5.0, 1e-12),
        ("=HYD_TC(4780*0.3048;50/5280)", 32, 0.5),                         # TxDOT: "about 32 minutes"
        ('=HYD_TC(500*0.3048;0.02;"kerby";0.4)', 25, 0.5),                 # "about 25 minutes"
        ('=HYD_TC(400;0.02;"kerby";0.4)', "#NUM!", 0),                     # beyond the 366 m of the Kerby data
        ('=HYD_TC(200;0.02;"kerby";0.3)', "#NUM!", 0),                     # N between TxDOT table values
        ("=HYD_TC(1200;0.01)", "#NUM!", 0),                                # too short for a 1-mile main channel
        ("=HYD_TC(5000;0.025)", "#NUM!", 0),                               # main-channel slope above 0.02
        ("=HYD_TC(5000;0.001)", 0.0195 * 5000 ** 0.77 * 0.0015 ** -0.385, 1e-9),  # low slope: S + 0.0005
        ("=HYD_IDF(30;1000;10;0.8)", 1000 / 40 ** 0.8, 1e-9),
        ('=HYD_MANNING(0.03;8;8;0.001;"discharge")', 8 * math.sqrt(0.001) / 0.03, 1e-9),
        ('=HYD_SECTION("circle";1.2;0.6;;"area")', math.pi * 1.44 / 8, 1e-9),
        ('=HYD_SECTION("lingkaran";1.2;0.6;;"jari")', 0.3, 1e-9),
        ("=HYD_GUMBEL(H1:H30;100)", stats.gumbel(annual, 100), 1e-9),
        ('=HYD_GUMBEL(H1:H30;100;"mle")', stats.gumbel(annual, 100, "mle"), 1e-6),
        ("=HYD_LP3(H1:H30;100)", stats.lp3(annual, 100), 1e-6),
        ("=HYD_LP3(H1:H30;100;-0.2)", stats.lp3(annual, 100, -0.2), 1e-6),
        ("=HYD_GUMBEL(H1:H30;1)", "error", 0),
        ("=HYD_NSE(H1:H30;I1:I30)", stats.nse(annual, sim), 1e-12),
        ("=HYD_KGE(H1:H30;I1:I30)", stats.kge(annual, sim), 1e-12),
        ("=HYD_PBIAS(H1:H30;I1:I30)", stats.pbias(annual, sim), 1e-9),
        ("=HYD_NSE(H1:H30;I1:I29)", "error", 0),
    ]
    for i, (formula, _, _) in enumerate(cases):
        sh.getCellByPosition(5, i).setFormula(formula)
    doc.calculateAll()
    for i, (formula, want, tol) in enumerate(cases):
        cell = sh.getCellByPosition(5, i)
        error = cell.getError()
        if want == "error":
            check(formula, error != 0, f"-> error {error}")
        elif want == "#NUM!":  # outside the method's valid range: Calc's error 503, shown as #NUM!
            check(formula, error == 503, f"-> error {error}")
        elif isinstance(want, str):
            check(formula, error == 0 and cell.getString() == want, f"-> {cell.getString()!r} (error {error})")
        else:
            check(formula, error == 0 and abs(cell.getValue() - want) <= tol, f"-> {cell.getValue()!r} (error {error})")


def batch_d_checks(doc):
    """Batch D in a fifth sheet. Expected values come from the extension's modules (tested against PROJ and shapely
    in tests/test_places.py), GEO_UTM for GEO_TM with UTM's parameters, and the published examples of the
    OpenStreetMap wiki (tiles) and the PostGIS documentation (geohash)."""
    sys.path.insert(0, str(ROOT / "src" / "pythonpath"))
    from geofunctions import formats, geodesy, magnetic, places

    doc.Sheets.insertNewByName("batchd", 4)
    sh = doc.Sheets.getByName("batchd")
    lats, lons = [-6.2, -7.25, -8.65, -0.9, 3.6], [106.8, 112.75, 115.2, 100.35, 98.67]  # A1:B5
    klat, klon, kw = [-6.2, -7.25, -8.65, -0.9], [106.8, 112.75, 115.2, 100.35], [10, 3, 4, 1]  # K1:M4
    for col, vals in enumerate((lats, lons)):
        _column(sh, col, vals)
    for col, vals in zip((10, 11, 12), (klat, klon, kw)):
        _column(sh, col, vals)
    sh.getCellRangeByName("C1:D5").setArrayFormula("GEO_TM(A1:A5;B1:B5;111;0.9996;500000;10000000)")
    sh.getCellRangeByName("E1:G5").setArrayFormula("GEO_ECEF(A1:A5;B1:B5;100)")
    sh.getCellRangeByName("H1:I5").setArrayFormula("GEO_NEAREST(A1:A5;B1:B5;K1:K4;L1:L4)")
    sh.getCellRangeByName("N1:O1").setArrayFormula("GEO_CENTROID(K1:K4;L1:L4)")
    doc.calculateAll()

    bad = [(r, c) for r in range(5) for c in range(2)
           if not _same(sh.getCellByPosition(2 + c, r), places.tm(lats[r], lons[r], 111, 0.9996, 500000, 1e7)[c], 1e-6)]
    check("array GEO_TM(A1:A5;B1:B5;111;0.9996;500000;10000000) -> easting, northing", not bad, f"-> {bad}")
    bad = [(r, c) for r in range(5) for c in range(3)
           if not _same(sh.getCellByPosition(4 + c, r), places.ecef(lats[r], lons[r], 100)[c], 1e-6)]
    check("array GEO_ECEF(A1:A5;B1:B5;100) -> x, y, z", not bad, f"-> {bad}")
    pts = places.points(klat, klon)
    bad = [(r, c) for r in range(5) for c in range(2)
           if not _same(sh.getCellByPosition(7 + c, r), places.nearest(lats[r], lons[r], pts)[c], 1e-6)]
    check("array GEO_NEAREST(A1:A5;B1:B5;K1:K4;L1:L4) -> position, distance", not bad, f"-> {bad}")
    want = places.centroid(klat, klon)
    bad = [c for c in range(2) if not _same(sh.getCellByPosition(13 + c, 0), want[c], 1e-9)]
    check("array GEO_CENTROID(K1:K4;L1:L4) -> lat, lon", not bad, f"-> {bad}")

    utm = geodesy.utm(-6.2, 106.8, 49)
    e, n = places.tm(-6.2, 106.8, 111, 0.9996, 500000, 1e7)
    wkt = formats.wkt(klat, klon, "polygon")
    cases = [  # (formula, expected, absolute tolerance)
        ('=GEO_TM(-6.2;106.8;111;0.9996;500000;10000000;;"easting")', utm[2], 1e-6),    # UTM zone 49 is a TM grid
        ('=GEO_TM(-6.2;106.8;111;0.9996;500000;10000000;;"northing")', utm[3], 1e-6),
        ('=GEO_UTM(-6.2;106.8;"easting";49)-GEO_TM(-6.2;106.8;111;0.9996;500000;10000000;;"e")', 0, 1e-6),
        (f'=GEO_FROM_TM({e!r};{n!r};111;0.9996;500000;10000000;;"lat")', -6.2, 1e-10),
        (f'=GEO_FROM_TM({e!r};{n!r};111;0.9996;500000;10000000;;"lon")', 106.8, 1e-10),
        ("=GEO_TM(0;70;0)", "error", 0),                                                # beyond 60 degrees
        ('=GEO_FROM_ECEF(E1;F1;G1;"height")', 100, 1e-6),
        ('=GEO_FROM_ECEF(E1;F1;G1;"lat")', -6.2, 1e-10),
        ('=GEO_ALONG(0;0;0;10;;"lon")', 5, 1e-9),
        ('=GEO_ALONG(0;0;0;10;0;"lon")', 0, 1e-9),                                      # a fraction of 0 is kept
        ('=GEO_ALONG(-6.2;106.8;-8.65;115.2;0.25;"lat")', places.along(-6.2, 106.8, -8.65, 115.2, 0.25)[0], 1e-9),
        ("=GEO_XTRACK(0.5;1;0;0;0;2)", places.cross_track(0.5, 1, 0, 0, 0, 2), 1e-6),   # north of eastward: left
        ("=GEO_XTRACK(-0.5;1;0;0;0;2)", places.cross_track(-0.5, 1, 0, 0, 0, 2), 1e-6),
        ("=GEO_XTRACK(0.1;3;0;0;0;2)", places.cross_track(0.1, 3, 0, 0, 0, 2), 1e-6),
        ("=GEO_XTRACK(0.1;3;0;0;0;2;FALSE())", places.cross_track(0.1, 3, 0, 0, 0, 2, False), 1e-6),
        ('=GEO_NEAREST(-8.5;115.3;K1:K4;L1:L4;"position")', 3, 0),
        ('=GEO_CENTROID(K1:K4;L1:L4;M1:M4;"lon")', places.centroid(klat, klon, kw)[1], 1e-9),
        ("=GEO_IN_BBOX(-17;179.5;-20;175;-15;-178)", 1, 0),                             # a box across 180 degrees
        ("=GEO_IN_BBOX(-17;170;-20;175;-15;-178)", 0, 0),
        ("=GEO_IN_BBOX(0;10;-90;-180;90;180)", 1, 0),
        ('=GEO_TILE(35.6590699;139.7006793;18;"x")', 232798, 0),                        # OSM wiki: Hachiko
        ('=GEO_TILE(35.6590699;139.7006793;18;"y")', 103246, 0),
        ('=GEO_TILE(86;0;5;"x")', "#NUM!", 0),
        ('=GEO_FROM_TILE(232798.5;103246.5;18;"lat")', formats.from_tile(232798.5, 103246.5, 18)[0], 1e-9),
        ("=GEO_GEOHASH(48;-126;20)", "c0w3hf1s70w3hf1s70w3", 0),                       # PostGIS ST_GeoHash
        ("=GEO_GEOHASH(48;-126;5)", "c0w3h", 0),
        ('=GEO_FROM_GEOHASH("9qqj7nmxncgyy4d0dbxqz0";"lat")', 36.114646, 1e-6),        # PostGIS ST_Box2dFromGeoHash
        ('=GEO_FROM_GEOHASH("9qqj7nmxncgyy4d0dbxqz0";"lon")', -115.172816, 1e-6),
        ('=GEO_FROM_GEOHASH("c0w3a";"lat")', "error", 0),
        ('=GEO_WKT(K1:K4;L1:L4;"polygon")', wkt, 0),
        ("=GEO_GEOJSON(K1;L1)", '{"type":"Point","coordinates":[106.8,-6.2]}', 0),
        ('=GEO_GEOJSON(K1:K4;L1:L4;"line";1)', formats.geojson(klat, klon, "line", 1), 0),
        ('=GEO_WKT(K1:K4;L1:L4;"circle")', "error", 0),
        ("=GEO_MAGDEC(0;21;2025;18000)", magnetic.element(0, 21, 2025, 18000), 1e-9),       # NOAA test value 1.29
        ('=GEO_MAGDEC(0;21;2025;18000;"y")', 659.800118, 1e-5),                            # NOAA test value
        ('=GEO_MAGDEC(-6.2;106.8;DATE(2026;12;8))', magnetic.element(-6.2, 106.8, "2026-12-08"), 1e-9),
        ('=GEO_MAGDEC(A1;B1;2027.5;;"change")', magnetic.element(-6.2, 106.8, 2027.5, None, "change"), 1e-9),
        ('=GEO_MAGDEC(-6.2;106.8;DATE(2030;1;1))', "#NUM!", 0),                            # past WMM2025
        ('=GEO_MAGDEC(-6.2;106.8;2026;;"grid")', "error", 0),
        ("=GEO_MAGDEC(86;140;2026)", "#NUM!", 0),                                         # blackout zone, H < 2000 nT
        ('=GEO_MAGDEC(86;140;2026;;"zone")', "blackout", 0),
        ('=GEO_MAGDEC(80;-96;2026;;"zone")', "caution", 0),
        ('=GEO_MAGDEC(-6.2;106.8;2026;;"zona")', "ok", 0),
        ('=GEO_MAGDEC(-6.2;106.8;2026;;"error")', magnetic.element(-6.2, 106.8, 2026, None, "error"), 1e-12),
        ('=GEO_MAGDEC(86;140;2026;;"h")', magnetic.element(86, 140, 2026, None, "h"), 1e-9),  # the field is given
        ("=GEO_MAGDEC(-6.2;106.8;2026;850001)", "#NUM!", 0),                              # above 850 km
    ]
    for i, (formula, _, _) in enumerate(cases):
        sh.getCellByPosition(20, i).setFormula(formula)
    doc.calculateAll()
    for i, (formula, want, tol) in enumerate(cases):
        cell = sh.getCellByPosition(20, i)
        error = cell.getError()
        if want == "error":
            check(formula, error != 0, f"-> error {error}")
        elif want == "#NUM!":
            check(formula, error == 503, f"-> error {error}")
        elif isinstance(want, str):
            check(formula, error == 0 and cell.getString() == want, f"-> {cell.getString()!r} (error {error})")
        else:
            check(formula, error == 0 and abs(cell.getValue() - want) <= tol, f"-> {cell.getValue()!r} (error {error})")


def main():
    oxt = max((ROOT / "dist").glob("geo-functions-*.oxt"), key=lambda p: p.stat().st_mtime)
    exe = Path(sys.executable).with_name("soffice.exe")
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHON", "UNO_", "URE_"))}
    env.update(SAL_DISABLE_PRINTERLIST="1", SAL_DISABLE_DEFAULTPRINTER="1")
    pipe = f"geofunctions{os.getpid()}"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        user = Path(tmp) / "user"
        user.mkdir()
        (user / "registrymodifications.xcu").write_text(SETTINGS.format(UI.format(LANGUAGE) if LANGUAGE else ""), "utf8")
        profile = f"-env:UserInstallation={Path(tmp).as_uri()}"
        r = subprocess.run([str(exe.with_name("unopkg.com")), "add", "--suppress-license", profile, str(oxt)],
                           env=env, capture_output=True, text=True, timeout=180)
        check(f"unopkg add {oxt.name}", r.returncode == 0, (r.stdout + r.stderr).strip())
        proc = subprocess.Popen([str(exe), profile, "--norestore", "--nologo", "--headless", f"--accept=pipe,name={pipe};urp;"], env=env)
        try:
            local = uno.getComponentContext()
            res = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
            for _ in range(60):
                try:
                    ctx = res.resolve(f"uno:pipe,name={pipe};urp;StarOffice.ComponentContext")
                    break
                except Exception:
                    time.sleep(1)
            else:
                raise RuntimeError("LibreOffice did not start")
            run(ctx, ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx))
        finally:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    print(f"{fails} failures")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
