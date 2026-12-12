"""Draws maps. Thematic maps go in a Calc sheet beside their table and stay linked to it; location maps can go in Calc,
Writer, Draw and Impress."""
import json
import math

import uno
import unohelper
from com.sun.star.awt import Point, Size
from com.sun.star.beans import PropertyAttribute
from com.sun.star.document import XUndoAction, XUndoManagerListener
from com.sun.star.drawing import Hatch
from com.sun.star.drawing.FillStyle import HATCH, SOLID
from com.sun.star.drawing.FillStyle import NONE as NO_FILL
from com.sun.star.drawing.HatchStyle import SINGLE
from com.sun.star.drawing.LineStyle import NONE as NO_LINE
from com.sun.star.uno import Exception as UnoException
from com.sun.star.util import XCloseListener, XModifyListener

from . import core, place
from .i18n import t
from .style import Scheme, complete, divided, per_title, short, slots

PREFIX = "LocationMap_"
WIDTH, HEIGHT = 16000, 16000   # 1/100 mm, the box the map is fitted into
LINE = {0: (25, 0x222222), 1: (15, 0x555555)}  # border width (1/100 mm) and colour by level: country, province
GREY, INK = 0x9A9A9A, 0x222222
# Around a thematic map: the room between the units and the frame, and the colours of what is not data. None of them
# is a "no data" colour (hatched, 0xD0D0D0 or white), so the neighbours never read as units without a value
NEAR = 900
SEA = 0xF2F7FA
# (fill, line colour, line width): the rest of the country, thin; other countries, their borders as wide as the
# outline of the mapped area (LINE[0]) but grey, so the mapped area's black outline still stands out
HOME, ABROAD = (0xEAE7DF, 0xC4BFB4, 8), (0xD5CFC1, 0x8E8879, LINE[0][0])
PAPER = {"white": 0xFFFFFF, "grey": 0xF2F2F2, "none": None}
MARGIN = 400
EXTRA_COLUMNS = 60  # columns beside the table that can be mapped
POINT = 35.28  # 1/100 mm in a typographic point
CALC = "com.sun.star.sheet.SpreadsheetDocument"
WRITER = "com.sun.star.text.TextDocument"
DRAWING = "com.sun.star.drawing.GenericDrawingDocument"  # Draw and Impress
APPS = (CALC, WRITER, DRAWING)


def app(doc):
    """CALC, WRITER or DRAWING, or None for a document maps cannot go in."""
    return next((a for a in APPS if doc is not None and doc.supportsService(a)), None)


def draw_pages(doc):
    """Every draw page of a document: one per sheet in Calc, one in Writer, one per page or slide in Draw and Impress, and
    there also the master pages and the notes."""
    kind = app(doc)
    if kind == CALC:
        return [doc.Sheets.getByIndex(i).DrawPage for i in range(doc.Sheets.Count)]
    if kind == WRITER:
        return [doc.DrawPage]
    pages = [doc.DrawPages.getByIndex(i) for i in range(doc.DrawPages.Count)]
    notes = [page.NotesPage for page in pages if hasattr(page, "NotesPage")]  # Impress only
    return pages + [doc.MasterPages.getByIndex(i) for i in range(doc.MasterPages.Count)] + notes


def has_map(doc):
    """Whether a document that maps can go in has one."""
    if app(doc) is None:
        return False
    shapes = (page.getByIndex(i) for page in draw_pages(doc) for i in range(page.Count))
    return any((getattr(s, "Description", "") or getattr(s, "Name", "")).startswith(PREFIX) for s in shapes)


def current_page(doc):
    """The draw page the user is looking at."""
    kind, view = app(doc), doc.CurrentController
    if kind == CALC:
        return view.ActiveSheet.DrawPage
    if kind == WRITER:
        return doc.DrawPage
    return view.CurrentPage


def _shape(doc, page, kind, x, y, w, h):
    s = doc.createInstance(f"com.sun.star.drawing.{kind}")
    _add(doc, page, s)
    s.setPosition(Point(int(x), int(y)))
    s.setSize(Size(int(w), int(h)))
    return s


def _text(doc, page, text, x, y, w, size, bold=False):
    s = _shape(doc, page, "TextShape", x, y, w, 500)
    s.TextAutoGrowHeight = True
    s.TextLeftDistance = s.TextRightDistance = s.TextUpperDistance = s.TextLowerDistance = 0
    s.String = text
    s.CharHeight = size
    s.CharColor = INK
    s.CharFontName = _font(doc)
    if bold:
        s.CharWeight = 150.0
    return s


def _label(doc, page, x, y, size, text="-", font=None):
    """A text that grows from its middle, centred on (x, y)."""
    s = _shape(doc, page, "TextShape", x - 5, y - 5, 10, 10)  # it only grows, so start small
    s.TextAutoGrowWidth = s.TextAutoGrowHeight = True
    s.TextWordWrap = False
    s.TextLeftDistance = s.TextRightDistance = s.TextUpperDistance = s.TextLowerDistance = 0
    s.TextHorizontalAdjust = uno.Enum("com.sun.star.drawing.TextHorizontalAdjust", "CENTER")
    s.TextVerticalAdjust = uno.Enum("com.sun.star.drawing.TextVerticalAdjust", "CENTER")
    _relabel(s, text, size, font or _font(doc))
    return s


FONTS = {CALC: ("CellStyles", "Default"), WRITER: ("ParagraphStyles", "Standard"), DRAWING: ("graphics", "standard")}


def _font(doc):
    """The font of the document's default style, so maps look like the rest of the document. Asked once per command
    (see core.cached): each answer takes LibreOffice about 15 ms, and a map has dozens of texts."""
    key = ("font", id(doc))
    if core._cache is not None and key in core._cache:
        return core._cache[key]
    try:
        family, name = FONTS[app(doc)]
        font = doc.StyleFamilies.getByName(family).getByName(name).CharFontName
    except Exception:
        font = "Liberation Sans"
    if core._cache is not None:
        core._cache[key] = font
    return font


def _add(doc, page, shape):
    """Put a shape on a page. Writer anchors new shapes as characters, and those cannot be grouped, so anchor to a paragraph."""
    if doc.supportsService(WRITER):
        shape.AnchorType = uno.Enum("com.sun.star.text.TextContentAnchorType", "AT_PARAGRAPH")
    page.add(shape)


def _relabel(shape, text, size, font):
    """Change a label's text and keep it centred where it was. New text loses its character settings, so set them again."""
    p, z = shape.Position, shape.Size
    shape.String = text
    shape.ParaAdjust = uno.Enum("com.sun.star.style.ParagraphAdjust", "CENTER")
    shape.CharHeight, shape.CharFontName = size, font
    n = shape.Size
    shape.setPosition(Point(round(p.X + (z.Width - n.Width) / 2), round(p.Y + (z.Height - n.Height) / 2)))


