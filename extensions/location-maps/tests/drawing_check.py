"""Use location maps in Draw, Impress and Writer like a person would: the Insert menu, the windows, undo, right-click, closing.

    "C:/Program Files/LibreOffice/program/python.exe" drawing_check.py OUT_DIR [draw|impress|writer ...]

Each program gets its own LibreOffice with the built extension, in real windows on an invisible desktop. Windows only.
Needs LibreOffice 26.8.3 or later: 26.2.4.1 crashes when a Draw or Impress document with a map is closed.
"""
import sys
import threading
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "tools")]
from build_oxt import build  # noqa: E402
from hidden_desktop import HiddenDesktop  # noqa: E402
from office import office, props  # noqa: E402
from com.sun.star.awt import Size  # noqa: E402

out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
ENTER, ESC, DOWN, SPACE = 0x0D, 0x1B, 0x28, 0x20
# document type, file type and filter, and the place of "Location Map..." in the Insert menu
PROGRAMS = {"draw": ("sdraw", "odg", "draw8", 3), "impress": ("simpress", "odp", "impress8", 4), "writer": ("swriter", "odt", "writer8", None)}
INSERT, LOCATION, SETTINGS = "Insert map", "Insert location map", "Location map settings"
screen = HiddenDesktop()
fails = 0


def check(label, ok, extra=""):
    global fails
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {label} {extra}", flush=True)


def keys(hwnd, *codes):
    for c in codes:
        screen.key(hwnd, c)
        time.sleep(0.4)


def titles():
    return sorted(t for t in screen.windows().values() if t)


def wait(title, seconds=10):
    for _ in range(seconds * 4 + 1):
        hwnd = next((h for h, t in screen.windows().items() if t == title), None)
        if hwnd:
            return hwnd
        time.sleep(0.25)
    return None


def cancel(title):
    """Close a window with Esc and wait until it is gone: a document cannot close before that."""
    for _ in range(20):
        hwnd = wait(title, 0)
        if hwnd is None:
            return time.sleep(0.5)
        keys(hwnd, ESC)
        time.sleep(0.5)
    raise RuntimeError(f"{title} stays open")


def text_of(group, key):
    return next(s.String for s in (group.getByIndex(i) for i in range(group.Count)) if s.Description == key)


