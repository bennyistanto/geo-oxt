"""What LibreOffice loads: the commands, the insert dialog, the right-click entry, and the job that reconnects maps in opened files."""
import json
import traceback
from pathlib import Path
from urllib.parse import parse_qs

import uno
import unohelper
from com.sun.star.awt import XActionListener, XItemListener
from com.sun.star.awt.MessageBoxType import ERRORBOX, INFOBOX
from com.sun.star.beans import PropertyValue
from com.sun.star.lang import XServiceInfo
from com.sun.star.task import XJob, XJobExecutor
from com.sun.star.ui import XContextMenuInterceptor
from com.sun.star.ui.ContextMenuInterceptorAction import EXECUTE_MODIFIED, IGNORED

from locationmaps import calc, core, i18n, place
from locationmaps.i18n import t
from locationmaps.locdialog import ChooserDialog, LocationDialog, ask_and_download, country_list
from locationmaps.settings import SettingsDialog, add_control
from locationmaps.style import parse_limits

EXTENSION = "geo-oxt.locationmaps"
CALC = calc.CALC
LINKS = {}  # keeps the links alive: document id -> [MapLink]


def packs_dir(ctx):
    """Where boundaries are looked for: first the ones added to this computer, then the ones that come with the extension."""
    info = ctx.getByName("/singletons/com.sun.star.deployment.PackageInformationProvider")
    bundled = Path(uno.fileUrlToSystemPath(info.getPackageLocation(EXTENSION))) / "packs"
    try:
        paths = ctx.ServiceManager.createInstanceWithContext("com.sun.star.util.PathSubstitution", ctx)
        added = Path(uno.fileUrlToSystemPath(paths.substituteVariables("$(user)", True))) / "locationmaps" / "packs"
        return [added, bundled]
    except Exception:
        return [bundled]


def catalogue():
    return json.loads((Path(calc.__file__).parent / "catalogue.json").read_text("utf8"))


def one_command(method):
    """A menu command, during which a boundary pack is read only once (core.cached)."""
    def run(self, args):
        with core.cached():
            return method(self, args)
    return run


class MapMenu(unohelper.Base, XContextMenuInterceptor):
    """Adds "Location Map Settings..." on top of the right-click menu of a map."""

    def notifyContextMenuExecute(self, event):
        try:
            chosen = event.Selection.getSelection()
            if chosen is None or not chosen.supportsService("com.sun.star.drawing.ShapeCollection") or calc.selected_map(event.Selection.getModel(), only_selected=True) is None:
                return IGNORED
            menu = event.ActionTriggerContainer
            i18n.follow_office(uno.getComponentContext())
            for i, (kind, values) in enumerate((("ActionTrigger", {"Text": t("menu.settings"), "CommandURL": f"service:{IMPL_SETTINGS}?"}),
                                                ("ActionTriggerSeparator", {}))):
                entry = menu.createInstance(f"com.sun.star.ui.{kind}")
                for k, v in values.items():
                    entry.setPropertyValue(k, v)
                menu.insertByIndex(i, entry)
            return EXECUTE_MODIFIED
        except Exception:
            traceback.print_exc()
            return IGNORED


def offer_settings(doc):
    """Give the window of a document with a map the right-click entry, once."""
    view = doc.CurrentController
    if view is not None:
        view.releaseContextMenuInterceptor(MENU)  # does nothing if it was not there
        view.registerContextMenuInterceptor(MENU)


def remember(doc, links):
    """Keep links alive, and give the window of their document the right-click entry."""
    if links:
        offer_settings(doc)
    LINKS.setdefault(doc.RuntimeUID, []).extend(links)
    for uid in [u for u, ls in LINKS.items() if all(link.closed for link in ls)]:
        del LINKS[uid]  # documents that were closed


# LibreOffice 26.2.4.1 crashes when a Draw or Impress document is closed after a script gave text to its shapes, with or
# without this extension (tdf#174787). 26.8.3.1 does not (checked 2026-12-11). Versions in between were not tried.
DRAWING_SINCE = (26, 8, 3)