def _polygon(doc, page, rings, kind="PolyPolygonShape"):
    s = doc.createInstance(f"com.sun.star.drawing.{kind}")
    _add(doc, page, s)
    s.PolyPolygon = tuple(tuple(Point(round(p[0]), round(p[1])) for p in r) for r in rings)
    return s


def _shared_corner(later):
    """A zero-size ring at the top left of all the areas, to add to each of them. Calc moves each shape on screen by the
    pixel rounding of the column it starts in, so areas starting in different columns slip 1-3 px apart there (not in
    exports). Areas that start at the same point move together. The ring has no area and draws nothing.
    See docs/calc-screen-drift.md."""
    points = [p for item in later for ring in item[2] for p in ring]
    if not points:
        return []
    corner = (min(p[0] for p in points), min(p[1] for p in points))
    return [[corner, corner, corner]]


def _north(doc, page, x, y, add):
    """A north arrow 500 wide and 1000 high, its top left corner at (x, y)."""
    n = add(_text(doc, page, t("map.north"), x, y, 500, 9, bold=True), "north:n")
    n.ParaAdjust = uno.Enum("com.sun.star.style.ParagraphAdjust", "CENTER")
    tip, notch = (x + 250, y + 400), (x + 250, y + 840)
    for key, ring, colour in (("north:l", [tip, (x + 40, y + 1000), notch], INK), ("north:r", [tip, notch, (x + 460, y + 1000)], 0xFFFFFF)):
        half = add(_polygon(doc, page, [ring]), key)
        half.FillStyle, half.FillColor, half.LineColor, half.LineWidth = SOLID, colour, INK, 10


def _paint(shape, colour, nodata="hatch"):
    if colour is None and nodata == "hatch":
        h = Hatch()
        h.Style, h.Color, h.Distance, h.Angle = SINGLE, 0xB0B0B0, 100, 450
        shape.FillStyle, shape.FillHatch = HATCH, h
        shape.FillBackground, shape.FillColor = True, 0xFFFFFF
    else:
        shape.FillStyle = SOLID
        shape.FillColor = {"white": 0xFFFFFF, "grey": 0xD0D0D0}[nodata] if colour is None else colour


def _table(sheet, feats, level, header):
    feats = sorted(feats, key=lambda f: f["properties"]["code"])
    heads = [t("table.code"), t("table.name")] + ([t("table.parent", n=level - 1)] if level > 1 else []) + [t("table.area"), header]
    rows = []
    for f in feats:
        p = f["properties"]
        rows.append([p["code"], p["name"]] + ([p[f"adm{level - 1}_name"]] if level > 1 else []) + [p["area_km2"], ""])
    n, cols = len(rows), len(heads)
    sheet.getCellRangeByPosition(0, 0, 0, n).NumberFormat = 100  # Text, so codes are never read as numbers
    sheet.getCellRangeByPosition(0, 0, cols - 1, n).setDataArray(tuple(map(tuple, [heads] + rows)))
    sheet.getCellRangeByPosition(0, 0, cols - 1, 0).CharWeight = 150.0
    for c in range(cols):
        sheet.Columns.getByIndex(c).OptimalWidth = True
    return feats, n, cols


def _name_shapes(doc, names, group, caption):
    """Name shapes, and describe the group, without recording it for undo.

    LibreOffice 26.2.4 crashes on undo when one step names or titles a shape and then adds a named range
    (tests/undo_crash.py). It also renumbers shape names on redo ("ZM109" becomes "ZM 9"), so the key we
    look shapes up by is kept in the description, which is left alone.
    """
    doc.UndoManager.lock()
    try:
        for shape, name in names:
            shape.Name = shape.Description = name
        group.Title = caption
    finally:
        doc.UndoManager.unlock()


def _new_name(doc):
    saved = doc.DocumentProperties.UserDefinedProperties
    ranges = doc.NamedRanges.ElementNames if app(doc) == CALC else ()
    used = set(ranges) | {p.Name for p in saved.PropertySetInfo.Properties}
    return next(f"{PREFIX}{i}" for i in range(1, 1000) if f"{PREFIX}{i}" not in used)


def insert_map(ctx, doc, sheet, packs, iso, level, header=None, area=None, style=None):
    """Fill an empty sheet with the table, draw the map beside it, and return the live link.

    area is an adm1 code, or None for the whole country. style: see style.py.
    """
    header = header or t("table.value")
    feats = core.select(core.pack(packs, iso, level), area)
    if not feats:
        raise ValueError(f"no adm{level} units found for {area or iso}")
    doc.lockControllers()
    try:
        _, n, cols = _table(sheet, feats, level, header)
        saved = doc.DocumentProperties.UserDefinedProperties
        name = _new_name(doc)
        info = {"iso": iso, "level": level, "area": area, "styles": []}
        _draw(ctx, doc, sheet.DrawPage, packs, name, info, style, sheet.getCellByPosition(cols + 1, 0).Position.X, 300)
        saved.addProperty(name, PropertyAttribute.REMOVEABLE, json.dumps(info))
        a = sheet.getCellRangeByPosition(0, 0, cols - 1, n).AbsoluteName
        doc.NamedRanges.addNewByName(name, a, sheet.getCellByPosition(0, 0).CellAddress, 0)
    finally:
        doc.unlockControllers()
    return MapLink(doc, name)


