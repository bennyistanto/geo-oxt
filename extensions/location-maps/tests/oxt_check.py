"""Install the built extension into a private LibreOffice profile and use it like a person would.

    "C:/Program Files/LibreOffice/program/python.exe" oxt_check.py OUT_DIR

Nothing from locationmaps is imported here, so every repaint is done by the installed extension. Windows only: the menu
and the dialog are operated with mouse and keyboard, in real windows on an invisible desktop.
"""
import shutil
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "tools")]
from build_oxt import build  # noqa: E402
from hidden_desktop import HiddenDesktop  # noqa: E402
from office import office, props, saved_colours  # noqa: E402
import uno  # noqa: E402
from com.sun.star.awt import Point, Size  # noqa: E402

out = Path(sys.argv[1]).resolve()
shutil.rmtree(out, ignore_errors=True)
out.mkdir(parents=True)
fails, BLANK = 0, ("HATCH", 0xFFFFFF)


def check(label, ok, extra=""):
    global fails
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {label} {extra}", flush=True)


def save(doc, name):
    doc.storeToURL((out / name).as_uri(), props(FilterName="calc8"))
    return {k: v for k, v in saved_colours(out / name).items() if k.startswith("ZM")}


def parts(doc, name="LocationMap_1"):
    """{key: shape} of a map, and the map itself. Reads over the connection can come back empty for a moment, so look again."""
    for attempt in range(6):
        try:
            g = next(m for m in maps(doc) if m.Description == name or (not m.Description and m.Name == name))
            return {(s.Description or s.Name): s for s in (g.getByIndex(i) for i in range(g.Count))}, g
        except Exception:
            if attempt == 5:
                raise
            time.sleep(0.5)


def legend(doc, name="LocationMap_1"):
    shapes, _ = parts(doc, name)
    return [shapes[f"label:{i}"].String for i in range(len(shapes)) if f"label:{i}" in shapes and shapes[f"label:{i}"].Visible]


def maps(doc):
    calc = doc.supportsService("com.sun.star.sheet.SpreadsheetDocument")
    pages = [doc.Sheets.getByIndex(i).DrawPage for i in range(doc.Sheets.Count)] if calc else [doc.DrawPage]
    for attempt in range(10):  # a map being drawn from a dialog changes the shapes while we count them
        try:
            return [p.getByIndex(j) for p in pages for j in range(p.Count)
                    if (p.getByIndex(j).Description or p.getByIndex(j).Name).startswith("LocationMap_")]
        except Exception:
            time.sleep(0.3)
    return []


def snapshot(ctx, name):
    """Save LibreOffice's own picture of its front window."""
    window = ctx.ServiceManager.createInstanceWithContext("com.sun.star.awt.Toolkit", ctx).getTopWindow(0)
    size = window.getPosSize()
    (out / name).write_bytes(window.createBitmap(0, 0, size.Width, size.Height).getDIB().value)


def keys(hwnd, *codes):
    for c in codes:
        screen.key(hwnd, c)
        time.sleep(0.4)


TAB, ENTER, ESC, UP, DOWN, SPACE = 0x09, 0x0D, 0x1B, 0x26, 0x28, 0x20
screen = HiddenDesktop()