def office_version(ctx):
    """The version of LibreOffice, such as "26.8.3.1"."""
    node = PropertyValue()
    node.Name, node.Value = "nodepath", "/org.openoffice.Setup/Product"
    provider = ctx.ServiceManager.createInstanceWithContext("com.sun.star.configuration.ConfigurationProvider", ctx)
    return provider.createInstanceWithArguments("com.sun.star.configuration.ConfigurationAccess", (node,)).ooSetupVersionAboutBox


def current_doc(ctx, missing):
    """The document in front, if maps can go in it. Otherwise say why not (missing: the text for no such document) and
    return None."""
    doc = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx).getCurrentComponent()
    kind = calc.app(doc)
    if kind is None:
        message(ctx, t(missing), INFOBOX)
        return None
    if kind == calc.DRAWING:
        version = office_version(ctx)
        if tuple(int(n) for n in version.split(".")[:3]) < DRAWING_SINCE:
            message(ctx, t("message.drawing_needs_newer", needed=".".join(map(str, DRAWING_SINCE)), version=version), INFOBOX)
            return None
    return doc


def message(ctx, text, kind=ERRORBOX):
    toolkit = ctx.ServiceManager.createInstanceWithContext("com.sun.star.awt.Toolkit", ctx)
    desktop = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
    frame = desktop.getCurrentFrame()
    if frame is None:  # started by a script without an active window
        return print(text)
    toolkit.createMessageBox(frame.getContainerWindow(), kind, 1, t("message.title"), text).execute()


class InsertDialog(unohelper.Base, XItemListener, XActionListener):
    """Country, level, area and column header. Countries not on this computer can be downloaded from here."""

    ROWS = (("country", "thematic.country", "ListBox"), ("level", "thematic.level", "ListBox"), ("area", "thematic.area", "ListBox"),
            ("header", "thematic.column", "Edit"))

    def __init__(self, ctx, packs, catalogue):
        self.ctx, self.packs, self.catalogue, self.ok = ctx, packs, catalogue, False
        new = ctx.ServiceManager.createInstanceWithContext
        model = new("com.sun.star.awt.UnoControlDialogModel", ctx)
        model.Title, model.Width, model.Height = t("thematic.title"), 200, 98
        for i, (name, label, kind) in enumerate(self.ROWS):
            add_control(model, "FixedText", f"{name}_label", 8, 10 + 17 * i, 52, 10, Label=t(label))
            extra = {"Dropdown": True, "LineCount": 15} if kind == "ListBox" else {"Text": t("table.value")}
            add_control(model, kind, name, 62, 8 + 17 * i, 130, 13, TabIndex=i, **extra)
        add_control(model, "Button", "download", 8, 78, 70, 14, Label=t("button.download"), TabIndex=6)
        add_control(model, "Button", "ok", 88, 78, 50, 14, Label=t("button.insert"), DefaultButton=True, TabIndex=4)
        add_control(model, "Button", "cancel", 142, 78, 50, 14, Label=t("button.cancel"), PushButtonType=2, TabIndex=5)
        self.dialog = new("com.sun.star.awt.UnoControlDialog", ctx)
        self.dialog.setModel(model)
        self.dialog.createPeer(new("com.sun.star.awt.Toolkit", ctx), None)  # before filling the lists, or they look empty
        self.get = self.dialog.getControl
        self._fill_countries(None)
        self.get("country").addItemListener(self)
        self.get("level").addItemListener(self)
        self.get("download").addActionListener(self)
        self.get("ok").setActionCommand("ok")
        self.get("ok").addActionListener(self)

    def _fill_countries(self, chosen):
        self.available = core.countries(self.packs)
        items = country_list(self.catalogue, self.packs, self.available)
        self.isos = [i for i, _ in items]
        if chosen not in self.isos:  # start on a country that is here
            chosen = next((i for i in self.isos if i in self.available), self.isos[0] if self.isos else None)
        box = self.get("country")
        box.removeItems(0, box.getItemCount())
        box.addItems(tuple(text for _, text in items), 0)
        box.selectItemPos(self.isos.index(chosen) if chosen in self.isos else 0, True)
        self._fill_country()

    def _iso(self):
        return self.isos[max(0, self.get("country").getSelectedItemPos())] if self.isos else None

    def _country(self):
        return self.available.get(self._iso())

    def _fill_country(self):
        c = self._country()
        if c is None:
            levels = areas = [t("thematic.download_first")]
        else:
            levels = [t("thematic.level_item", n=n, count=count) for n, count in sorted(c["levels"].items())]
            areas = [t("thematic.whole_country")] + [a[1] for a in c["areas"]]
        for name, items in (("level", levels), ("area", areas)):
            box = self.get(name)
            box.removeItems(0, box.getItemCount())
            box.addItems(tuple(items), 0)
            box.selectItemPos(0, True)
        here = c is not None
        self.get("level").setEnable(here)
        self.get("ok").setEnable(bool(self._iso()))  # Insert asks to download a country that is not here
        self.get("download").setVisible(not here and bool(self._iso()))
        if here:
            self._area_allowed()
        else:
            self.get("area").setEnable(False)

    def _level(self):
        return sorted(self._country()["levels"])[max(0, self.get("level").getSelectedItemPos())]

    def _area_allowed(self):
        """One adm1 area split by adm1 is a single shape, so the choice starts at adm2."""
        ok = self._level() > 1
        if not ok:
            self.get("area").selectItemPos(0, True)
        self.get("area").setEnable(ok)

    def itemStateChanged(self, event):
        if event.Source == self.get("country"):
            self._fill_country()
        elif self._country() is not None:
            self._area_allowed()

    def actionPerformed(self, event):
        iso = self._iso()
        if self._country() is None:
            if not ask_and_download(self.ctx, self.dialog.getPeer(), self.catalogue, self.packs, [iso]):
                return
            self._fill_countries(iso)
            if event.ActionCommand != "ok":
                return  # Download: stay, so a level and an area can be chosen
        if event.ActionCommand == "ok" and self._country() is not None:
            self.ok = True
            self.dialog.endExecute()

    def disposing(self, event):
        pass

    def choice(self):
        pos = self.get("area").getSelectedItemPos()
        return {"iso": self._iso(), "level": self._level(),
                "area": self._country()["areas"][pos - 1][0] if pos > 0 else None,
                "header": self.get("header").getText().strip() or t("table.value")}

    def run(self):
        try:
            self.dialog.execute()
            return self.choice() if self.ok else None
        finally:
            self.dialog.dispose()