def _draw(ctx, doc, page, packs, name, info, style, left, top):
    """Draw the map as one group. The style is added to info["styles"], and the background shape says which one it is.

    Styles are only ever added, so undo brings back the old drawing together with the old style.
    """
    iso, level, area, style = info["iso"], info["level"], info["area"], complete(style)
    pack = core.pack(packs, iso, level)
    feats = sorted(core.select(pack, area), key=lambda f: f["properties"]["code"])
    made, names = [], []

    def add(shape, key=None):
        made.append(shape)
        if key:
            names.append((shape, key))
        return shape

    later = []  # areas, drawn last and moved down to where they belong, as in _compose_location

    def draw_later(rings, key, look):
        later.append((page.Count, len(made), rings, key, look))
        made.append(None)

    paper = add(_shape(doc, page, "RectangleShape", left, top, WIDTH + 2 * MARGIN, 1000), f"background:{len(info['styles'])}")
    paper.LineStyle = NO_LINE
    colour = PAPER.get(style["background"], 0xFFFFFF)
    if colour is None:
        paper.FillStyle = NO_FILL
    else:
        paper.FillStyle, paper.FillColor = SOLID, colour
    x0, y0 = left + MARGIN, top + 1300
    add(_text(doc, page, "-", x0, top + 300, WIDTH - (800 if style["north"] else 0), 13, bold=True), "title")
    if style["north"]:
        _north(doc, page, x0 + WIDTH - 500, top + 250, add)

    near = NEAR if style["neighbours"] else 0  # room around the units, inside the frame, where the neighbours show
    frame = core.Frame([f["geometry"] for f in feats], x0 + near, y0 + near, WIDTH - 2 * near, HEIGHT - 2 * near)
    frame.x += (WIDTH - 2 * near - frame.width) / 2
    bounds = (x0, y0, x0 + WIDTH, y0 + frame.height + 2 * near)
    credits = [_credit(pack["pack"])]
    if near:
        sea = add(_shape(doc, page, "RectangleShape", x0, y0, WIDTH, bounds[3] - y0), "frame:fill")
        sea.LineStyle, sea.FillStyle, sea.FillColor = NO_LINE, SOLID, SEA
        view = place.around(frame, bounds)
        world = core.world()
        borders = []
        if _context(view, world["features"], draw_later, iso, borders) and not _credited(world["pack"], [pack["pack"]]):
            credits.append(_credit(world["pack"]))
        if area:  # the rest of the country, and its provinces
            others = [f for f in core.pack(packs, iso, 1)["features"] if f["properties"]["code"] != area]
            _context(view, others, draw_later, iso, borders)
        for key, r in borders:
            draw_later(r, f"context:border:{key}", (NO_FILL, ABROAD[2], ABROAD[1], None))
    drawn = {}
    for f in feats:
        drawn[f["properties"]["code"]] = r = frame.rings(f["geometry"])
        draw_later(r, f["properties"]["code"], (None, 10, GREY, None))
    outer = 1 if area else 0
    for up in range(max(min(level - 1, 1), outer), outer - 1, -1):  # heavier borders of the levels above, outline last
        for f in core.select(core.pack(packs, iso, up), area):
            draw_later(frame.rings(f["geometry"]), f"border:{f['properties']['code']}", (NO_FILL, *LINE[0 if up == outer else up], None))
    if style["labels"] != "none":  # the key keeps the room the label has inside its unit, to hide it when it does not fit
        high = style["label_size"] * POINT * 1.2 * (2 if style["labels"] == "both" else 1)
        for code, r in drawn.items():
            x, yy, room = core.label_spot(r, high)
            room = max(0, room - style["label_size"] * POINT)  # half a letter clear of the border on each side
            add(_label(doc, page, x, yy, style["label_size"]), f"text:{round(room)}:{code}")

    y = bounds[3] + 400
    room = slots(style) + 1 if slots(style) else 0  # one more for "no data". Single symbol has no legend
    beside = style["symbology"] == "unique"  # category names can be long, so they go beside their box
    per_row = 4 if beside else max(1, room) if room <= 7 else math.ceil(room / 2)
    step, tall = WIDTH / per_row, 600 if beside else 900
    for i in range(room):
        x, yy = x0 + i % per_row * step, y + i // per_row * tall
        box = add(_shape(doc, page, "RectangleShape", x, yy, 500, 350), f"key:{i}")
        box.LineColor, box.LineWidth = GREY, 10
        add(_text(doc, page, "-", *((x + 600, yy + 20, step - 700, 7) if beside else (x, yy + 420, step - 100, 7))), f"label:{i}")
    y += math.ceil(room / per_row) * tall + 300 if room else 0

    km, length = frame.scale_bar()
    if style["scalebar"]:
        bar = add(_shape(doc, page, "RectangleShape", x0 + WIDTH - length, y, length, 60), "scalebar")
        bar.FillStyle, bar.FillColor, bar.LineStyle = SOLID, 0x333333, NO_LINE
        add(_text(doc, page, f"{km:g} km", x0 + WIDTH - length, y + 100, length, 7), "scalelabel")
    else:
        length = 0
    src = pack["pack"]
    end = add(_text(doc, page, "\n".join(dict.fromkeys(credits)), x0, y, WIDTH - (length + 800 if length else 0), 7), "credit")
    paper.setSize(Size(WIDTH + 2 * MARGIN, int(y + max(end.Size.Height, 500) + 300 - top)))
    if near:
        edge = add(_shape(doc, page, "RectangleShape", x0, y0, WIDTH, bounds[3] - y0), "frame")
        edge.FillStyle, edge.LineColor, edge.LineWidth = NO_FILL, INK, 20
    corner = _shared_corner(later)
    for k, (z, slot, rings, key, (fill, width, line, colour)) in enumerate(later):
        s = _polygon(doc, page, list(rings) + corner)
        if fill is not None:
            s.FillStyle = fill
        if colour is not None:
            s.FillColor = colour
        s.LineWidth, s.LineColor = width, line
        s.ZOrder = z + k
        made[slot] = s
        names.append((s, key))

    bag = ctx.ServiceManager.createInstanceWithContext("com.sun.star.drawing.ShapeCollection", ctx)
    for s in made:
        bag.add(s)
    group = page.group(bag)
    names.append((group, name))
    p = feats[0]["properties"]
    _name_shapes(doc, names, group, t("map.caption.thematic", area=f"{p['adm1_name'] + ', ' if area and level > 1 else ''}{p['adm0_name']}", level=level))
    info["pack"] = src["version"]
    info["styles"].append({**style, "size": [group.Size.Width, group.Size.Height], "legend": [per_row if room else 1, tall]})
    return group


def restyle(ctx, link, packs, style):
    """Redraw a map in its place with another style. One undo step."""
    info = link.info()
    info.setdefault("styles", [])
    _replace(link.doc, link.name, link.group, info, link.scale(),
             lambda page, x, y: _draw(ctx, link.doc, page, packs, link.name, info, style, x, y))
    link.refresh()


def _replace(doc, name, old, info, k, draw):
    """Draw a map again where the old one is, at the size the user gave it, then remove the old one. One undo step."""
    page = next(pg for pg in draw_pages(doc) if any(pg.getByIndex(j) == old for j in range(pg.Count)))
    writer = doc.supportsService(WRITER)
    at, paper = old.Position, _paper(old)
    was = paper.Position if paper is not None and not writer else None
    if writer:  # Writer positions are relative to the anchor, so keep the anchor and how the map sits there
        keep = {n: old.getPropertyValue(n) for n in WRITER_PLACE if old.PropertySetInfo.hasPropertyByName(n)}
        anchor = old.Anchor
        anchor = anchor.Text.createTextCursorByRange(anchor) if anchor is not None else None  # outlives the old map
    undo = doc.UndoManager
    undo.enterUndoContext(t("undo.settings"))
    doc.lockControllers()
    try:
        new = draw(page, at.X, at.Y)
        if abs(k - 1) > 0.002:  # the user made it larger or smaller
            new.setSize(Size(round(new.Size.Width * k), round(new.Size.Height * k)))
        if writer:
            new.AnchorType = keep["AnchorType"]
            if anchor is not None and keep["AnchorType"].value != "AT_PAGE":
                new.TextRange = anchor.Start
            for n in [n for n in WRITER_PLACE[1:] if n in keep]:
                try:
                    new.setPropertyValue(n, keep[n])
                except Exception:  # some only apply to some anchors
                    pass
        else:
            new.setPosition(at)
            if was is not None:  # labels can stick out of the background, so line up the backgrounds, not the groups
                now = _paper(new).Position
                new.setPosition(Point(at.X + was.X - now.X, at.Y + was.Y - now.Y))
        page.remove(old)
        doc.DocumentProperties.UserDefinedProperties.setPropertyValue(name, json.dumps(info))
    finally:
        doc.unlockControllers()
        undo.leaveUndoContext()
    return new


