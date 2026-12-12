"""End-to-end check in a real LibreOffice. Run with LibreOffice's Python:

    "C:/Program Files/LibreOffice/program/python.exe" calc_check.py OUT_DIR

Writes zambia_adm2.ods and pictures of the map to OUT_DIR.
"""
import sys
import time
from pathlib import Path

import uno

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src" / "pythonpath"), str(ROOT / "tests")]
from office import office, props, saved_colours  # noqa: E402
from locationmaps import calc  # noqa: E402

out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
for lock in out.glob(".~lock.*#"):  # left by an earlier run, which ends LibreOffice by force. It would stop the saving
    lock.unlink()
fails = 0


def check(label, ok, extra=""):
    global fails
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {label} {extra}", flush=True)


def picture(ctx, group, name):
    f = ctx.ServiceManager.createInstanceWithContext("com.sun.star.drawing.GraphicExportFilter", ctx)
    f.setSourceDocument(group)
    w = 1400
    data = uno.Any("[]com.sun.star.beans.PropertyValue", props(PixelWidth=w, PixelHeight=int(w * group.Size.Height / group.Size.Width)))
    f.filter(props(URL=(out / name).as_uri(), MediaType="image/png", FilterData=data))


def state(link):
    return {k: (s.FillStyle.value, s.FillColor) for k, s in link.shapes.items() if k.startswith("ZM") or k.startswith("key:")}


with office() as (ctx, desk):
    doc = desk.loadComponentFromURL("private:factory/scalc", "_blank", 0, props(Hidden=True))
    sheet = doc.Sheets.getByIndex(0)
    sheet.Name = "Zambia"
    t = time.perf_counter()
    link = calc.insert_map(ctx, doc, sheet, ROOT / "tests" / "packs", "zmb", 2, "Share of province area (%)")
    print(f"     drawn in {time.perf_counter() - t:.1f} s, {link.group.Count} shapes in one group", flush=True)
    check("empty table gives a hatched map", all(v[0] == "HATCH" for k, v in state(link).items() if k.startswith("ZM")))
    picture(ctx, link.group, "1_empty.png")

    n = link.range.Rows.Count
    vals = sheet.getCellRangeByPosition(4, 1, 4, n - 1)
    # Real numbers from the table itself. The last province is left empty to show missing data.
    vals.setFormulaArray(tuple(("" if sheet.getCellByPosition(2, r).String == "Western" else
                                f"=100*D{r + 1}/SUMIF($C$2:$C${n};C{r + 1};$D$2:$D${n})",) for r in range(1, n)))
    filled = state(link)
    check("formulas colour the map", sum(v[0] == "SOLID" for k, v in filled.items() if k.startswith("ZM")) == 100)
    picture(ctx, link.group, "2_filled.png")

    code = sheet.getCellByPosition(0, 1).String
    before, ups = state(link)[code], link.updates
    t = time.perf_counter()
    sheet.getCellByPosition(4, 1).Value = 99
    ms = 1000 * (time.perf_counter() - t)
    check("typing a value recolours its district", state(link)[code] != before, f"{ms:.0f} ms, {link.updates - ups} repaint")
    sheet.getCellByPosition(4, 1).String = "n/a"
    check("text counts as no data", state(link)[code][0] == "HATCH")
    sheet.getCellByPosition(4, 0).String = "New title"
    check("the header drives the map title", link.shapes["title"].String == "New title")
    sheet.getCellByPosition(4, 0).String = "Share of province area (%)"
    sheet.getCellByPosition(4, 1).Formula = f"=100*D2/SUMIF($C$2:$C${n};C2;$D$2:$D${n})"
    check("restoring the formula restores the colours", state(link) == filled)

    sheet.Rows.insertByIndex(0, 2)
    ups = link.updates
    sheet.getCellByPosition(4, 3).Value = 99
    check("the link survives inserted rows", link.updates > ups and link.range.RangeAddress.StartRow == 2)
    sheet.Rows.removeByIndex(0, 2)
    sheet.getCellByPosition(4, 1).Formula = f"=100*D2/SUMIF($C$2:$C${n};C2;$D$2:$D${n})"

    ods = out / "zambia_adm2.ods"
    want = state(link)
    doc.storeToURL(ods.as_uri(), props(FilterName="calc8"))
    doc2 = desk.loadComponentFromURL(ods.as_uri(), "_blank", 0, props(Hidden=True))
    again = out / "resaved.ods"
    doc2.storeToURL(again.as_uri(), props(FilterName="calc8"))
    # Compare files, not FillColor: read over this connection just after opening, some shapes report the default blue.
    first, second = saved_colours(ods), saved_colours(again)
    check("saved file holds every colour", all(first.get(k) == v for k, v in want.items()), f"{len(want)} shapes, {ods.stat().st_size / 1e3:.0f} kB")
    check("opening and saving again keeps every colour", first == second)
    try:
        link2 = calc.reconnect(doc2)
    except Exception:  # over this connection, 1 of 30 first reads after opening failed. Inside LibreOffice, none of 30 did.
        time.sleep(1)
        link2 = calc.reconnect(doc2)
    check("reopened file reconnects", len(link2) == 1)
    s2 = doc2.Sheets.getByIndex(0)
    b = state(link2[0])[code]
    s2.getCellByPosition(4, 1).Value = 99
    check("editing the reopened file recolours it", state(link2[0])[code] != b)

print("failures:", fails)
sys.exit(bool(fails))