def insert(ctx, doc, iso, level, area=None, header=None):
    """Add a sheet with the table and map, as one undo step."""
    packs = packs_dir(ctx)
    info = core.countries(packs).get(iso)
    if info is None:
        name = catalogue().get("countries", {}).get(iso, {}).get("name", iso.upper())
        raise ValueError(t("download.needed", name=name))
    base =f"{dict(info['areas'])[area] if area else info['name']} adm{level}"
    base = "".join(" " if c in "[]*?:/\\'" else c for c in base)
    name, n = base, 2
    while doc.Sheets.hasByName(name):
        name, n = f"{base} ({n})", n + 1
    undo = doc.UndoManager
    undo.enterUndoContext(t("undo.insert"))
    try:
        doc.Sheets.insertNewByName(name, doc.Sheets.Count)
        sheet = doc.Sheets.getByName(name)
        link = calc.insert_map(ctx, doc, sheet, packs, iso, level, header, area)
    finally:
        undo.leaveUndoContext()
    remember(doc, [link])
    view = doc.CurrentController
    if view is not None:
        view.setActiveSheet(sheet)
        view.select(sheet.getCellByPosition(link.range.Columns.Count - 1, 1))


def location_from(text, params):
    """Location map settings from a macro, on top of the given ones. For example
    "show=point&lat=-15.4167&lon=28.2833&around=50&point_label=Lusaka", "show=admin&iso=zmb&level=2&code=ZM101001",
    "show=box&box=27.5,-16,29,-15&around=2" or "north=0&grid=0&title=Study area".
    Markers: "markers=-15.42,28.28,Lusaka|-12.97,28.64,Ndola&marker_symbol=star&marker_colour=black&note=Sources: ...".
    """
    p = dict(params)
    lon, lat = p.get("point", place.LOCATION["point"])
    for k, v in parse_qs(text, keep_blank_values=True).items():
        v = v[0]
        if k == "lat":
            lat = place.parse_coord(v, "lat")
        elif k == "lon":
            lon = place.parse_coord(v, "lon")
        elif k == "box":
            p["box"] = [float(x) for x in v.split(",")]
        elif k == "markers":  # markers=-15.42,28.28,Lusaka|-12.97,28.64,Ndola
            p["markers"] = place.parse_markers(v.replace("|", "\n"))
        elif k in ("scalebar", "north", "grid", "names"):
            p[k] = v.lower() in ("1", "true")
        elif k in ("level", "around"):
            p[k] = float(v)
        else:
            p[k] = v
    p["point"] = [lon, lat]
    return place.complete_location(p)