WRITER_PLACE = ("AnchorType", "AnchorPageNo", "HoriOrient", "HoriOrientRelation", "HoriOrientPosition", "VertOrient",
                "VertOrientRelation", "VertOrientPosition", "TextWrap", "Opaque")


def _writer_place(doc):
    """Where the text cursor is in Writer. While a shape, a map or a frame is selected there is none: then just after that
    object, or at the end of the text if it is not in the text."""
    view = doc.CurrentController
    try:
        return view.ViewCursor.Start
    except Exception:
        pass
    try:
        chosen = view.Selection
        if chosen.supportsService("com.sun.star.drawing.ShapeCollection"):
            chosen = chosen.getByIndex(0)
        return chosen.Anchor.End
    except Exception:
        return doc.Text.End


def settle(doc, group):
    """Put a new map where it is easy to use outside Calc. Writer: in the text at the cursor, as a character, no larger than
    the text area. Draw and Impress: in the middle of the page, inside its margins."""
    kind = app(doc)
    if kind == WRITER:
        at = _writer_place(doc)
        styles = doc.StyleFamilies.getByName("PageStyles")
        name = getattr(at.Text.createTextCursorByRange(at), "PageStyleName", None)
        style = styles.getByName(name if name and styles.hasByName(name) else "Standard")
        _shrink(group, style.Width - style.LeftMargin - style.RightMargin,
                0.9 * (style.Height - style.TopMargin - style.BottomMargin))
        group.AnchorType = uno.Enum("com.sun.star.text.TextContentAnchorType", "AS_CHARACTER")
        group.TextRange = at
    elif kind == DRAWING:
        page = current_page(doc)
        w, h = page.Width - page.BorderLeft - page.BorderRight, page.Height - page.BorderTop - page.BorderBottom
        if w < 2000 or h < 2000:  # no usable margins: use the whole page with a little room
            w, h = page.Width * 0.9, page.Height * 0.9
        _shrink(group, w, h)
        group.setPosition(Point(round((page.Width - group.Size.Width) / 2), round((page.Height - group.Size.Height) / 2)))


def _shrink(group, width, height):
    k = min(1.0, width / group.Size.Width, height / group.Size.Height)
    if k < 0.999:
        group.setSize(Size(round(group.Size.Width * k), round(group.Size.Height * k)))


def selected_map(doc, only_selected=False):
    """The selected map, else the only map on the sheet or page, else None. The map itself and not its name: a copied map, as
    on a duplicated slide or sheet, has the name of the first one."""
    view = doc.CurrentController
    chosen = view.Selection
    if chosen is not None and chosen.supportsService("com.sun.star.drawing.ShapeCollection"):
        for i in range(chosen.Count):
            shape = chosen.getByIndex(i)
            while shape is not None and hasattr(shape, "Description"):  # the selection can be a part of the map
                if _key(shape).startswith(PREFIX):
                    return shape
                shape = getattr(shape, "Parent", None)
    if only_selected:
        return None
    page = current_page(doc)
    found = [page.getByIndex(i) for i in range(page.Count) if _key(page.getByIndex(i)).startswith(PREFIX)]
    return found[0] if len(found) == 1 else None


def reconnect(doc, known=()):
    """Find every location map in an opened document and link it again, except the ones already known."""
    links, was_modified = [], doc.isModified()
    for name in doc.NamedRanges.ElementNames:
        if name.startswith(PREFIX) and name not in known and _find_group(doc, name) and doc.NamedRanges.getByName(name).getReferredCells():
            links.append(MapLink(doc, name))
    if links and not was_modified:
        doc.setModified(False)  # repainting on opening is not a change the user made
    return links


def _key(shape):
    return shape.Description or shape.Name  # XLSX files keep only the name


def name_of(group):
    """The name a map has in the document's properties."""
    return _key(group)


def _paper(group):
    """The background of a map, or None for maps made with 0.1.0."""
    return next((s for s in (group.getByIndex(i) for i in range(group.Count)) if _key(s).startswith("background:")), None)


def _find_group(doc, name):
    for page in draw_pages(doc):
        for j in range(page.Count):
            if _key(page.getByIndex(j)) == name:
                return page.getByIndex(j)
    return None