with office(build(), screen) as (ctx, desk):
    new = ctx.ServiceManager.createInstanceWithContext
    doc = desk.loadComponentFromURL("private:factory/scalc", "_blank", 0, ())
    command = new("geooxt.locationmaps.Insert", ctx)
    check("the command is registered", command is not None)

    # 1. Insert one province without the dialog. Commands work on the active window, as when a person clicks.
    doc.CurrentController.Frame.activate()
    command.trigger("iso=zmb&level=2&area=ZM105&header=Cases")
    names = doc.Sheets.ElementNames
    check("a sheet is added for the chosen province", "Lusaka adm2" in names, str(names))
    sheet = doc.Sheets.getByName("Lusaka adm2")
    n = len([1 for r in range(1, 50) if sheet.getCellByPosition(0, r).String])
    check("the new sheet is in front", doc.CurrentController.ActiveSheet.Name == "Lusaka adm2", f"{n} districts")
    first = save(doc, "a.ods")
    check("it starts as no data", len(first) == n and set(first.values()) == {BLANK})
    sheet.getCellRangeByPosition(4, 1, 4, n).setDataArray(tuple((float(i),) for i in range(n)))
    second = save(doc, "b.ods")
    check("filling the table colours the map", BLANK not in second.values() and len(set(second.values())) > 2, f"{len(set(second.values()))} colours")

    # 2. Undo and redo a whole insertion.
    command.trigger("iso=zmb&level=1")
    check("a second map gets its own sheet", "Zambia adm1" in doc.Sheets.ElementNames and len(maps(doc)) == 2)
    undo = doc.UndoManager
    check("inserting is one undo step", undo.getCurrentUndoActionTitle() == "Insert location map", undo.getCurrentUndoActionTitle())
    undo.undo()
    check("undo removes the sheet", "Zambia adm1" not in doc.Sheets.ElementNames and len(maps(doc)) == 1)
    undo.redo()
    again = doc.Sheets.getByName("Zambia adm1")
    again.getCellRangeByPosition(3, 1, 3, 10).setDataArray(tuple((float(i),) for i in range(10)))
    key = {g.Description: g for g in (maps(doc)[1].getByIndex(i) for i in range(maps(doc)[1].Count))}
    time.sleep(0.5)
    check("redo brings the map back, and it still follows the table",
          str(key["ZM101"].FillStyle.value) == "SOLID" and key["title"].String == "Value" and key["label:0"].String != "-", key["label:0"].String)
    while "Zambia adm1" in doc.Sheets.ElementNames:
        undo.undo()
    sheet.getCellByPosition(4, 1).Value = 500
    third = save(doc, "c.ods")
    check("the first map still works after that undo", third != second)

    # 3. Delete a map, then keep using the table.
    g = maps(doc)[0]
    sheet.DrawPage.remove(g)
    sheet.getCellByPosition(4, 2).Value = 900
    check("editing after deleting the map does no harm", sheet.getCellByPosition(4, 2).Value == 900 and not maps(doc))

    # 4. Open a saved file: the extension must reconnect by itself.
    f = out / "example.ods"
    shutil.copy(ROOT / "tests" / "data" / "made_with_0.1.0.ods", f)
    d2 = desk.loadComponentFromURL(f.as_uri(), "_blank", 0, ())
    time.sleep(1)
    check("opening does not mark the file as changed", not d2.isModified())
    s2 = d2.Sheets.getByIndex(0)
    code = s2.getCellByPosition(0, 1).String
    before = save(d2, "d.ods")
    s2.getCellByPosition(4, 1).Value = 99
    after = save(d2, "e.ods")
    check("editing a reopened file recolours it", before[code] != after[code], f"{code} {before[code]} -> {after[code]}")

    # The same for an XLSX file.
    d2.storeToURL((out / "example.xlsx").as_uri(), props(FilterName="Calc MS Excel 2007 XML"))
    d4 = desk.loadComponentFromURL((out / "example.xlsx").as_uri(), "_blank", 0, ())
    time.sleep(1)
    before = save(d4, "f.ods")
    d4.Sheets.getByIndex(0).getCellByPosition(4, 1).Value = 0
    check("a map in an XLSX file keeps its colours and recolours", before == after and save(d4, "g.ods")[code] != before[code])

    # 5. Settings, as a macro would change them. First on the map made with version 0.1.0.
    settings = new("geooxt.locationmaps.Settings", ctx)

    def restyle(d, text):
        d.CurrentController.Frame.activate()
        settings.trigger(text)
        time.sleep(0.5)

    old_shapes, old = parts(d2)
    place = (old.Position.X, old.Position.Y)
    restyle(d2, "classes=7&palette=YlOrRd")
    now, g = parts(d2)
    check("a 0.1.0 map accepts settings and gets a background", "background:0" not in old_shapes and "background:0" in now and len(legend(d2)) == 8, str(legend(d2)))
    check("it stays where it was", abs(g.Position.X - place[0]) < 5 and abs(g.Position.Y - place[1]) < 5)
    yellow = save(d2, "h.ods")
    check("with the colours of the new palette", {c for f, c in yellow.values() if f == "SOLID"} == {0xFFFFB2, 0xFED976, 0xFEB24C, 0xFD8D3C, 0xFC4E2A, 0xE31A1C, 0xB10026})

    d5 = desk.loadComponentFromURL("private:factory/scalc", "_blank", 0, ())
    d5.CurrentController.Frame.activate()
    command.trigger("iso=zmb&level=1&header=Phase")
    t = d5.Sheets.getByName("Zambia adm1")
    cells = t.getCellRangeByPosition(3, 1, 3, 10)
    cells.setDataArray(tuple((x,) for x in ("Crisis", "Stressed", "Minimal", "Crisis", "n/a", "", "Minimal", "Stressed", "Emergency", "Crisis")))
    restyle(d5, "symbology=unique&scheme=qual&palette=Set2")
    check("text becomes categories", legend(d5) == ["Crisis", "Emergency", "Minimal", "Stressed", "no data"], str(legend(d5)))
    shapes = parts(d5)[0]
    paper = shapes["background:1"]
    check("the legend shrinks to the rows in use", shapes["credit"].Position.Y < shapes["key:12"].Position.Y  # 13 places, 5 used
          and paper.Position.Y + paper.Size.Height < shapes["key:12"].Position.Y + 900, f"credit at {shapes['credit'].Position.Y}")
    cells.setDataArray(tuple((float(x),) for x in (-20, -10, -5, -1, 0, 1, 2, 5, 40, 80)))
    restyle(d5, "symbology=graduated&scheme=div&classes=4&method=equal&middle=0&palette=RdBu")
    check("diverging classes are mirrored around the middle", legend(d5) == ["up to -40", "-40 to 0", "0 to 40", "over 40"], str(legend(d5)))
    restyle(d5, "scheme=seq&method=manual&limits=0;25&palette=Greens&background=none&nodata=grey")
    check("manual limits", legend(d5) == ["up to 0", "0 to 25", "over 25"] and parts(d5)[0]["background:3"].FillStyle.value == "NONE", str(legend(d5)))
    u5 = d5.UndoManager
    check("changing settings is one undo step", u5.getCurrentUndoActionTitle() == "Location map settings", u5.getCurrentUndoActionTitle())
    for _ in range(2):
        u5.undo()
        time.sleep(0.3)
        back = legend(d5)
        u5.redo()
        time.sleep(0.3)
        check("undo and redo switch between both legends", len(back) == 4 and len(legend(d5)) == 3, f"{back} {legend(d5)}")
    cells.getCellByPosition(0, 0).Value = 30
    check("the redone map still follows the table", legend(d5) == ["up to 0", "0 to 25", "over 25"] and parts(d5)[0]["ZM101"].FillColor == 0x31A354)
    u5.undo()
    u5.undo()
    time.sleep(0.3)
    cells.getCellByPosition(0, 0).Value = -70
    check("and so does the undone one", legend(d5)[0] == "up to -40" and parts(d5)[0]["ZM101"].FillColor == 0xCA0020, str(legend(d5)))
    g = parts(d5)[1]
    half = Size(g.Size.Width // 2, g.Size.Height // 2)
    g.setSize(half)
    g.setPosition(Point(9000, 3000))
    restyle(d5, "classes=6&palette=PuOr")
    g = parts(d5)[1]
    check("a map keeps the size and place it was given", abs(g.Size.Width - half.Width) < 30 and abs(g.Position.X - 9000) < 5, f"{g.Size.Width} of {half.Width}")
    t.getCellByPosition(4, 0).String = "Cases 2024"
    t.getCellRangeByPosition(4, 1, 4, 10).setDataArray(tuple((float(x),) for x in (5, 1, 1, 2, 3, 40, 800, 2, 1, 9)))
    restyle(d5, "column=Cases 2024&scheme=seq&method=headtail&palette=Reds")
    shapes = parts(d5)[0]
    check("a column added beside the table can be mapped, here with head/tail breaks",  # one break: the mean 86.4, rounded between 40 and 800
          shapes["title"].String == "Cases 2024" and legend(d5) == ["up to 100", "over 100"], str(legend(d5)))
    t.getCellByPosition(4, 1).Value = 900
    time.sleep(0.3)
    check("and the map follows that column", parts(d5)[0]["ZM101"].FillColor != shapes["ZM102"].FillColor)

    # Dividing by another column, then labels.
    areas = [t.getCellByPosition(2, r).Value for r in range(1, 11)]
    t.getCellRangeByPosition(4, 1, 4, 10).setDataArray(tuple((float(round(a * d)),) for a, d in zip(areas, range(1, 11))))
    restyle(d5, "divide=Area (km²)&per=1&method=equal&classes=3&palette=Reds")
    shapes = parts(d5)[0]
    check("dividing by the area column maps a density", shapes["title"].String == "Cases 2024 per km²"
          and shapes["ZM110"].FillColor == 0xDE2D26 and shapes["ZM101"].FillColor == 0xFEE0D2, f"{shapes['title'].String} {legend(d5)}")
    t.getCellRangeByPosition(4, 1, 5, 10).setDataArray(tuple((10.0 * i, 100000.0) for i in range(1, 11)))
    t.getCellByPosition(5, 0).String = "Population"
    restyle(d5, "divide=Population&per=100000")
    shapes = parts(d5)[0]
    check("dividing by a population column gives a rate per 100,000", shapes["title"].String == "Cases 2024 per 100,000 Population"
          and legend(d5)[0] == "up to 40" and shapes["ZM110"].FillColor == 0xDE2D26, f"{shapes['title'].String} {legend(d5)}")
    t.getCellByPosition(5, 10).Value = 1000000
    time.sleep(0.3)
    check("the map follows the divisor column too", parts(d5)[0]["ZM110"].FillColor == 0xFEE0D2)
    t.getCellByPosition(5, 9).Value = 0
    time.sleep(0.3)
    check("a divisor of 0 is no data", parts(d5)[0]["ZM109"].FillStyle.value == "HATCH")

    def texts():
        return {k.split(":")[2]: (s, int(k.split(":")[1])) for k, s in parts(d5)[0].items() if k.startswith("text:")}

    restyle(d5, "labels=both&label_size=7")
    lab = texts()["ZM101"][0]
    name = t.getCellByPosition(1, 1).String
    check("labels show the name and value of every unit", len(texts()) == 10 and lab.String.splitlines() == [name, "10"]
          and texts()["ZM109"][0].String == t.getCellByPosition(1, 9).String, repr(lab.String))
    check("labels are white on dark colours", texts()["ZM108"][0].CharColor == 0xFFFFFF and texts()["ZM101"][0].CharColor == 0x222222)
    k = next(s for key, s in parts(d5)[0].items() if key.startswith("background:")).Size.Width / 16800
    shown = [c for c, (s, room) in texts().items() if s.Visible]
    check("a label shows only when it fits inside its unit", all(s.Visible == (s.Size.Width <= room * k) for s, room in texts().values()),
          f"{len(shown)} of 10 shown at scale {k:.2f}")
    middle = (lab.Position.X + lab.Size.Width / 2, lab.Position.Y + lab.Size.Height / 2)
    t.getCellByPosition(4, 1).Value = 123456
    time.sleep(0.3)
    lab = texts()["ZM101"][0]
    now = (lab.Position.X + lab.Size.Width / 2, lab.Position.Y + lab.Size.Height / 2)
    check("a label follows its value and stays centred", lab.String.splitlines()[1:] == ["123,456"]
          and abs(now[0] - middle[0]) < 30 and abs(now[1] - middle[1]) < 30, f"{lab.String.splitlines()} {middle} {now}")
    restyle(d5, "label_fit=0")
    check("every label shows when hiding is off", all(s.Visible for s, _ in texts().values()))
    restyle(d5, "symbology=single&colour=FDD0A2")
    shapes = parts(d5)[0]
    check("single symbol fills every unit alike, without a legend",
          {shapes[f"ZM1{i:02}"].FillColor for i in range(1, 11)} == {0xFDD0A2} and not legend(d5), str(legend(d5)))
    restyle(d5, "symbology=graduated&method=quantile&classes=6&palette=PuOr&scheme=div&column=Phase")
    for ext, flt in (("ods", "calc8"), ("xlsx", "Calc MS Excel 2007 XML")):
        f = out / f"styled.{ext}"
        d5.storeToURL(f.as_uri(), props(FilterName=flt))
        d6 = desk.loadComponentFromURL(f.as_uri(), "_blank", 0, ())
        time.sleep(1)
        before = legend(d6)
        d6.Sheets.getByName("Zambia adm1").getCellByPosition(3, 1).Value = -700
        time.sleep(0.5)
        check(f"the settings survive in {ext}", before == legend(d5) and parts(d6)[0]["ZM101"].FillColor == 0xB35806, str(before))
        labels = [s for key, s in parts(d6)[0].items() if key.startswith("text:")]
        check(f"so do the labels, and they follow the table in {ext}", len(labels) == 10
              and any(s.String.splitlines()[1:] == ["-700"] for s in labels), str([s.String for s in labels][:2]))
    restyle(d5, "labels=none")
    check("labels can be turned off", not [k for k in parts(d5)[0] if k.startswith("text:")])
    restyle(d5, "title=Phase by province&north=1&scalebar=0")
    shapes = parts(d5)[0]
    check("a thematic map takes a title of its own, a north arrow, and no scale bar", shapes["title"].String == "Phase by province"
          and "north:l" in shapes and "scalebar" not in shapes and "scalelabel" not in shapes, shapes["title"].String)
    restyle(d5, "title=")
    check("an empty title is the column header again", parts(d5)[0]["title"].String == "Phase")

    # 7. Location maps, as a macro would insert them.
    d7 = desk.loadComponentFromURL("private:factory/scalc", "_blank", 0, ())
    d7.CurrentController.Frame.activate()

    def location(text):
        def number(m):
            key = m.Description or m.Name
            return int(key.rsplit("_", 1)[1]) if key.rsplit("_", 1)[-1].isdigit() else -1

        before = max([number(m) for m in maps(d7)] + [0])
        d7.CurrentController.Frame.activate()
        command.trigger(text)
        time.sleep(0.5)
        for attempt in range(8):  # look again if the new map is not readable yet: the newest has the highest number
            made = sorted((m for m in maps(d7) if number(m) > before), key=number, reverse=True)
            try:
                g = made[0]
                return {(s.Description or s.Name): s for s in (g.getByIndex(i) for i in range(g.Count))}, g
            except Exception as exc:
                problem = f"{type(exc).__name__}, shapes: {[(m.Name, m.ShapeType) for m in made]}"
                time.sleep(0.5)
        print("     the new map could not be read:", problem, flush=True)
        return {}, None

    def inside(shapes):
        """Every point of every area lies within the map frame."""
        f = shapes["frame"]
        x0, y0, x1, y1 = f.Position.X, f.Position.Y, f.Position.X + f.Size.Width, f.Position.Y + f.Size.Height
        pts = [q for k, s in shapes.items() if k.startswith(("unit:", "border:", "target")) and hasattr(s, "PolyPolygon")
               for ring in s.PolyPolygon for q in ring]
        return bool(pts) and all(x0 - 2 <= q.X <= x1 + 2 and y0 - 2 <= q.Y <= y1 + 2 for q in pts)

    def choose(d, g):
        """Select one map, as a click on it would."""
        bag = new("com.sun.star.drawing.ShapeCollection", ctx)
        bag.add(g)
        d.CurrentController.select(bag)

    def picture(g, name):
        f = new("com.sun.star.drawing.GraphicExportFilter", ctx)
        f.setSourceDocument(g)
        try:
            data = uno.Any("[]com.sun.star.beans.PropertyValue", props(PixelWidth=1400))
            f.filter(props(URL=(out / name).as_uri(), MediaType="image/png", FilterData=data))
        except Exception as exc:  # the picture is for looking at, not a check
            print("     picture without a set width:", exc)
            f.filter(props(URL=(out / name).as_uri(), MediaType="image/png"))

    shapes, g = location("show=admin&iso=zmb&level=2&code=ZM101001&around=3")
    check("a location map of a district: title, red area, frame, north arrow and grid",
          shapes.get("title") is not None and shapes["title"].String == "Chibombo, Central, Zambia" and "target" in shapes
          and "frame" in shapes and "north:l" in shapes and any(k.startswith("grid:") for k in shapes), str(sorted(shapes)[:8]))
    check("its neighbours are drawn and cut to the frame", len([k for k in shapes if k.startswith("unit:")]) > 5 and inside(shapes),
          f"{len([k for k in shapes if k.startswith('unit:')])} units")
    check("the district's own name is written, in bold", "name:ZM101001" in shapes and shapes["name:ZM101001"].CharWeight == 150.0)
    check("inserting a location map is one undo step", d7.UndoManager.getCurrentUndoActionTitle() == "Insert location map")
    picture(g, "location_admin.png")

    shapes, g = location("show=point&lat=15 25 S&lon=28 17 E&around=25&point_label=Lusaka")
    f, dot = shapes.get("frame"), shapes.get("target")
    check("a point given in degrees and minutes sits in the middle of its map", dot is not None and f is not None
          and abs(dot.Position.X + dot.Size.Width / 2 - (f.Position.X + f.Size.Width / 2)) < 30
          and abs(dot.Position.Y + dot.Size.Height / 2 - (f.Position.Y + f.Size.Height / 2)) < 30
          and shapes["target:label"].String == "Lusaka" and shapes["title"].String == "Lusaka")
    check("a 25 km map gets a scale bar in round kilometres", shapes["scalelabel"].String == "5 km", shapes["scalelabel"].String)
    picture(g, "location_point.png")

    shapes, g = location("show=point&lat=-15.4167&lon=28.2833&around=1000&point_label=Lusaka&marker_symbol=star"
                         "&markers=-12.97,28.64,Ndola|-17.85,25.85,Livingstone|-13,10,Far away&note=Source: a test")
    check("markers are drawn with their labels, and one outside the map is left out", "marker:0" in shapes and "marker:1" in shapes
          and "marker:2" not in shapes and shapes.get("marker:0:label") is not None and shapes["marker:0:label"].String == "Ndola",
          str(sorted(k for k in shapes if k.startswith("marker"))))

    def box(s):
        return s.Position.X, s.Position.Y, s.Position.X + s.Size.Width, s.Position.Y + s.Size.Height

    def overlap(a, b):
        return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]

    names = [box(s) for k, s in shapes.items() if k.startswith("name:")]
    labels = [box(s) for k, s in shapes.items() if k.endswith(":label")]
    check("area names keep clear of marker labels, and the note is under the map", names and labels
          and not any(overlap(n, m) for n in names for m in labels) and shapes["note"].String == "Source: a test"
          and shapes["note"].Position.Y > shapes["frame"].Position.Y + shapes["frame"].Size.Height, f"{len(names)} names")
    picture(g, "location_markers.png")

    shapes, g = location("show=box&box=27.5,-16,29,-15&around=2&title=Study area")
    f, box = shapes.get("frame"), shapes.get("target")
    # Without the zero-size ring at the corner of the map, which keeps the areas together on screen (docs/calc-screen-drift.md)
    rings = [ring for ring in box.PolyPolygon if len({(q.X, q.Y) for q in ring}) > 1] if box is not None else []
    xs = [q.X for ring in rings for q in ring] or [0]
    ys = [q.Y for ring in rings for q in ring] or [0]
    share = max((max(xs) - min(xs)) / f.Size.Width, (max(ys) - min(ys)) / f.Size.Height) if f is not None else 0
    check("a box shown at twice its size fills half the map", abs(share - 0.5) < 0.02 and inside(shapes), f"{share:.3f}")
    picture(g, "location_box.png")
    box_name = g.Description or g.Name
    count = len(maps(d7))
    d7.UndoManager.undo()
    check("undo removes it", g not in maps(d7) and len(maps(d7)) == count - 1)
    d7.UndoManager.redo()

    g = next(m for m in maps(d7) if (m.Description or m.Name) == box_name)
    half = Size(g.Size.Width // 2, g.Size.Height // 2)
    g.setSize(half)
    g.setPosition(Point(20000, 1000))
    choose(d7, g)
    restyle(d7, "around=3&north=0&grid=0")
    shapes, g = parts(d7, box_name)
    check("settings redraw a location map in its place and size", "background:1" in shapes and "north:l" not in shapes
          and not any(k.startswith("grid:") for k in shapes) and abs(g.Size.Width - half.Width) < 40 and abs(g.Position.X - 20000) < 5,
          f"{g.Size.Width} of {half.Width}")
    check("changing location settings is one undo step", d7.UndoManager.getCurrentUndoActionTitle() == "Location map settings")
    f = out / "location.ods"
    d7.storeToURL(f.as_uri(), props(FilterName="calc8"))
    d8 = desk.loadComponentFromURL(f.as_uri(), "_blank", 0, ())
    time.sleep(1)
    for _ in range(6):
        found = {(m.Description or m.Name): m for m in maps(d8)}
        if box_name in found:
            break
        time.sleep(0.5)
    reopened = d8.Sheets.getByIndex(0).DrawPage
    check("the location maps are in the saved file", box_name in found,
          f"{sorted(found)}, shapes on the sheet: {[(reopened.getByIndex(i).Name, reopened.getByIndex(i).Description) for i in range(reopened.Count)]}")
    g = found.get(box_name) or next(iter(found.values()))
    choose(d8, g)
    restyle(d8, "names=0")
    shapes, _ = parts(d8, box_name)
    check("a saved location map keeps its settings and takes new ones", "background:2" in shapes and not any(k.startswith("name:") for k in shapes)
          and shapes["title"].String == "Study area" and "north:l" not in shapes)

    # 8. Location maps in Writer: in the text at the cursor, changed, undone, saved and opened again.
    w = desk.loadComponentFromURL("private:factory/swriter", "_blank", 0, ())
    text = w.Text
    text.insertString(text.End, "Text before the map.", False)
    text.insertControlCharacter(text.End, 0, False)
    w.CurrentController.ViewCursor.gotoEnd(False)
    calc_doc, d7 = d7, w  # location() inserts into d7
    shapes, g = location("show=admin&iso=zmb&level=2&code=ZM101001&around=3")
    style = w.StyleFamilies.getByName("PageStyles").getByName(w.CurrentController.ViewCursor.PageStyleName)
    room = style.Width - style.LeftMargin - style.RightMargin
    check("Writer: a location map goes in the text at the cursor, no wider than the text", g is not None
          and g.AnchorType.value == "AS_CHARACTER" and g.Anchor.Text == text and g.Size.Width <= room
          and shapes.get("title") is not None and shapes["title"].String == "Chibombo, Central, Zambia",
          f"{g.Size.Width if g else None} of {room}")
    check("Writer: inserting is one undo step", w.UndoManager.getCurrentUndoActionTitle() == "Insert location map",
          w.UndoManager.getCurrentUndoActionTitle())
    picture(g, "writer_admin.png")
    name = g.Description or g.Name
    choose(w, g)
    restyle(w, "show=point&lat=-15.4167&lon=28.2833&around=50&point_label=Lusaka&title=Lusaka&grid=0")
    shapes, g = parts(w, name)
    check("Writer: settings redraw the map where it was", "target:label" in shapes and g.AnchorType.value == "AS_CHARACTER"
          and not any(k.startswith("grid:") for k in shapes) and len(maps(w)) == 1)
    check("Writer: changing settings is one undo step", w.UndoManager.getCurrentUndoActionTitle() == "Location map settings")
    w.UndoManager.undo()
    shapes, g = parts(w, name)
    check("Writer: undo brings the first map back", "background:0" in shapes and "target:label" not in shapes and len(maps(w)) == 1)
    w.UndoManager.redo()
    f = out / "location.odt"
    w.storeToURL(f.as_uri(), props(FilterName="writer8"))
    w2 = desk.loadComponentFromURL(f.as_uri(), "_blank", 0, ())
    time.sleep(1)
    found = {(m.Description or m.Name): m for m in maps(w2)}
    check("Writer: the map is in the saved file, still in the text", name in found and found[name].AnchorType.value == "AS_CHARACTER",
          str(sorted(found)))
    if name in found:
        choose(w2, found[name])
        restyle(w2, "names=0&note=Saved and opened again")
        shapes, redrawn = parts(w2, name)
        check("Writer: a saved map keeps its settings and takes new ones", "background:2" in shapes and shapes.get("note") is not None
              and shapes["note"].String == "Saved and opened again" and "target:label" in shapes)
        picture(redrawn, "writer_point.png")
    # The Writer documents stay open, like the Calc ones. Closing w after this sequence crashed LibreOffice in 2 of 3 runs
    # on 2026-12-05 (null read in mergedlo.dll, the same place as the Draw crash), which ends every check after it.
    d7 = calc_doc

    # 6. The menu and the dialogs, with mouse and keyboard.
    d3 = desk.loadComponentFromURL("private:factory/scalc", "_blank", 0, ())
    time.sleep(3)
    main = next(h for h, t in screen.windows().items() if t.startswith(d3.Title))

    def open_dialog():
        d3.CurrentController.Frame.activate()  # clicks on the invisible desktop do not bring a window to the front
        screen.click(main, 135, 10)  # Insert
        time.sleep(1.5)
        keys(main, DOWN, DOWN, DOWN, ENTER)  # Image, Chart, then ours
        time.sleep(2)
        chooser = next((h for h, t in screen.windows().items() if t == "Insert map"), None)
        if chooser is None:
            return None
        keys(chooser, TAB, TAB, TAB, SPACE)  # the fourth button: a thematic map
        time.sleep(2)
        return next((h for h, t in screen.windows().items() if t == "Insert thematic map"), None)

    def sheets_after(before):
        """The sheet names once a new sheet and its map are there. The sheet comes first and the map can take several
        seconds more (Indonesia at adm1: over 10 s), during which LibreOffice does not answer the menus."""
        drawn = len(maps(d3))
        for _ in range(240):
            time.sleep(0.25)
            if len(d3.Sheets.ElementNames) > before and len(maps(d3)) > drawn:
                break
        return d3.Sheets.ElementNames

    def window(title):
        return next((h for h, t in screen.windows().items() if t == title), None)

    screen.click(main, 135, 10)
    time.sleep(1.5)
    keys(main, DOWN, DOWN, DOWN, ENTER)
    time.sleep(2)
    chooser = window("Insert map")
    check("Insert > (below Chart) asks what to map", chooser is not None, str(sorted(t for t in screen.windows().values() if t)))
    if chooser:
        snapshot(ctx, "chooser.bmp")
        keys(chooser, SPACE)  # the first button: an admin area
        for _ in range(20):
            time.sleep(0.25)
            if window("Insert map") is None and window("Insert location map") is not None:
                break
        located = window("Insert location map")
        check("an admin area opens the location dialog", located is not None)
        if located:
            snapshot(ctx, "location_dialog.bmp")
            tries = 0
            while window("Insert location map") is not None and tries < 4:  # the window exists before it takes keys
                tries += 1
                keys(window("Insert location map"), ENTER)
                for _ in range(120):  # a whole country takes a few seconds to draw: Indonesia about 8
                    time.sleep(0.25)
                    if maps(d3) and window("Insert location map") is None:
                        break
            still = window("Insert location map") is not None
            check("Insert draws the whole country on the current sheet", len(maps(d3)) == 1 and d3.Sheets.ElementNames == ("Sheet1",)
                  and "target" in parts(d3, maps(d3)[0].Description or maps(d3)[0].Name)[0],
                  f"Enter pressed {tries} times" + (", the dialog is still open" if still else "")
                  + f", maps per document: {[(d.Title, len(maps(d))) for d in (d3, d7, d8)]}")
            while window("Insert location map") is not None:
                keys(window("Insert location map"), ESC)
                time.sleep(1)
            while maps(d3) and d3.UndoManager.isUndoPossible():
                d3.UndoManager.undo()
            time.sleep(0.5)
    dialog = open_dialog()
    check("the thematic choice opens the thematic dialog", dialog is not None, str(sorted(t for t in screen.windows().values() if t)))
    if dialog:
        snapshot(ctx, "dialog.bmp")
        keys(dialog, ESC)
        time.sleep(1)
        check("Cancel adds nothing", d3.Sheets.ElementNames == ("Sheet1",) and not maps(d3) and "Insert thematic map" not in screen.windows().values())
        keys(open_dialog(), ENTER)
        check("Enter inserts the default choice: Indonesia, which ships with it", "Indonesia adm1" in sheets_after(1), str(d3.Sheets.ElementNames))
        dialog = open_dialog()
        keys(dialog, TAB, DOWN, TAB, DOWN)  # level adm2, then the first area
        snapshot(ctx, "dialog_area.bmp")
        keys(dialog, ENTER)
        check("a level and an area can be chosen", "Aceh adm2" in sheets_after(2), str(d3.Sheets.ElementNames))

    # The settings dialog from the menu: diverging, then OK.
    s3 = d3.Sheets.getByName("Aceh adm2")
    central = next(m.Description or m.Name for m in maps(d3) if any(s3.DrawPage.getByIndex(j) == m for j in range(s3.DrawPage.Count)))
    s3.getCellRangeByPosition(4, 1, 4, 11).setDataArray(tuple((float(x * 7 - 30),) for x in range(11)))
    SETTINGS = "Location map settings"

    def open_settings():
        d3.CurrentController.Frame.activate()  # clicks on the invisible desktop do not bring a window to the front
        screen.click(main, 135, 10)
        time.sleep(1.5)
        keys(main, DOWN, DOWN, DOWN, DOWN, ENTER)
        time.sleep(2)
        return window(SETTINGS)

    dialog = open_settings()
    check("Insert > Location Map Settings opens the dialog", dialog is not None)
    snapshot(ctx, "settings.bmp")
    keys(dialog, UP)
    snapshot(ctx, "settings_unique.bmp")
    keys(dialog, ESC)
    time.sleep(1)
    first = legend(d3, central)
    check("Cancel changes nothing", window(SETTINGS) is None and "background:0" in parts(d3, central)[0], str(first))
    keys(open_settings(), UP, ENTER)
    time.sleep(2)
    check("OK applies the new symbology", window(SETTINGS) is None and legend(d3, central) != first and "background:1" in parts(d3, central)[0],
          str(legend(d3, central)))
    keys(open_settings(), ENTER)
    time.sleep(1)
    check("OK without changes does not redraw", "background:1" in parts(d3, central)[0])

    # Right-click on the map. The first entry must be ours.
    screen.click(main, 900, 420, right=True)
    time.sleep(2)
    keys(main, DOWN, ENTER)
    time.sleep(2)
    dialog = window(SETTINGS)
    check("right-click on the map offers the settings", dialog is not None, str(sorted(t for t in screen.windows().values() if t)))
    if dialog:
        keys(dialog, ESC)

    # In Writer the first window offers location maps only: the thematic choice is greyed out and cannot be reached.
    w3 = desk.loadComponentFromURL("private:factory/swriter", "_blank", 0, ())
    time.sleep(3)
    helper = new("com.sun.star.frame.DispatchHelper", ctx)
    w3.CurrentController.Frame.activate()
    # The command waits until its dialog closes, so it runs beside the keys that close it
    threading.Thread(target=helper.executeDispatch, args=(w3.CurrentController.Frame, "service:geooxt.locationmaps.Insert?", "", 0, ()),
                     daemon=True).start()
    for _ in range(20):
        time.sleep(0.5)
        if window("Insert map") is not None:
            break
    chooser = window("Insert map")
    check("Writer: Insert asks what to map", chooser is not None)
    if chooser:
        snapshot(ctx, "chooser_writer.bmp")
        keys(chooser, TAB, TAB, TAB, SPACE)  # the fourth button is skipped, so this reaches Cancel
        time.sleep(2)
        check("Writer: the thematic choice cannot be picked", window("Insert thematic map") is None and window("Insert map") is None
              and not maps(w3), str(sorted(t for t in screen.windows().values() if t)))
        for title in ("Insert thematic map", "Insert map"):
            while window(title) is not None:
                keys(window(title), ESC)
                time.sleep(1)

print("failures:", fails, flush=True)
sys.exit(bool(fails))
