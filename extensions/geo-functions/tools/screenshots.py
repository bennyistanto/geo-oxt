"""The pictures in examples/screenshots/, made by the built extension in a real LibreOffice.

    "C:/Program Files/LibreOffice/program/python.exe" -X utf8 -B tools/screenshots.py

It installs the newest dist/geo-functions-*.oxt in a private profile with updates off, and opens the windows on an
invisible desktop (Windows only), so the screen and mouse stay free. Pictures are LibreOffice's own picture of its
windows, so they take the colours of the Windows theme. English only: an Indonesian picture needs the Indonesian
language pack, which is not installed here.
"""
import math
import os
import random
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import uno
from com.sun.star.beans import PropertyValue

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from hidden_desktop import HiddenDesktop  # noqa: E402

OUT = ROOT / "examples" / "screenshots"
SETTINGS = """<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry">
<item oor:path="/org.openoffice.Office.Update/Update"><prop oor:name="Enabled" oor:op="fuse"><value>false</value></prop></item>
</oor:items>
"""
ESC = 0x1B
# Six places on four continents, typed in different ways: GEO_PARSE reads them all. Rounded city coordinates.
PLACES = [("Jakarta", "6°12'30\"S 106°49'E", 7), ("Nairobi", "1°17'S 36°49'E", 3),
          ("Lima", "12°2.6'S 77°2.5'W", -5), ("Reykjavik", "64.1466, -21.9426", 0),
          ("Tokyo", "35°41'N 139°41'E", 9), ("Sydney", "33 52 S 151 12 E", 11)]


def props(**kw):
    out = []
    for k, v in kw.items():
        p = PropertyValue()
        p.Name, p.Value = k, v
        out.append(p)
    return tuple(out)


def main():
    oxt = max((ROOT / "dist").glob("geo-functions-*.oxt"), key=lambda p: p.stat().st_mtime)
    OUT.mkdir(parents=True, exist_ok=True)
    screen = HiddenDesktop()
    exe = Path(sys.executable).with_name("soffice.exe")
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHON", "UNO_", "URE_"))}
    env.update(SAL_DISABLE_PRINTERLIST="1", SAL_DISABLE_DEFAULTPRINTER="1")
    pipe = f"geofunctionsshots{os.getpid()}"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        user = Path(tmp) / "user"
        user.mkdir()
        (user / "registrymodifications.xcu").write_text(SETTINGS, encoding="utf8")
        profile = f"-env:UserInstallation={Path(tmp).as_uri()}"
        r = subprocess.run([str(exe.with_name("unopkg.com")), "add", "--suppress-license", profile, str(oxt)], env=env,
                           capture_output=True, text=True, timeout=180)
        if r.returncode:
            raise RuntimeError(f"unopkg failed: {r.stdout} {r.stderr}")
        pid = screen.start([str(exe), profile, "--norestore", "--nologo", f"--accept=pipe,name={pipe};urp;"], env)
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
            shoot(ctx, screen)
        finally:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True)