class MapLink(unohelper.Base, XModifyListener, XUndoManagerListener):
    """Recolours the map when the table changes. Column 1 holds codes, the last column holds values."""

    def __init__(self, doc, name):
        self.doc, self.name = doc, name
        self.group, self.seen, self.updates, self.closed = None, None, 0, False
        self.range = self.wide = None
        self.rows, self.labels = None, {}
        self._listen()
        doc.UndoManager.addUndoManagerListener(self)

    def _listen(self):
        """Watch the table and the columns beside it. Undo and redo can remove its sheet and bring it back."""
        try:
            self._unlisten()
            names = self.doc.NamedRanges
            self.range = names.getByName(self.name).getReferredCells() if names.hasByName(self.name) else None
            if self.range is not None:
                a = self.range.RangeAddress
                sheet = self.range.Spreadsheet
                last = min(a.StartColumn + EXTRA_COLUMNS, sheet.Columns.Count - 1)
                self.wide = sheet.getCellRangeByPosition(a.StartColumn, a.StartRow, last, a.EndRow)
                self.wide.addModifyListener(self)
        except UnoException:
            self.range = None
        self.refresh()

    def _unlisten(self):
        if self.range is not None:
            self.wide.removeModifyListener(self)
            self.range = self.wide = None

    def modified(self, event):
        self.refresh()

    def actionUndone(self, event):
        self._listen()

    def actionRedone(self, event):
        self._listen()

    def undoActionAdded(self, event): pass
    def allActionsCleared(self, event): pass
    def redoActionsCleared(self, event): pass
    def resetAll(self, event): pass
    def enteredContext(self, event): pass
    def enteredHiddenContext(self, event): pass
    def leftContext(self, event): pass
    def leftHiddenContext(self, event): pass
    def cancelledContext(self, event): pass

    def disposing(self, event):
        if event.Source != self.wide:  # the undo manager goes when the document closes
            self.closed = True
        self.range = None

    def detach(self):
        self._unlisten()
        self.doc.UndoManager.removeUndoManagerListener(self)

    def info(self):
        return json.loads(self.doc.DocumentProperties.UserDefinedProperties.getPropertyValue(self.name))

    def columns(self):
        """Headers of the table and of the columns added beside it: [(position, header)]."""
        out = []
        for i, h in enumerate(self.wide.getDataArray()[0]):
            if str(h).strip() == "" and i >= self.range.Columns.Count:
                break
            out.append((i, str(h).strip()))
        return out

    def column(self, style=None):
        """Position of the column the map shows: by header, else by position, else the last column of the table."""
        style = style or self.style
        found = self.columns()
        for i, h in found:
            if style.get("column") and h == style["column"]:
                return i
        i = style.get("column_index")
        return i if isinstance(i, int) and 0 < i < len(found) else self.range.Columns.Count - 1

    def divisor(self, style=None):
        """Position of the column the values are divided by, or None."""
        style = style or self.style
        if style.get("symbology") != "graduated" or (style.get("divide") is None and style.get("divide_index") is None):
            return None
        found = self.columns()
        for i, h in found:
            if style.get("divide") and h == style["divide"]:
                return i
        i = style.get("divide_index")
        return i if isinstance(i, int) and 0 <= i < len(found) else None

    def _values(self, rows, style):
        """The title and the values the map shows: the mapped column, divided by another one if chosen."""
        c, d = self.column(style), self.divisor(style)
        title, values = str(rows[0][c]).strip(), [r[c] for r in rows[1:]]
        if d is not None:
            per = style.get("per", 1)
            values = divided(values, [r[d] for r in rows[1:]], per)
            title = per_title(title, str(rows[0][d]).strip(), per)
        return title, values

    def cells(self, style=None):
        """The values the map shows, without the header."""
        return self._values(self.wide.getDataArray(), style or self.style)[1]

    def scale(self):
        """How much larger or smaller the user made the map than it was drawn."""
        paper = _paper(self.group) if self.group is not None else None
        if paper is not None:
            return paper.Size.Width / (WIDTH + 2 * MARGIN)
        size = self.style.get("size")
        return self.group.Size.Width / size[0] if size and self.group is not None else 1.0

    def _bind(self):
        """Find the drawn map. It can be deleted or redrawn, and come back as a new object after an undo."""
        group = _find_group(self.doc, self.name)
        if group is not None and group != self.group:
            self.shapes = {_key(s): s for s in (group.getByIndex(i) for i in range(group.Count))}
            self.labels = {k.split(":", 2)[2]: (s, int(k.split(":", 2)[1])) for k, s in self.shapes.items() if k.startswith("text:")}
            self.painted, self.seen, self.rows = {}, None, None
            number = next((int(k[11:]) for k in self.shapes if k.startswith("background:")), None)
            self.style = complete(None)
            if number is not None:  # maps from version 0.1.0 have no background and no saved style
                try:
                    self.style = self.info()["styles"][number]
                except (KeyError, IndexError, ValueError):
                    pass
        self.group = group
        return group is not None

    def refresh(self):
        try:
            if self.range is not None and self._bind():
                self._repaint(self.wide.getDataArray())
        except UnoException:  # the sheet or the map was removed while we were looking at it
            self.group = self.seen = None

    def _repaint(self, rows):
        header, values = self._values(rows, self.style)
        codes = [str(r[0]) for r in rows[1:]]
        names = [str(r[1]) for r in rows[1:]] if self.labels else None
        seen = (header, codes, values, names)
        if seen == self.seen:  # Calc notifies more than once per edit, and for every cell beside the table
            return
        self.seen = seen
        self.updates += 1
        scheme = Scheme(values, self.style)
        undo = self.doc.UndoManager
        undo.lock()  # the edit is undoable, the repaint that follows it is not a separate step
        try:
            for code, v in zip(codes, values):
                self._fill(code, scheme.fill(v))
            if self.labels:
                self._label(codes, names, values, scheme)
            self.shapes["title"].String = self.style.get("title") or header
            keys = list(zip(scheme.colours, scheme.labels)) + ([(None, t("legend.no_data"))] if scheme.missing and self.style["symbology"] != "single" else [])
            room = sum(k.startswith("key:") for k in self.shapes)
            for i in range(room):
                on = i < len(keys)
                self.shapes[f"key:{i}"].Visible = self.shapes[f"label:{i}"].Visible = on
                if on:
                    self._fill(f"key:{i}", keys[i][0])
                    self.shapes[f"label:{i}"].String = keys[i][1]
            self._fit(min(len(keys), room))
        finally:
            undo.unlock()

    def _fit(self, used):
        """Move the scale bar and credit up under the last legend row in use, and fit the background to them."""
        legend, size = self.style.get("legend"), self.style.get("size")
        paper = next((s for k, s in self.shapes.items() if k.startswith("background:")), None)
        if not legend or not size or paper is None or "key:0" not in self.shapes or used == self.rows:
            return
        self.rows = used
        per_row, tall = legend
        k = self.scale()
        top = self.shapes["key:0"].Position.Y + (math.ceil(used / per_row) * tall + 300) * k
        for key, below in (("scalebar", 0), ("scalelabel", 100), ("credit", 0)):
            s = self.shapes.get(key)  # no scale bar when the user switched it off
            if s is not None:
                s.setPosition(Point(s.Position.X, round(top + below * k)))
        bottom = max(self.shapes[key].Position.Y + self.shapes[key].Size.Height for key in ("scalelabel", "credit") if key in self.shapes)
        paper.setSize(Size(paper.Size.Width, round(bottom + 300 * k - paper.Position.Y)))

    def _label(self, codes, names, values, scheme):
        """Write each unit's label, in white on dark colours, and hide the ones that do not fit inside their unit."""
        what, fit, k = self.style["labels"], self.style["label_fit"], self.scale()
        self.font = getattr(self, "font", None) or _font(self.doc)
        for code, name, v in zip(codes, names, values):
            if code not in self.labels:
                continue
            shape, room = self.labels[code]
            value = "" if v is None or v == "" else short(v)
            text = {"names": name, "values": value, "both": name + "\n" + value if value else name}[what]
            fill = scheme.fill(v)
            dark = fill is not None and (0.299 * (fill >> 16) + 0.587 * (fill >> 8 & 255) + 0.114 * (fill & 255)) < 110
            state = (text, dark, round(k, 3))
            if self.painted.get(f"text:{code}") == state:
                continue
            self.painted[f"text:{code}"] = state
            if shape.String != text:
                _relabel(shape, text, self.style["label_size"], self.font)
            shape.CharColor = 0xFFFFFF if dark else INK
            shape.Visible = bool(text.strip()) and (not fit or shape.Size.Width <= room * k)

    def _fill(self, name, colour):
        if name in self.shapes and self.painted.get(name, "new") != colour:
            _paint(self.shapes[name], colour, self.style["nodata"])
            self.painted[name] = colour