def insert_location(ctx, doc, params):
    """Draw a location map: in Calc on the current sheet at the selected cell, in Writer at the cursor, in Draw and Impress
    in the middle of the current page. One undo step."""
    packs = packs_dir(ctx)
    if params["show"] == "admin" and not params.get("code"):
        params["code"] = core.pack(packs, params["iso"], params["level"])["features"][0]["properties"]["code"]
    if "title" not in params:
        params["title"] = calc.default_title(packs, place.complete_location(params))
    view = doc.CurrentController
    x, y = 1000, 1000  # outside Calc the map is moved once drawn
    if doc.supportsService(CALC):
        sheet = view.ActiveSheet
        try:
            at = view.Selection.Position
        except AttributeError:
            at = sheet.getCellByPosition(1, 1).Position
        x, y = at.X, at.Y
    undo = doc.UndoManager
    undo.enterUndoContext(t("undo.insert"))
    try:
        name = calc.insert_location(ctx, doc, calc.current_page(doc), packs, params, x, y)
    finally:
        undo.leaveUndoContext()
    offer_settings(doc)
    return name


class InsertCommand(unohelper.Base, XJobExecutor, XServiceInfo):
    """Insert > Location Map. A macro can skip the dialogs: trigger("iso=zmb&level=2&area=ZM105&header=Cases") inserts a
    thematic map (Calc only), trigger("show=point&lat=-15.4167&lon=28.2833") a location map (see location_from)."""

    def __init__(self, ctx):
        self.ctx = ctx

    @one_command
    def trigger(self, args):
        try:
            i18n.follow_office(self.ctx)
            doc = current_doc(self.ctx, "message.open_document")
            if doc is None:
                return
            in_calc = doc.supportsService(CALC)
            q = {k: v[0] for k, v in parse_qs(args or "").items()}
            if "show" in q:
                p = location_from(args, {"show": q["show"]})
                if "title" in q:
                    p["title"] = q["title"]
                else:
                    p.pop("title")
                return insert_location(self.ctx, doc, p)
            if "iso" in q:
                if not in_calc:
                    return message(self.ctx, t("message.thematic_calc_only"), INFOBOX)
                choice = {"iso": q["iso"], "level": int(q["level"]), "area": q.get("area"), "header": q.get("header") or t("table.value")}
            else:
                kind = ChooserDialog(self.ctx, thematic=in_calc).run()
                if kind is None:
                    return
                if kind != "thematic":
                    p = LocationDialog(self.ctx, t("location.title.insert"), packs_dir(self.ctx), catalogue(), {"show": kind}).run()
                    return p and insert_location(self.ctx, doc, p)
                choice = InsertDialog(self.ctx, packs_dir(self.ctx), catalogue()).run()
            if choice:
                insert(self.ctx, doc, **choice)
        except Exception as exc:
            traceback.print_exc()
            message(self.ctx, f"{t('message.insert_failed')}\n\n{type(exc).__name__}: {exc}")

    def getImplementationName(self):
        return IMPL_INSERT

    def supportsService(self, name):
        return name in self.getSupportedServiceNames()

    def getSupportedServiceNames(self):
        return (IMPL_INSERT,)


def link_of(doc, name):
    """The live link of a map. A file opened before the extension was ready is connected now."""
    for _ in range(2):
        for link in LINKS.get(doc.RuntimeUID, []):
            if link.name == name and not link.closed and link.group is not None:
                return link
        known = {link.name for link in LINKS.get(doc.RuntimeUID, [])}
        remember(doc, [link for link in calc.reconnect(doc, known)])
    return None


