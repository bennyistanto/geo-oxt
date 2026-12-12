"""The pictures in HOWTO.md, HOWTO.id.md and the READMEs, made by the built extension in a real LibreOffice.

    "C:/Program Files/LibreOffice/program/python.exe" -X utf8 -B tools/screenshots.py en
    "C:/Program Files/LibreOffice/program/python.exe" -X utf8 -B tools/screenshots.py id

en writes to examples/screenshots/en/, id to examples/screenshots/id/. Like tests/oxt_check.py it builds the .oxt, installs it in a private profile
with updates off, and opens the windows on an invisible desktop (Windows only), so the screen and mouse stay free.
The language is set with LOCATIONMAPS_LANGUAGE. Dialogs are LibreOffice's own picture of its front window, so they
take the colours of the Windows theme. With en it also writes examples/boundary-dataset/indonesia_adm2.ods, and its picture with the others, for the README.
Do not run it beside oxt_check.py: both use the same invisible desktop.
"""
import os
import sys
import threading
import time
from pathlib import Path

LANG = sys.argv[1] if len(sys.argv) > 1 else "en"
os.environ["LOCATIONMAPS_LANGUAGE"] = LANG
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "tools"), str(ROOT / "src" / "pythonpath")]
from build_oxt import build  # noqa: E402
from hidden_desktop import HiddenDesktop  # noqa: E402
from office import office, props  # noqa: E402
from locationmaps import i18n  # noqa: E402
from locationmaps.i18n import t  # noqa: E402
import uno  # noqa: E402

i18n.use(LANG)
OUT = ROOT / "examples" / "screenshots" / LANG
OUT.mkdir(parents=True, exist_ok=True)
TEXT = {
    "en": {"s": "S", "e": "E", "note": "Source: example markers", "share": "Share of area (%)", "before": "Before the map.",
           "after": "After the map.", "province": "Share of province area (%)"},
    "id": {"s": "LS", "e": "BT", "note": "Sumber: contoh penanda", "share": "Proporsi luas (%)", "before": "Sebelum peta.",
           "after": "Sesudah peta.", "province": "Proporsi luas provinsi (%)"},
}[LANG]
screen = HiddenDesktop()
TAB, ESC, DOWN, SPACE = 0x09, 0x1B, 0x28, 0x20


def keys(hwnd, *codes):
    for c in codes:
        screen.key(hwnd, c)
        time.sleep(0.4)


def window(title):
    return next((h for h, x in screen.windows().items() if x == title), None)


def wait_window(title, present=True):
    for _ in range(40):
        if (window(title) is not None) == present:
            break
        time.sleep(0.25)
    return window(title)


def maps(doc):
    calc = doc.supportsService("com.sun.star.sheet.SpreadsheetDocument")
    pages = [doc.Sheets.getByIndex(i).DrawPage for i in range(doc.Sheets.Count)] if calc else [
        doc.DrawPage if hasattr(doc, "DrawPage") else doc.DrawPages.getByIndex(0)]
    for _ in range(10):  # a map being drawn changes the shapes while they are counted
        try:
            return [p.getByIndex(j) for p in pages for j in range(p.Count)
                    if (p.getByIndex(j).Description or p.getByIndex(j).Name).startswith("LocationMap_")]
        except Exception:
            time.sleep(0.3)
    return []


def number(m):
    tail = (m.Description or m.Name).rsplit("_", 1)[-1]
    return int(tail) if tail.isdigit() else -1