def shoot(ctx, screen):
    new = ctx.ServiceManager.createInstanceWithContext
    desk = new("com.sun.star.frame.Desktop", ctx)
    helper = new("com.sun.star.frame.DispatchHelper", ctx)

    def save(window, name):
        """A window as PNG, through LibreOffice's graphic provider."""
        size = window.getPosSize()
        dib = window.createBitmap(0, 0, size.Width, size.Height).getDIB().value
        stream = ctx.ServiceManager.createInstanceWithArgumentsAndContext(
            "com.sun.star.io.SequenceInputStream", (uno.ByteSequence(dib),), ctx)
        provider = new("com.sun.star.graphic.GraphicProvider", ctx)
        provider.storeGraphic(provider.queryGraphic(props(InputStream=stream)),
                              props(URL=(OUT / name).as_uri(), MimeType="image/png"))
        print("picture", name, size.Width, size.Height, flush=True)

    def open_calc(width=1500, height=780):
        doc = desk.loadComponentFromURL("private:factory/scalc", "_blank", 0, ())
        time.sleep(2)
        frame = doc.CurrentController.Frame
        frame.ContainerWindow.setPosSize(0, 0, width, height, 15)
        time.sleep(1)
        return doc

    def fmt(doc, code):
        formats, locale = doc.NumberFormats, uno.createUnoStruct("com.sun.star.lang.Locale", "en", "US", "")
        key = formats.queryKey(code, locale, False)
        return key if key != -1 else formats.addNew(code, locale)

    def column_widths(sheet, widths):
        for i, w in enumerate(widths):
            sheet.Columns.getByIndex(i).Width = w

    def bold(sheet, ref):
        sheet.getCellRangeByName(ref).CharWeight = 150.0

    # 1. Places around the world -------------------------------------------------------------------------------------
    doc = open_calc(1160, 430)
    sh = doc.Sheets.getByIndex(0)
    sh.Name = "Places"
    sh.getCellRangeByName("A1").String = "Date"
    sh.getCellRangeByName("B1").Formula = "=DATE(2026;12;21)"
    sh.getCellRangeByName("B1").NumberFormat = fmt(doc, "YYYY-MM-DD")
    heads = ["Place", "Coordinates as typed", "Latitude", "Longitude", "km from Jakarta", "Bearing", "UTM zone",
             "Time zone", "Sunrise", "Declination", "Geohash"]
    for c, h in enumerate(heads):
        sh.getCellByPosition(c, 2).String = h
    bold(sh, "A1:K3")
    for i, (name, text, tz) in enumerate(PLACES):
        n = 4 + i
        sh.getCellByPosition(0, n - 1).String = name
        sh.getCellByPosition(1, n - 1).String = text
        sh.getCellByPosition(7, n - 1).Value = tz
        for col, formula in zip("CDEFGIJK", [
                f'=GEO_PARSE(B{n};"lat")', f'=GEO_PARSE(B{n};"lon")', f"=GEO_DIST($C$4;$D$4;C{n};D{n})/1000",
                f"=GEO_BEARING($C$4;$D$4;C{n};D{n})", f'=GEO_UTM(C{n};D{n};"zone")&GEO_UTM(C{n};D{n};"hemisphere")',
                f"=SUN_RISE(C{n};D{n};$B$1;H{n})", f"=GEO_MAGDEC(C{n};D{n};$B$1)", f"=GEO_GEOHASH(C{n};D{n};7)"]):
            if n == 4 and col in "EF":  # Jakarta itself: no distance or bearing to measure
                continue
            sh.getCellRangeByName(f"{col}{n}").Formula = formula
    sh.getCellRangeByName("C4:D9").NumberFormat = fmt(doc, "0.0000")
    sh.getCellRangeByName("E4:E9").NumberFormat = fmt(doc, "#,##0")
    sh.getCellRangeByName("F4:F9").NumberFormat = fmt(doc, '0"°"')
    sh.getCellRangeByName("I4:I9").NumberFormat = fmt(doc, "HH:MM")
    sh.getCellRangeByName("J4:J9").NumberFormat = fmt(doc, '0.0"°"')
    column_widths(sh, [2300, 4600, 2300, 2300, 2900, 2000, 2200, 2100, 1900, 2400, 2300])
    sh.getCellRangeByName("A11").String = ("Distances and bearings on the WGS84 ellipsoid; sunrise in each place's "
                                           "time zone; declination by the World Magnetic Model WMM2025.")
    sh.getCellRangeByName("A11").CharPosture = uno.Enum("com.sun.star.awt.FontSlant", "ITALIC")
    doc.calculateAll()
    ctrl = doc.CurrentController
    ctrl.select(sh.getCellRangeByName("E5"))
    time.sleep(1.5)
    save(ctrl.Frame.ContainerWindow, "places.png")

    # 2. Function Wizard on a GEO_MAGDEC formula --------------------------------------------------------------------
    ctrl.select(sh.getCellRangeByName("J5"))
    time.sleep(0.5)
    before = set(screen.windows())
    threading.Thread(target=helper.executeDispatch, args=(ctrl.Frame, ".uno:FunctionDialog", "", 0, ()),
                     daemon=True).start()
    wizard = None
    for _ in range(40):
        time.sleep(0.25)
        fresh = {h: t for h, t in screen.windows().items() if h not in before and t}
        if fresh:
            wizard = next(iter(fresh))
            break
    if wizard:
        time.sleep(2)
        save(new("com.sun.star.awt.Toolkit", ctx).getTopWindow(0), "function_wizard.png")
        screen.key(wizard, ESC)
        time.sleep(1)
    else:
        print("no Function Wizard window:", sorted(screen.windows().values()), flush=True)

    # 3. Drought: SPI-3 of 35 years of synthetic monthly rainfall --------------------------------------------------
    doc2 = open_calc(1300, 640)
    sh = doc2.Sheets.getByIndex(0)
    sh.Name = "Drought"
    for c, h in enumerate(["Month", "Rain (mm)", "SPI-3", "Class"]):
        sh.getCellByPosition(c, 0).String = h
    bold(sh, "A1:D1")
    rng = random.Random(7)
    n = 420                                                       # January 1991 to December 2025
    data = []
    for k in range(n):
        m = k % 12
        mean = 190 + 150 * math.cos(m / 12 * 2 * math.pi)        # a wet season around January
        dry = 0.45 if 2012 <= 1991 + k // 12 <= 2014 else 1.0    # a dry spell, so the index has something to show
        data.append((round(rng.gammavariate(2.2, mean * dry / 2.2), 1),))
    sh.getCellRangeByName(f"B2:B{n + 1}").setDataArray(tuple(data))
    sh.getCellRangeByName("A2").Formula = "=DATE(1991;1;1)"
    sh.getCellRangeByName(f"A3:A{n + 1}").setFormulaArray(
        tuple((f"=EDATE(A{r - 1};1)",) for r in range(3, n + 2)))
    sh.getCellRangeByName(f"A2:A{n + 1}").NumberFormat = fmt(doc2, "YYYY-MM")
    sh.getCellRangeByName(f"C2:C{n + 1}").setArrayFormula(f"CLIM_SPI(B2:B{n + 1};3;A2:A{n + 1};1991;2020)")
    sh.getCellRangeByName(f"C2:C{n + 1}").NumberFormat = fmt(doc2, "0.00")
    sh.getCellRangeByName(f"D2:D{n + 1}").setArrayFormula(f"CLIM_SPI_CLASS(C2:C{n + 1})")
    sh.getCellRangeByName("F1").String = ("Example rainfall: synthetic, generated for this picture (dry 2012 to 2014). "
                                          "Base period 1991-2020.")
    sh.getCellRangeByName("F1").CharPosture = uno.Enum("com.sun.star.awt.FontSlant", "ITALIC")
    column_widths(sh, [2200, 2200, 2000, 3600])
    doc2.calculateAll()
    ctrl = doc2.CurrentController
    ctrl.freezeAtPosition(0, 1)
    ctrl.select(sh.getCellRangeByName(f"C{2 + 12 * 22}"))       # January 2013, in the dry spell
    time.sleep(1)
    # a column chart of SPI-3 for 2008 to 2017, beside the rows on screen
    row = ctrl.getVisibleRange().StartRow + 2
    top = sh.getCellByPosition(5, row).Position
    rect = uno.createUnoStruct("com.sun.star.awt.Rectangle", top.X, top.Y, 16000, 8500)
    first, last = 2 + 12 * 17, 1 + 12 * 27
    addr = sh.getCellRangeByName(f"C{first}:C{last}").RangeAddress
    sh.Charts.addNewByName("spi", rect, (addr,), False, False)
    chart = sh.Charts.getByName("spi").EmbeddedObject
    chart.HasLegend = False
    chart.HasMainTitle = True
    chart.Title.String = "SPI-3, January 2008 to December 2017"
    chart.Diagram.HasXAxisDescription = False                   # month numbers would sit across the bars
    time.sleep(2)
    save(ctrl.Frame.ContainerWindow, "drought.png")


if __name__ == "__main__":
    main()