def style_from(text, style):
    """Settings from a macro, on top of the current ones. For example "symbology=graduated&classes=7&palette=YlOrRd" or "column=Cases 2024".

    "divide=Population&per=100000" maps cases per 100,000 people, "labels=both&label_size=7" writes names and values.
    """
    for k, v in parse_qs(text, keep_blank_values=True).items():
        v = v[0]
        style[k] = {"classes": int, "middle": float, "reverse": lambda x: x in ("1", "true"), "limits": parse_limits,
                    "colour": lambda x: int(x.lstrip("#"), 16), "column_index": int, "divide_index": int, "per": int,
                    "label_size": int, "label_fit": lambda x: x in ("1", "true"), "north": lambda x: x in ("1", "true"),
                    "neighbours": lambda x: x in ("1", "true"),
                    "scalebar": lambda x: x in ("1", "true")}.get(k, str)(v)
    if str(style.get("divide", "")).lower() == "none":  # divide=none stops dividing
        style["divide"] = style["divide_index"] = None
    return style


class SettingsCommand(unohelper.Base, XJobExecutor, XServiceInfo):
    """Insert > Location Map Settings, the toolbar button and the right-click entry."""

    def __init__(self, ctx):
        self.ctx = ctx

    @one_command
    def trigger(self, args):
        try:
            i18n.follow_office(self.ctx)
            doc = current_doc(self.ctx, "message.open_map_first")
            if doc is None:
                return
            group = calc.selected_map(doc)
            where = group is not None and calc.location_of(doc, group)
            if where:
                packs = packs_dir(self.ctx)
                p = location_from(args, where) if args else LocationDialog(self.ctx, t("location.title.settings"), packs, catalogue(), where, t("button.ok")).run()
                if p and p != where:
                    calc.relocate(self.ctx, doc, group, packs, p)
                return
            link = group is not None and doc.supportsService(CALC) and link_of(doc, calc.name_of(group))
            if not link:
                return message(self.ctx, t("message.select_map"), INFOBOX)

            def apply(style):
                calc.restyle(self.ctx, link, packs_dir(self.ctx), style)

            if args:
                return apply(style_from(args, dict(link.style)))
            SettingsDialog(self.ctx, t("location.title.settings"), link.columns(), link.cells, link.style,
                           link.column(), apply).run()
        except Exception as exc:
            traceback.print_exc()
            message(self.ctx, f"{t('message.settings_failed')}\n\n{type(exc).__name__}: {exc}")

    def getImplementationName(self):
        return IMPL_SETTINGS

    def supportsService(self, name):
        return name in self.getSupportedServiceNames()

    def getSupportedServiceNames(self):
        return (IMPL_SETTINGS,)


class ReconnectJob(unohelper.Base, XJob, XServiceInfo):
    """Runs when a document has been opened. Must never disturb opening a file, so errors only go to the console."""

    def __init__(self, ctx):
        self.ctx = ctx

    def execute(self, args):
        try:
            env = {v.Name: v.Value for a in args if a.Name == "Environment" for v in a.Value}
            doc = env.get("Model")
            if doc is not None and doc.supportsService(CALC):
                i18n.follow_office(self.ctx)  # maps repaint from now on, with legends in the user's language
                links = calc.reconnect(doc)
                if links:
                    remember(doc, links)
            if doc is not None and calc.has_map(doc):
                offer_settings(doc)
        except Exception:
            traceback.print_exc()
        return ()

    def getImplementationName(self):
        return IMPL_RECONNECT

    def supportsService(self, name):
        return name in self.getSupportedServiceNames()

    def getSupportedServiceNames(self):
        return (IMPL_RECONNECT, "com.sun.star.task.Job")


MENU = MapMenu()
IMPL_INSERT = "geooxt.locationmaps.Insert"
IMPL_SETTINGS = "geooxt.locationmaps.Settings"
IMPL_RECONNECT = "geooxt.locationmaps.Reconnect"
g_ImplementationHelper = unohelper.ImplementationHelper()
g_ImplementationHelper.addImplementation(InsertCommand, IMPL_INSERT, (IMPL_INSERT,))
g_ImplementationHelper.addImplementation(SettingsCommand, IMPL_SETTINGS, (IMPL_SETTINGS,))
g_ImplementationHelper.addImplementation(ReconnectJob, IMPL_RECONNECT, (IMPL_RECONNECT, "com.sun.star.task.Job"))