# Location maps: where a place, an area or a box is. No table, so nothing to follow; settings redraw them.

OUTSIDE, LAND, RED, DARK_RED = 0xEDEDED, 0xFBFAF6, 0xE31A1C, 0xB00000
GRID_LINE, GRID_TEXT, NAME_INK = 0xA9BDCF, 0x5B7186, 0x555555


def _context(view, feats, draw_later, home, borders):
    """Areas around a thematic map, pale and without data, cut to its frame. The rest of the mapped country (key home,
    or features without a key: its own provinces) is lighter than other countries. Other countries are filled here and
    their (key, rings) added to borders, to draw their wide borders above the rest of the country, which would
    otherwise cover half of each line. Returns how many were drawn."""
    seen, n = view.seen(), 0
    for f in feats:
        p = f["properties"]
        if seen is not None and "box" in p and not place.overlaps(p["box"], seen):
            continue
        r = view.rings(f["geometry"])
        if r:
            key = p.get("key") or p["code"]
            if p.get("key", home) == home:
                draw_later(r, f"context:{key}", (SOLID, HOME[2], HOME[1], HOME[0]))
            else:
                draw_later(r, f"context:{key}", (SOLID, 0, ABROAD[0], ABROAD[0]))
                borders.append((key, r))
            n += 1
    return n


def _levels(packs, iso):
    """The admin levels on disk for one country."""
    return sorted({core.pack_name(p)[1] for f in core.folders(packs) if f.is_dir() for p in f.glob(f"{iso}_adm[0-9].geojson.gz")})


def _outlines(packs):
    """{iso: (bounds, adm0 pack)} of every country on disk."""
    out = {}
    for f in core.folders(packs):
        for path in sorted(f.glob("*_adm0.geojson.gz")) if f.is_dir() else ():
            iso = core.pack_name(path)[0]
            if iso not in out:
                pk = core.load_pack(path)
                out[iso] = (place.bounds(pk["features"][0]["geometry"]), pk)
    return out


def find_unit(packs, iso, level, code):
    feats = [f for f in core.pack(packs, iso, level)["features"] if f["properties"]["code"] == code]
    if not feats:
        raise ValueError(f"no adm{level} unit {code} in {iso.upper()}")
    return feats[0]


def default_title(packs, p):
    """A title for a new location map: the area and the areas above it, the point's label, or the box."""
    if p["show"] == "admin":
        props = find_unit(packs, p["iso"], p["level"], p["code"])["properties"]
        return ", ".join([props["name"]] + [props[f"adm{n}_name"] for n in range(p["level"] - 1, -1, -1) if f"adm{n}_name" in props])
    if p["show"] == "point":
        return p["point_label"] or place.point_title(*p["point"])
    return t("map.area_of_interest")


def _credited(src, others):
    """Whether the credit of another pack on the map already names src's source under the same licence: the world
    outlines are FieldMaps' (ODbL), and so are most countries' own packs."""
    return any(o.get("source", "").startswith(src.get("source") or "?") and o.get("license") == src.get("license") for o in others)


def _credit(src):
    if "BY-IGO" in src.get("license", ""):
        return t("map.credit_hdx", source=src["source"], date=src["last_modified"][:10])
    return t("map.credit", source=src["source"], license=src["license"])


def insert_location(ctx, doc, page, packs, params, left, top):
    """Draw a location map on a draw page at (left, top) and return its name. Outside Calc it is then moved (see settle).
    The caller makes it one undo step."""
    name = _new_name(doc)
    info = {"type": "location", "styles": []}
    doc.lockControllers()
    try:
        group = _draw_location(ctx, doc, page, packs, name, info, params, left, top)
        doc.DocumentProperties.UserDefinedProperties.addProperty(name, PropertyAttribute.REMOVEABLE, json.dumps(info))
    finally:
        doc.unlockControllers()
    settle(doc, group)
    return name


def location_of(doc, group):
    """The settings a location map was drawn with, or None for a thematic map. Copies of a map share one list of settings,
    and the background of each says which of them it was drawn with."""
    try:
        info = json.loads(doc.DocumentProperties.UserDefinedProperties.getPropertyValue(_key(group)))
    except Exception:
        return None
    if info.get("type") != "location":
        return None
    paper = _paper(group)
    number = int(_key(paper)[11:]) if paper is not None else -1
    return place.complete_location(info["styles"][number])


def relocate(ctx, doc, old, packs, params):
    """Draw a location map again with other settings, in its place and at its size. One undo step."""
    name = _key(old)
    info = json.loads(doc.DocumentProperties.UserDefinedProperties.getPropertyValue(name))
    paper = _paper(old)
    k = paper.Size.Width / (WIDTH + 2 * MARGIN) if paper is not None else 1.0
    return _replace(doc, name, old, info, k, lambda page, x, y: _draw_location(ctx, doc, page, packs, name, info, params, x, y))


def _draw_location(ctx, doc, page, packs, name, info, params, left, top):
    """Draw a location map as one group: the context, the place in red, the grid, names, title, north arrow, scale bar.

    Draw and Impress do not record shapes added by the API for undo, and record grouping as a step that undo reverses by
    ungrouping, so undo would leave the parts behind. There the parts are drawn into an empty group with undo paused, and
    putting that group on the page is recorded as one step of our own.
    """
    if app(doc) != DRAWING:
        return _compose_location(ctx, doc, page, None, packs, name, info, params, left, top)
    holder = doc.createInstance("com.sun.star.drawing.GroupShape")
    undo = doc.UndoManager
    undo.lock()
    try:
        page.add(holder)
        group = _compose_location(ctx, doc, holder, holder, packs, name, info, params, left, top)
    finally:
        undo.unlock()
    placed = Placed(doc, page, holder)
    doc.addCloseListener(placed)
    undo.addUndoAction(placed)
    return group


class Placed(unohelper.Base, XUndoAction, XCloseListener):
    """Undo and redo of putting a map on a page, in Draw and Impress, which do not record it themselves.

    It lets go of the map when the document closes. LibreOffice 26.8.3.1 crashes just after closing if an undo action
    still holds a shape then: the shape is destroyed after the document it belonged to.
    """

    def __init__(self, doc, page, shape):
        self.doc, self.page, self.shape, self.Title = doc, page, shape, t("undo.location")

    def undo(self):
        self._quietly(self.page.remove)

    def redo(self):
        self._quietly(self.page.add)

    def queryClosing(self, event, owner):
        pass

    def notifyClosing(self, event):
        self.doc = self.page = self.shape = None

    def disposing(self, event):
        self.doc = self.page = self.shape = None

    def _quietly(self, do):
        undo = self.doc.UndoManager
        try:
            undo.lock()
        except Exception:
            undo = None
        try:
            do(self.shape)
        finally:
            if undo is not None:
                undo.unlock()