with office(build(), screen) as (ctx, desk):
    new = ctx.ServiceManager.createInstanceWithContext
    insert, settings = new("geooxt.locationmaps.Insert", ctx), new("geooxt.locationmaps.Settings", ctx)
    helper = new("com.sun.star.frame.DispatchHelper", ctx)

    def snapshot(name):
        """The front window as PNG, through LibreOffice's graphic provider."""
        w = new("com.sun.star.awt.Toolkit", ctx).getTopWindow(0)
        size = w.getPosSize()
        dib = w.createBitmap(0, 0, size.Width, size.Height).getDIB().value
        stream = ctx.ServiceManager.createInstanceWithArgumentsAndContext("com.sun.star.io.SequenceInputStream", (uno.ByteSequence(dib),), ctx)
        provider = new("com.sun.star.graphic.GraphicProvider", ctx)
        provider.storeGraphic(provider.queryGraphic(props(InputStream=stream)), props(URL=(OUT / name).as_uri(), MimeType="image/png"))
        print("dialog", name, size.Width, size.Height, flush=True)

    def picture(g, name, width):
        f = new("com.sun.star.drawing.GraphicExportFilter", ctx)
        f.setSourceDocument(g)
        data = uno.Any("[]com.sun.star.beans.PropertyValue", props(PixelWidth=width, PixelHeight=int(width * g.Size.Height / g.Size.Width)))
        f.filter(props(URL=(OUT / name).as_uri(), MediaType="image/png", FilterData=data))
        print("map", name, flush=True)

    def location(doc, text):
        before = max([number(m) for m in maps(doc)] + [0])
        doc.CurrentController.Frame.activate()
        insert.trigger(text)
        for _ in range(10):
            made = sorted((m for m in maps(doc) if number(m) > before), key=number, reverse=True)
            if made:
                return made[0]
            time.sleep(0.5)
        raise RuntimeError(f"no map for {text}")

    def dispatch(doc, service):
        """As a menu entry does it. The command waits for its dialog, so it runs beside the keys that close it."""
        doc.CurrentController.Frame.activate()
        threading.Thread(target=helper.executeDispatch, args=(doc.CurrentController.Frame, f"service:{service}?", "", 0, ()),
                         daemon=True).start()

    def table(doc, header, area=None):
        """A thematic map: its sheet, the rows of units, and the map."""
        doc.CurrentController.Frame.activate()
        start = time.perf_counter()
        insert.trigger(f"iso=idn&level=2&header={header}" + (f"&area={area}" if area else ""))
        took = time.perf_counter() - start
        sheet = doc.CurrentController.ActiveSheet
        rows = [r for r in range(1, 1000) if sheet.getCellByPosition(0, r).String]
        return sheet, rows, maps(doc)[-1], took

    # 1. Location maps in Calc.
    d = desk.loadComponentFromURL("private:factory/scalc", "_blank", 0, ())
    time.sleep(3)
    picture(location(d, "show=admin&iso=idn&level=2&code=ID3404&around=3"), "location_admin.png", 1400)
    picture(location(d, f"show=point&lat=6 12 {TEXT['s']}&lon=106 49 {TEXT['e']}&around=25&point_label=Jakarta"), "location_point.png", 1400)
    picture(location(d, "show=point&lat=-6.2&lon=106.8167&around=1000&point_label=Jakarta&marker_symbol=star"
                        "&markers=-6.9175,107.6191,Bandung|-6.9667,110.4167,Semarang|-5.45,105.2667,Bandar Lampung"
                        f"&note={TEXT['note']}"), "location_markers.png", 1200)
    picture(location(d, "show=box&box=114.4,-8.9,115.75,-8.05&around=2&title=Bali"), "location_box.png", 1400)

    # 2. Jawa Barat with names and values: each unit's share of the province's area, from the table's area column.
    tdoc = desk.loadComponentFromURL("private:factory/scalc", "_blank", 0, ())
    time.sleep(2)
    sheet, rows, jabar, took = table(tdoc, TEXT["share"], "ID32")
    areas = [sheet.getCellByPosition(3, r).Value for r in rows]
    sheet.getCellRangeByPosition(4, rows[0], 4, rows[-1]).setDataArray(tuple((round(a / sum(areas) * 100, 1),) for a in areas))
    time.sleep(1)
    tdoc.CurrentController.Frame.activate()
    settings.trigger("labels=both&label_size=7")
    time.sleep(1)
    jabar = maps(tdoc)[-1]  # new settings redraw the map as a new group
    shapes = [jabar.getByIndex(i) for i in range(jabar.Count)]
    shown = [s for s in shapes if (s.Description or "").startswith("text:") and s.Visible and s.String.strip()]
    print(f"Jawa Barat: {len(rows)} units, {len(shown)} labelled at 7 pt", flush=True)
    picture(jabar, "labels.png", 1600)

    # 3. The dialogs, opened as the menu opens them.
    dispatch(tdoc, "geooxt.locationmaps.Settings")
    h = wait_window(t("location.title.settings"))
    if h:
        time.sleep(1.5)
        snapshot("settings.png")
        keys(h, ESC)
        wait_window(t("location.title.settings"), present=False)
    else:
        print("no settings window:", sorted(screen.windows().values()), flush=True)
    dispatch(d, "geooxt.locationmaps.Insert")
    h = wait_window(t("chooser.title"))
    if h:
        time.sleep(1)
        snapshot("chooser.png")
        keys(h, SPACE)  # the first button: an admin area
        h = wait_window(t("location.title.insert"))
        if h:
            time.sleep(1.5)
            snapshot("location_dialog.png")
            keys(h, ESC)
            wait_window(t("location.title.insert"), present=False)
    else:
        print("no first window:", sorted(screen.windows().values()), flush=True)
    dispatch(d, "geooxt.locationmaps.Insert")
    h = wait_window(t("chooser.title"))
    if h:
        time.sleep(1)
        keys(h, TAB, TAB, TAB, SPACE)  # the fourth button: a thematic map
        h = wait_window(t("thematic.title"))
        if h:
            time.sleep(1)
            keys(h, TAB, DOWN, TAB, DOWN)  # admin 2, then the first area
            time.sleep(1)
            snapshot("dialog.png")
            keys(h, ESC)
            wait_window(t("thematic.title"), present=False)

    # 4. The README's example file: every kabupaten and kota by its share of its province's area, as formulas.
    if LANG == "en":
        x = desk.loadComponentFromURL("private:factory/scalc", "_blank", 0, ())
        time.sleep(2)
        sheet, rows, whole, took = table(x, TEXT["province"])
        last = rows[-1] + 1
        for r in rows:
            if sheet.getCellByPosition(2, r).String != "Kalimantan Timur":  # left empty, to show hatching
                sheet.getCellByPosition(4, r).Formula = f"=ROUND(D{r + 1}/SUMIF($C$2:$C${last};C{r + 1};$D$2:$D${last})*100;1)"
        time.sleep(2)
        print(f"Indonesia adm2: {len(rows)} units, thematic insert {took:.1f} s", flush=True)
        picture(maps(x)[-1], "indonesia_adm2.png", 1600)
        x.storeToURL((ROOT / "examples" / "boundary-dataset" / "indonesia_adm2.ods").as_uri(), props(FilterName="calc8"))

    # 5. A location map in a Writer page. Writer documents stay open: closing one after scripts has crashed LibreOffice.
    w = desk.loadComponentFromURL("private:factory/swriter", "_blank", 0, ())
    time.sleep(2)
    text = w.Text
    text.insertString(text.End, TEXT["before"], False)
    text.insertControlCharacter(text.End, 0, False)
    w.CurrentController.ViewCursor.gotoEnd(False)
    location(w, "show=admin&iso=idn&level=2&code=ID3404&around=3")
    text.insertControlCharacter(text.End, 0, False)
    text.insertString(text.End, TEXT["after"], False)
    time.sleep(1)
    w.storeToURL((OUT / "location_writer.png").as_uri(), props(FilterName="writer_png_Export"))
    print("page location_writer.png", flush=True)

    # 6. A location map on an Impress slide. Needs LibreOffice 26.8.3 or later.
    slides = desk.loadComponentFromURL("private:factory/simpress", "_blank", 0, ())
    time.sleep(2)
    slides.DrawPages.getByIndex(0).Layout = 20  # a blank slide
    location(slides, "show=admin&iso=idn&level=2&code=ID3404&around=3")
    time.sleep(1)
    slides.storeToURL((OUT / "location_impress.png").as_uri(), props(FilterName="impress_png_Export"))
    print("slide location_impress.png", flush=True)
print("done", flush=True)