class Program:
    def __init__(self, name, ctx, desk):
        self.name, self.ctx, self.desk = name, ctx, desk
        self.kind, self.ext, self.filter, self.entry = PROGRAMS[name]
        self.new = lambda service: ctx.ServiceManager.createInstanceWithContext(service, ctx)

    def open(self, url=None):
        before = set(screen.windows())
        doc = self.desk.loadComponentFromURL(url or f"private:factory/{self.kind}", "_blank", 0, ())
        time.sleep(3)
        doc.CurrentController.Frame.activate()
        for _ in range(80):  # the window, or its title, can be later than that
            main = next((h for h, t in screen.windows().items() if h not in before and "LibreOffice " in t), None)
            if main:
                return doc, main
            time.sleep(0.25)
        raise RuntimeError(f"no window for the new {self.name} document: {titles()}")

    def command(self, doc, url):
        self.new("com.sun.star.frame.DispatchHelper").executeDispatch(doc.CurrentController.Frame, url, "", 0, ())
        time.sleep(1)

    def maps(self, doc):
        for _ in range(10):  # a map being drawn changes the shapes while we count them
            try:
                page = doc.DrawPage if self.name == "writer" else doc.CurrentController.CurrentPage
                return [s for s in (page.getByIndex(i) for i in range(page.Count)) if (s.Description or s.Name).startswith("LocationMap_")]
            except Exception:
                time.sleep(0.3)
        return []

    def title(self, doc):
        return text_of(self.maps(doc)[0], "title")

    def picture(self, doc, name):
        window = doc.CurrentController.Frame.getContainerWindow()
        size = window.getPosSize()
        (out / f"{self.name}_{name}.bmp").write_bytes(window.createBitmap(0, 0, size.Width, size.Height).getDIB().value)

    def menu(self, main, entry):
        """Choose an entry of the Insert menu."""
        screen.click(main, 135, 10)
        time.sleep(1.5)
        keys(main, *[DOWN] * entry, ENTER)

    def right_click(self, doc, main, label):
        """Right-click the map. Our entry must be the first one."""
        if self.name == "writer":
            at = (900, 420)
        else:
            self.command(doc, ".uno:ZoomPage")
            area = doc.CurrentController.Frame.getComponentWindow().getPosSize()
            at = (area.X + area.Width // 2, area.Y + area.Height // 2)
        screen.click(main, *at)
        time.sleep(1)
        screen.click(main, *at, right=True)
        time.sleep(2)
        keys(main, DOWN, ENTER)
        dialog = wait(SETTINGS)
        check(f"{self.name}: {label}", dialog is not None, "" if dialog else str(titles()))


def run(name, oxt):
    with office(oxt, screen) as (ctx, desk):
        p = Program(name, ctx, desk)
        stay, _ = p.open()
        doc, main = p.open()
        if p.entry:
            p.menu(main, p.entry)
            chooser = wait(INSERT)
            check(f"{name}: Insert > Location Map asks what to map", chooser is not None, "" if chooser else str(titles()))
            if chooser:
                keys(chooser, SPACE)  # the first button: an admin area
                located = wait(LOCATION)
                check(f"{name}: an admin area opens the location window", located is not None)
                time.sleep(1)
                keys(located, ENTER)
                for _ in range(120):  # the whole country takes a few seconds to draw
                    if p.maps(doc) and wait(LOCATION, 0) is None:
                        break
                    time.sleep(0.5)
                check(f"{name}: Insert draws the country on the page", len(p.maps(doc)) == 1 and p.title(doc) == "Indonesia", str(titles()))
                p.picture(doc, "country")
                doc.UndoManager.undo()
                check(f"{name}: one undo takes it away", not p.maps(doc))
        doc.CurrentController.Frame.activate()
        p.new("geooxt.locationmaps.Insert").trigger("show=point&lat=-8.65&lon=115.22&around=25&title=Denpasar")
        check(f"{name}: a macro draws a point", len(p.maps(doc)) == 1 and p.title(doc) == "Denpasar")
        if p.entry:
            group, page = p.maps(doc)[0], doc.CurrentController.CurrentPage
            off = abs(group.Position.X * 2 + group.Size.Width - page.Width) + abs(group.Position.Y * 2 + group.Size.Height - page.Height)
            check(f"{name}: the map is in the middle of the page and fits", off <= 4 and group.Size.Width < page.Width and group.Size.Height < page.Height, f"off by {off}")
            p.command(doc, ".uno:ZoomPage")
        p.picture(doc, "point")
        p.right_click(doc, main, "right-click on the map offers the settings")
        cancel(SETTINGS)
        if p.entry:
            p.menu(main, p.entry + 1)
            dialog = wait(SETTINGS)
            check(f"{name}: Insert > Location Map Settings opens the settings", dialog is not None, "" if dialog else str(titles()))
            cancel(SETTINGS)
        url = (out / f"map.{p.ext}").as_uri()
        doc.storeToURL(url, props(FilterName=p.filter))
        doc.close(True)
        doc = None
        again, main = p.open(url)
        check(f"{name}: the saved file has the map", len(p.maps(again)) == 1)
        p.right_click(again, main, "right-click works after opening the file again")
        cancel(SETTINGS)
        again.CurrentController.select(p.maps(again)[0])
        p.new("geooxt.locationmaps.Settings").trigger("title=Changed")
        check(f"{name}: a reopened map takes new settings", p.title(again) == "Changed")
        again.close(True)
        again = None
        time.sleep(3)
        try:
            check(f"{name}: LibreOffice is still there after closing", stay.CurrentController is not None)
        except Exception as e:
            check(f"{name}: LibreOffice is still there after closing", False, type(e).__name__)


def copies(name, oxt):
    """Settings change the copy that is selected, not the first map with that name. In Impress also on notes and master pages."""
    with office(oxt, screen) as (ctx, desk):
        p = Program(name, ctx, desk)
        insert, settings = p.new("geooxt.locationmaps.Insert").trigger, p.new("geooxt.locationmaps.Settings").trigger
        place = "show=point&lat=-8.65&lon=115.22&around=25&title="
        doc, _ = p.open()
        insert(place + "First")
        view = doc.CurrentController
        if name == "writer":
            view.select(p.maps(doc)[0])
            for command in ("Copy", "Escape", "GoToEndOfDoc", "Paste"):
                p.command(doc, f".uno:{command}")

            def both():
                a, b = p.maps(doc)
                return (a, b) if doc.Text.compareRegionStarts(a.Anchor, b.Anchor) > 0 else (b, a)  # in the order of the text
        else:
            doc.duplicate(doc.DrawPages.getByIndex(0))

            def both():
                found = []
                for i in range(2):
                    view.setCurrentPage(doc.DrawPages.getByIndex(i))
                    found += p.maps(doc)
                return found
        for at, title, expected in ((1, "Second", ["First", "Second"]), (0, "Changed", ["Changed", "Second"])):
            chosen = both()[at]
            if name != "writer":
                view.setCurrentPage(doc.DrawPages.getByIndex(at))
            view.select(chosen)
            settings(f"title={title}")
            now = [text_of(g, "title") for g in both()]
            check(f"{name}: settings change only map {at + 1} of two copies", now == expected, str(now))
        if name == "impress":
            for mode in ("NotesMode", "SlideMasterPage"):
                p.command(doc, f".uno:{mode}")
                insert(place + mode)
                view.select(p.maps(doc)[-1])
                settings("title=Changed")
                check(f"{name}: settings work in {mode}", text_of(p.maps(doc)[-1], "title") == "Changed")
                p.command(doc, ".uno:NormalMultiPaneGUI")
        doc.close(True)


def selected(oxt):
    """Writer has no text cursor while an object is selected. A map must still go in, as a character, with no message."""
    with office(oxt, screen) as (ctx, desk):
        p = Program("writer", ctx, desk)
        insert = p.new("geooxt.locationmaps.Insert").trigger
        place = "show=point&lat=-8.65&lon=115.22&around=25&title="
        for what in ("map", "drawing.RectangleShape", "text.TextFrame"):
            doc, _ = p.open()
            doc.Text.insertString(doc.Text.End, "Text.", False)
            if what == "map":
                insert(place + "First")
                doc.CurrentController.select(p.maps(doc)[0])
            else:
                thing = doc.createInstance(f"com.sun.star.{what}")
                thing.setSize(Size(3000, 2000))
                doc.Text.insertTextContent(doc.Text.Start, thing, False)
                doc.CurrentController.select(thing)
            time.sleep(1)
            before = set(screen.windows())
            command = threading.Thread(target=insert, args=(place + "Second",), daemon=True)  # a message would hold it up
            command.start()
            command.join(20)
            messages = {h: t for h, t in screen.windows().items() if h not in before}
            for hwnd in messages:
                keys(hwnd, ENTER)
            maps = p.maps(doc)
            check(f"writer: a map goes in while a {what} is selected", not messages and len(maps) == 1 + (what == "map")
                  and all(m.AnchorType.value == "AS_CHARACTER" for m in maps), str(messages))


def refused(name, oxt):
    """On a LibreOffice that is too old the command only explains itself. A copy of the extension that wants version 99 shows it."""
    copy = out / "needs_99.oxt"
    with zipfile.ZipFile(oxt) as a, zipfile.ZipFile(copy, "w", zipfile.ZIP_DEFLATED) as b:
        for item in a.infolist():
            data = a.read(item)
            if item.filename == "component.py":
                assert data.count(b"DRAWING_SINCE = (26, 8, 3)") == 1
                data = data.replace(b"DRAWING_SINCE = (26, 8, 3)", b"DRAWING_SINCE = (99, 0, 0)")
            b.writestr(item, data)
    with office(copy, screen) as (ctx, desk):
        p = Program(name, ctx, desk)
        doc, main = p.open()
        before = set(screen.windows())
        p.menu(main, p.entry)
        time.sleep(3)
        new = {h: t for h, t in screen.windows().items() if h not in before}
        check(f"{name}: an older LibreOffice gets a message and no map", list(new.values()) == ["Location Maps"] and not p.maps(doc), str(new))
        for hwnd in new:
            keys(hwnd, ENTER)


if __name__ == "__main__":
    built = build()
    programs = sys.argv[2:] or list(PROGRAMS)
    for program in programs:
        run(program, built)
        copies(program, built)
    if "writer" in programs:
        selected(built)
    if "draw" in programs:
        refused("draw", built)
    print("failures:", fails, flush=True)
    sys.exit(bool(fails))