def _compose_location(ctx, doc, page, holder, packs, name, info, params, left, top):
    """The drawing itself. page: where the parts go. holder: the group they are already in, or None to group them here."""
    p = place.complete_location(params)
    made, names = [], []
    font = _font(doc)

    def add(shape, key=None):
        made.append(shape)
        if key:
            names.append((shape, key))
        return shape

    # Areas are drawn last and then moved down to where they belong. A text shape on a page with large polygons takes
    # LibreOffice tens of milliseconds more to lay out, so the names, grid and labels go first: whole-country maps of
    # Indonesia were seconds slower the other way round.
    later = []  # (page index it belongs at, index in made, rings, key, (fill, fill colour, line colour, line width))

    def draw_later(rings, key, look):
        later.append((page.Count, len(made), rings, key, look))
        made.append(None)

    paper = add(_shape(doc, page, "RectangleShape", left, top, WIDTH + 2 * MARGIN, 1000), f"background:{len(info['styles'])}")
    paper.LineStyle = NO_LINE
    colour = PAPER.get(p["background"], 0xFFFFFF)
    if colour is None:
        paper.FillStyle = NO_FILL
    else:
        paper.FillStyle, paper.FillColor = SOLID, colour
    x0, y = left + MARGIN, top + 400
    if p["title"]:
        title = add(_text(doc, page, p["title"], x0, top + 300, WIDTH, 13, bold=True), "title")
        y = top + 300 + title.Size.Height + 300

    target = None
    if p["show"] == "admin":
        target = find_unit(packs, p["iso"], p["level"], p["code"])
        ext = place.extent("admin", p["around"], geometry=target["geometry"])
    elif p["show"] == "point":
        ext = place.extent("point", p["around"], point=p["point"])
    else:
        place.check_box(*p["box"])
        ext = place.extent("box", p["around"], box=p["box"])
    view = place.View(*ext, x0, y, WIDTH)
    fill = add(_shape(doc, page, "RectangleShape", x0, y, WIDTH, view.height), "frame:fill")
    fill.LineStyle, fill.FillStyle, fill.FillColor = NO_LINE, SOLID, OUTSIDE

    lon0, lat0 = view.centre()
    wide, high = view.span()
    seen = (lon0 - wide, lat0 - high, lon0 + wide, lat0 + high)
    units, credits, used, from_world = [], [], [], False
    outlines = _outlines(packs)
    world = core.world()
    for f in world["features"]:  # neighbours without packs on disk: their outline only, drawn first, under the others
        if f["properties"]["key"] in outlines or not place.overlaps(f["properties"]["box"], seen):
            continue
        r = view.rings(f["geometry"])
        if r:
            draw_later(r, f"unit:{f['properties']['code']}", (SOLID, LAND, 0xBDBDBD, 8))
            draw_later(r, f"border:{f['properties']['code']}", (NO_FILL, None, 0x444444, 35))
            units.append((f["properties"], r))
            from_world = True
    for iso, (box, adm0) in outlines.items():
        if not place.overlaps(box, seen):
            continue
        levels = _levels(packs, iso)
        if p["show"] == "admin" and iso == p["iso"]:
            level = max(p["level"], 1)
        else:
            level = place.context_level(view.width / view.scale, levels)
        level = min(level, max(levels))
        drawn = False
        for f in core.pack(packs, iso, level)["features"]:
            r = view.rings(f["geometry"])
            if r:
                draw_later(r, f"unit:{f['properties']['code']}", (SOLID, LAND, 0xBDBDBD, 8))
                units.append((f["properties"], r))
                drawn = True
        if not drawn:
            continue
        for up in range(level - 1, 0, -1):
            for f in core.pack(packs, iso, up)["features"]:
                r = view.rings(f["geometry"])
                if r:
                    draw_later(r, f"border:{f['properties']['code']}", (NO_FILL, None, 0x8C8C8C, 15 + 10 * (up == 1)))
        r = view.rings(adm0["features"][0]["geometry"])
        if r:
            draw_later(r, f"border:{adm0['features'][0]['properties']['code']}", (NO_FILL, None, 0x444444, 35))
        credits.append(_credit(adm0["pack"]))
        used.append(adm0["pack"])
    if from_world and not _credited(world["pack"], used):
        credits.append(_credit(world["pack"]))

    taken = []  # boxes that names must keep clear of: (left, top, right, bottom)

    def box_of(shape):
        return shape.Position.X, shape.Position.Y, shape.Position.X + shape.Size.Width, shape.Position.Y + shape.Size.Height

    if p["north"]:
        taken.append((x0 + WIDTH - 900, y + 200, x0 + WIDTH - 200, y + 1450))
    below = 0  # room under the frame taken by grid labels
    if p["grid"]:
        lines, step = view.grid()
        x1, y1 = x0 + WIDTH, y + view.height
        for axis, v, parts in lines:
            for i, part in enumerate(parts):
                s = add(_polygon(doc, page, [part], "PolyLineShape"), f"grid:{axis}:{v:g}:{i}")
                s.LineColor, s.LineWidth = GRID_LINE, 8
            ends = [pt for part in parts for pt in (part[0], part[-1])]
            if axis == "lon":  # under the frame, where nothing else is
                at = max(ends, key=lambda q: q[1])
                if abs(at[1] - y1) < 5 and x0 + 500 < at[0] < x1 - 500:
                    gl = add(_text(doc, page, place.degrees(v, "lon", step), at[0] - 700, y1 + 40, 1400, 6), f"gridlabel:lon:{v:g}")
                    gl.ParaAdjust, gl.CharColor = uno.Enum("com.sun.star.style.ParagraphAdjust", "CENTER"), GRID_TEXT
                    below = max(below, gl.Size.Height + 40)
            else:  # inside the frame on the left, above its line
                at = min(ends, key=lambda q: q[0])
                if abs(at[0] - x0) < 5 and y + 300 < at[1] < y1 - 300:
                    gl = add(_text(doc, page, place.degrees(v, "lat", step), x0 + 60, at[1] - 280, 1400, 6), f"gridlabel:lat:{v:g}")
                    gl.TextAutoGrowWidth, gl.TextWordWrap = True, False
                    gl.TextHorizontalAdjust = uno.Enum("com.sun.star.drawing.TextHorizontalAdjust", "LEFT")
                    gl.CharColor = GRID_TEXT
                    taken.append(box_of(gl))

    if p["show"] == "admin":
        r = view.rings(target["geometry"])
        if r:
            draw_later(r, "target", (SOLID, RED, DARK_RED, 45))
    elif p["show"] == "box":
        r = view.rings({"type": "Polygon", "coordinates": [place.box_ring(*p["box"])]})
        if r:
            s = add(_polygon(doc, page, list(r) + _shared_corner(later)), "target")  # moves with the areas under it
            s.FillStyle, s.FillColor, s.FillTransparence, s.LineColor, s.LineWidth = SOLID, RED, 85, 0xD00000, 50

    if p["show"] == "point":
        px, py = view.point(*p["point"])
        if p["point_label"]:
            lab = _label(doc, page, px, py, 8, p["point_label"], font)
            lab.CharWeight, lab.CharColor = 150.0, DARK_RED
            lab.setPosition(Point(round(px + 260), round(py - lab.Size.Height / 2)))
            taken.append(box_of(lab))
            point_label = lab
        taken.append((px - 200, py - 200, px + 200, py + 200))

    marks = []  # markers inside the frame: (number, x, y, label). Labels are made now so names keep clear of them
    for i, (lon, lat, text) in enumerate(p["markers"]):
        mx, my = view.point(lon, lat)
        if not (view.box[0] <= mx <= view.box[2] and view.box[1] <= my <= view.box[3]):
            continue
        label = None
        if text:
            label = _label(doc, page, mx, my, 7, "-", font)
            label.TextLeftDistance = label.TextRightDistance = 40
            _relabel(label, text, 7, font)
            label.CharColor = INK
            label.FillStyle, label.FillColor, label.FillTransparence = SOLID, 0xFFFFFF, 25
            if p["marker_symbol"] != "none":  # beside the symbol, on the left when the right side has no room
                w, h = label.Size.Width, label.Size.Height
                lx = mx + 230 if mx + 230 + w <= view.box[2] else mx - 230 - w
                label.setPosition(Point(round(lx), round(my - h / 2)))
            taken.append(box_of(label))
        taken.append((mx - 200, my - 200, mx + 200, my + 200))
        marks.append((i, mx, my, label))

    if p["names"]:
        size = 6
        for props, r in units:
            mine = target is not None and props["code"] == target["properties"]["code"]
            x, yy, room = core.label_spot(r, size * POINT * 1.2)
            s = _label(doc, page, x, yy, size + mine, props["name"], font)
            if mine:
                s.CharWeight = 150.0
                s.CharColor = INK
            else:
                s.CharColor = NAME_INK
            b = box_of(s)
            if not mine and (s.Size.Width > room - size * POINT or any(place.overlaps(b, t) for t in taken)):
                page.remove(s)  # does not fit inside its unit, or would cover a label or the point
                continue
            taken.append(b)
            add(s, f"name:{props['code']}")

    if p["show"] == "point":
        dot = add(_shape(doc, page, "EllipseShape", px - 160, py - 160, 320, 320), "target")
        dot.FillStyle, dot.FillColor, dot.LineColor, dot.LineWidth = SOLID, RED, 0xFFFFFF, 30
        if p["point_label"]:
            add(point_label, "target:label")  # made earlier so names keep clear of it; added now so it lies on top

    ink, r = place.MARKER_COLOURS[p["marker_colour"]][1], 150
    for i, mx, my, label in marks:
        kind = p["marker_symbol"]
        if kind == "circle":
            sym = _shape(doc, page, "EllipseShape", mx - r, my - r, 2 * r, 2 * r)
        elif kind == "square":
            sym = _shape(doc, page, "RectangleShape", mx - r * 0.85, my - r * 0.85, r * 1.7, r * 1.7)
        elif kind == "triangle":
            sym = _polygon(doc, page, [[(mx, my - r * 1.15), (mx + r * 1.1, my + r * 0.8), (mx - r * 1.1, my + r * 0.8)]])
        elif kind == "diamond":
            sym = _polygon(doc, page, [[(mx, my - r * 1.2), (mx + r * 1.2, my), (mx, my + r * 1.2), (mx - r * 1.2, my)]])
        elif kind == "star":
            sym = _polygon(doc, page, [place.star(mx, my, r * 1.45)])
        else:
            sym = None
        if sym is not None:
            sym.FillStyle, sym.FillColor, sym.LineColor, sym.LineWidth = SOLID, ink, 0xFFFFFF, 25
            add(sym, f"marker:{i}")
        if label is not None:
            add(label, f"marker:{i}:label")

    edge = add(_shape(doc, page, "RectangleShape", x0, y, WIDTH, view.height), "frame")
    edge.FillStyle, edge.LineColor, edge.LineWidth = NO_FILL, INK, 20
    if p["north"]:
        back = add(_shape(doc, page, "RectangleShape", x0 + WIDTH - 900, y + 200, 700, 1250), "north:back")
        back.FillStyle, back.FillColor, back.FillTransparence, back.LineStyle = SOLID, 0xFFFFFF, 25, NO_LINE
        _north(doc, page, x0 + WIDTH - 800, y + 300, add)

    yb = y + view.height + 300 + below
    text, length = view.scale_bar()
    if p["scalebar"]:
        bar = add(_shape(doc, page, "RectangleShape", x0 + WIDTH - length, yb, length, 60), "scalebar")
        bar.FillStyle, bar.FillColor, bar.LineStyle = SOLID, 0x333333, NO_LINE
        add(_text(doc, page, text, x0 + WIDTH - length, yb + 100, length, 7), "scalelabel")
    credit = "\n".join(dict.fromkeys(credits)) or t("map.no_boundaries")
    room = WIDTH - (length + 800 if p["scalebar"] else 0)
    yc = yb
    if p["note"]:  # the user's own text, above the credit
        note = add(_text(doc, page, p["note"], x0, yb, room, 7), "note")
        yc = yb + note.Size.Height + 150
    end = add(_text(doc, page, credit, x0, yc, room, 7), "credit")
    paper.setSize(Size(WIDTH + 2 * MARGIN, int(max(yc + end.Size.Height, yb + 500) + 300 - top)))

    corner = _shared_corner(later)
    for k, (z, slot, rings, key, (fill, colour, line, width)) in enumerate(later):
        s = _polygon(doc, page, list(rings) + corner)
        s.FillStyle, s.LineColor, s.LineWidth = fill, line, width
        if colour is not None:
            s.FillColor = colour
        if key == "target":
            s.FillTransparence = 60
        s.ZOrder = z + k  # the shapes before it in later are already in place
        made[slot] = s
        names.append((s, key))

    if holder is None:
        bag = ctx.ServiceManager.createInstanceWithContext("com.sun.star.drawing.ShapeCollection", ctx)
        for s in made:
            bag.add(s)
        group = page.group(bag)
    else:
        group = holder
    names.append((group, name))
    _name_shapes(doc, names, group, t("map.caption.location", title=p["title"] or default_title(packs, p)))
    info["styles"].append({**p, "size": [group.Size.Width, group.Size.Height]})
    return group
