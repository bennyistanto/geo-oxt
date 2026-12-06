"""The first question (what to map) and the dialog for location maps: an admin area, a coordinate or a box."""
import math
from urllib.parse import urlparse

import uno
import unohelper
from com.sun.star.awt import XActionListener, XItemListener, XTextListener

from . import core, download, place
from .i18n import t
from .settings import PAPER, add_control

CHOICES = ("admin", "point", "box", "thematic")  # the texts are chooser.<choice> and chooser.<choice>.text
DEPTH = 4  # admin levels the dialog has room for


def _dialog(ctx, model):
    new = ctx.ServiceManager.createInstanceWithContext
    dialog = new("com.sun.star.awt.UnoControlDialog", ctx)
    dialog.setModel(model)
    dialog.createPeer(new("com.sun.star.awt.Toolkit", ctx), None)  # before filling the lists, or they look empty
    return dialog


def ask_and_download(ctx, parent, catalogue, packs, isos):
    """Say what is about to be downloaded, how big it is and where it goes; download only if the person agrees.

    parent: the window to show the questions over. True when everything was downloaded.
    """
    folder = core.folders(packs)[0]  # the user's own folder comes first
    names = ", ".join(download.countries(catalogue)[i]["name"] for i in isos)
    total = download.size(catalogue, packs, isos)
    toolkit = ctx.ServiceManager.createInstanceWithContext("com.sun.star.awt.Toolkit", ctx)
    box = uno.Enum("com.sun.star.awt.MessageBoxType", "QUERYBOX")
    buttons = (uno.getConstantByName("com.sun.star.awt.MessageBoxButtons.BUTTONS_YES_NO")
               | uno.getConstantByName("com.sun.star.awt.MessageBoxButtons.DEFAULT_BUTTON_YES"))
    text = t("download.ask", names=names, host=urlparse(catalogue["packs"]["base_url"]).netloc, mb=download.megabytes(total), folder=str(folder))
    if toolkit.createMessageBox(parent, box, buttons, t("download.title"), text).execute() != uno.getConstantByName(
            "com.sun.star.awt.MessageBoxResults.YES"):
        return False
    try:
        download.fetch(catalogue, packs, isos, folder)
        return True
    except Exception as exc:
        error = uno.Enum("com.sun.star.awt.MessageBoxType", "ERRORBOX")
        toolkit.createMessageBox(parent, error, 1, t("download.title"), f"{t('download.failed')}\n\n{exc}").execute()
        return False


def search_box(p):
    """(west, south, east, north) of a point map or a box map, to find the countries under it."""
    if p["show"] == "point":
        lon, lat = p["point"]
        half = p["around"] / 2 / 111.32
        return lon - half / max(math.cos(math.radians(lat)), 0.1), lat - half, lon + half / max(math.cos(math.radians(lat)), 0.1), lat + half
    return tuple(p["box"])


def country_list(catalogue, packs, on_disk):
    """[(iso, text)] of every country, by name: those not on this computer say how much they are to download."""
    names = {i: c["name"] for i, c in download.countries(catalogue).items()}
    names.update({i: c["name"] for i, c in on_disk.items()})
    out = []
    for iso in sorted(names, key=lambda i: names[i]):
        need = download.size(catalogue, packs, [iso]) if iso not in on_disk else 0
        out.append((iso, t("location.country_download", name=names[iso], mb=download.megabytes(need)) if need else names[iso]))
    return out


class ChooserDialog(unohelper.Base, XActionListener):
    """What would you like to map? One button per kind of map."""

    def __init__(self, ctx, thematic=True):
        """thematic: whether a thematic map can be made here (in Calc only)."""
        self.picked = None
        model = ctx.ServiceManager.createInstanceWithContext("com.sun.star.awt.UnoControlDialogModel", ctx)
        model.Title, model.Width = t("chooser.title"), 250
        add_control(model, "FixedText", "question", 8, 8, 234, 10, Label=t("chooser.question"))
        y = 24
        for i, key in enumerate(CHOICES):
            ok = thematic or key != "thematic"
            add_control(model, "Button", key, 8, y, 80, 14, Label=t(f"chooser.{key}"), TabIndex=i, DefaultButton=i == 0, Enabled=ok)
            add_control(model, "FixedText", f"{key}_text", 94, y + 1, 150, 20,
                        Label=t(f"chooser.{key}.text") if ok else t("chooser.thematic.elsewhere"), MultiLine=True, Enabled=ok)
            y += 24
        add_control(model, "Button", "cancel", 192, y + 4, 50, 14, Label=t("button.cancel"), PushButtonType=2, TabIndex=10)
        model.Height = y + 24
        self.dialog = _dialog(ctx, model)
        for key in CHOICES:
            self.dialog.getControl(key).setActionCommand(key)
            self.dialog.getControl(key).addActionListener(self)

    def actionPerformed(self, event):
        self.picked = event.ActionCommand
        self.dialog.endExecute()

    def disposing(self, event):
        pass

    def run(self):
        try:
            self.dialog.execute()
            return self.picked
        finally:
            self.dialog.dispose()


class LocationDialog(unohelper.Base, XItemListener, XTextListener, XActionListener):
    """Settings of a location map. run() returns them, or None when cancelled."""

    def __init__(self, ctx, title, packs, catalogue, params, ok_label=None):
        self.ctx, self.packs, self.catalogue = ctx, packs, catalogue
        self.countries = core.countries(packs)
        self.units, self.lists, self.busy, self.result, self.wanted = {}, {}, True, None, []
        p = self.params = place.complete_location(params)
        if p["iso"] not in self.countries and p["iso"] not in download.countries(catalogue) and self.countries:
            p["iso"] = sorted(self.countries, key=lambda i: self.countries[i]["name"])[0]
        self.auto_title = not p["title"]
        model = self.model = ctx.ServiceManager.createInstanceWithContext("com.sun.star.awt.UnoControlDialogModel", ctx)
        model.Title, model.Width = title, 250
        rows = [("show", t("location.show"), "ListBox", 8)]
        rows += [("country", t("location.country"), "ListBox", 28)]
        rows += [(f"lvl{n}", t("location.level", n=n), "ListBox", 28 + 17 * n) for n in range(1, DEPTH + 1)]
        rows += [(k, t(f"location.{k}"), "Edit", 28 + 17 * i) for i, k in enumerate(("lat", "lon", "point_label"))]
        rows += [(k, t(f"location.{k.split('_')[0]}"), "Edit", 28 + 17 * i) for i, k in enumerate(("west", "south", "east", "north_edge"))]
        y = 28 + 17 * (DEPTH + 1) + 6
        rows += [(k, t(f"location.{k}"), kind, y + 17 * i) for i, (k, kind) in enumerate((("around", "ListBox"), ("title", "Edit"), ("background", "ListBox")))]
        for i, (name, label, kind, yy) in enumerate(rows):
            add_control(model, "FixedText", f"{name}_label", 8, yy + 2, 62, 10, Label=label)
            extra = {"Dropdown": True, "LineCount": 20} if kind == "ListBox" else {}
            add_control(model, kind, name, 72, yy, 170, 13, TabIndex=i, **extra)
        add_control(model, "FixedText", "markers_label", 8, y + 53, 62, 10, Label=t("location.markers"))
        add_control(model, "Edit", "markers", 72, y + 51, 170, 40, MultiLine=True, VScroll=True, TabIndex=12)
        add_control(model, "FixedText", "marker_style_label", 8, y + 97, 62, 10, Label=t("location.marker_style"))
        add_control(model, "ListBox", "marker_symbol", 72, y + 95, 84, 13, Dropdown=True, LineCount=10, TabIndex=13)
        add_control(model, "ListBox", "marker_colour", 158, y + 95, 84, 13, Dropdown=True, LineCount=10, TabIndex=14)
        add_control(model, "FixedText", "map_note_label", 8, y + 114, 62, 10, Label=t("location.note"))
        add_control(model, "Edit", "map_note", 72, y + 112, 170, 26, MultiLine=True, VScroll=True, TabIndex=15)
        y += 144
        for i, (name, key) in enumerate((("scalebar", "scalebar"), ("north", "north_arrow"), ("grid", "grid"), ("names", "names"))):
            add_control(model, "CheckBox", name, 72 + 85 * (i % 2), y + 14 * (i // 2), 84, 12, Label=t(f"location.{key}"), TabIndex=20 + i)
        y += 32
        add_control(model, "FixedText", "note", 8, y, 180, 20, MultiLine=True)
        add_control(model, "Button", "download", 192, y, 50, 14, Label=t("button.download"), TabIndex=29)
        for name, key in (("lat", "lat"), ("lon", "lon"), ("point_label", "point_label"), ("title", "title"), ("markers", "markers"), ("map_note", "note")):
            model.getByName(name).HelpText = t(f"location.help.{key}")
        add_control(model, "Button", "ok", 138, y + 24, 50, 14, Label=ok_label or t("button.insert"), DefaultButton=True, TabIndex=30)
        add_control(model, "Button", "cancel", 192, y + 24, 50, 14, Label=t("button.cancel"), PushButtonType=2, TabIndex=31)
        model.Height = y + 44
        self.dialog = _dialog(ctx, model)
        self.get = self.dialog.getControl

        self._fill("show", list(place.KINDS), [t(v) for v in place.KINDS.values()], p["show"])
        self._fill_countries(p["iso"])
        self._fill("background", list(PAPER), [t(v) for v in PAPER.values()], p["background"])
        for name in ("scalebar", "north", "grid", "names"):
            self.get(name).setState(int(p[name]))
        lon, lat = p["point"]
        self.get("lat").setText(f"{lat:.6g}")
        self.get("lon").setText(f"{lon:.6g}")
        self.get("point_label").setText(p["point_label"])
        for k, v in zip(("west", "south", "east", "north_edge"), p["box"]):
            self.get(k).setText(f"{v:.6g}")
        self.get("title").setText(p["title"])
        self.get("markers").setText(place.markers_text(p["markers"]))
        self.get("map_note").setText(p["note"])
        self._fill("marker_symbol", list(place.SYMBOLS), [t(v) for v in place.SYMBOLS.values()], p["marker_symbol"])
        self._fill("marker_colour", list(place.MARKER_COLOURS), [t(v[0]) for v in place.MARKER_COLOURS.values()], p["marker_colour"])
        self._fill_levels(path=self._path(p))
        self._update()
        for name in ("show", "country", "around", "background", "marker_symbol", "marker_colour") + tuple(f"lvl{n}" for n in range(1, DEPTH + 1)):
            self.get(name).addItemListener(self)
        for name in ("lat", "lon", "point_label", "west", "south", "east", "north_edge", "title", "markers", "map_note"):
            self.get(name).addTextListener(self)
        self.get("ok").addActionListener(self)
        self.get("download").setActionCommand("download")
        self.get("download").addActionListener(self)
        self.busy = False

    # Lists

    def _fill(self, name, keys, texts, chosen):
        box, m = self.get(name), self.model.getByName(name)
        if self.lists.get(name) != (keys, texts):
            m.removeAllItems()
            for i, text in enumerate(texts):
                m.insertItemText(i, text)
            self.lists[name] = (keys, texts)
        box.selectItemPos(keys.index(chosen) if chosen in keys else 0, True)

    def _fill_countries(self, chosen):
        items = country_list(self.catalogue, self.packs, self.countries)
        self._fill("country", [i for i, _ in items], [text for _, text in items], chosen)

    def _chosen(self, name):
        keys = self.lists[name][0]
        return keys[max(0, self.get(name).getSelectedItemPos())] if keys else None

    def _iso(self):
        return self._chosen("country")

    def _units(self, iso, level):
        """[(code, name, parent codes)] of one level, by name."""
        key = (iso, level)
        if key not in self.units:
            feats = core.pack(self.packs, iso, level)["features"]
            self.units[key] = sorted(((f["properties"]["code"], f["properties"]["name"],
                                       {n: f["properties"].get(f"adm{n}_code") for n in range(level)}) for f in feats), key=lambda u: u[1])
        return self.units[key]

    def _path(self, p):
        """The codes chosen at each level for the unit in the settings: {level: code}."""
        if p["show"] != "admin" or not p["code"] or p["level"] < 1 or p["level"] not in self.countries.get(p["iso"], {}).get("levels", {}):
            return {}
        unit = next((u for u in self._units(p["iso"], p["level"]) if u[0] == p["code"]), None)
        if unit is None:
            return {}
        return {**{n: c for n, c in unit[2].items() if n >= 1}, p["level"]: unit[0]}

    def _fill_levels(self, path=None):
        """One list per level, holding the units inside the one chosen above it."""
        iso = self._iso()
        info = self.countries.get(iso, {"levels": {}, "name": ""})
        names = place.level_names(self.catalogue, iso, info["levels"])
        path = {} if path is None else path
        above, above_name = None, info["name"]
        for n in range(1, DEPTH + 1):
            box = f"lvl{n}"
            have = n in info["levels"]
            self.get(f"{box}_label").setText(names[n].split(" (")[0] if have else t("location.level", n=n))
            self.model.getByName(box).HelpText = names[n] if have else t("location.no_level", n=n)
            if not have or (n > 1 and above is None):
                self._fill(box, [None], [t("location.whole", name=above_name) if have else t("location.not_available")], None)
                self.get(box).setEnable(False)
                above = None
                continue
            units = [u for u in self._units(iso, n) if n == 1 or u[2].get(n - 1) == above]
            chosen = path.get(n, self._chosen(box) if box in self.lists else None)
            self._fill(box, [None] + [u[0] for u in units], [t("location.whole", name=above_name)] + [u[1] for u in units], chosen)
            self.get(box).setEnable(True)
            above = self._chosen(box)
            above_name = next((u[1] for u in units if u[0] == above), above_name)

    def _target(self):
        """(level, code, [names from the unit up to the country]) of the chosen area."""
        iso = self._iso()
        names, level, code = [self.countries[iso]["name"]], 0, None
        for n in range(1, DEPTH + 1):
            c = self._chosen(f"lvl{n}")
            if c is None:
                break
            level, code = n, c
            names.insert(0, next(u[1] for u in self._units(iso, n) if u[0] == c))
        if code is None:
            code = core.pack(self.packs, iso, 0)["features"][0]["properties"]["code"]
        return level, code, names

    # Reading and checking

    def _read(self):
        """The settings as they stand. Raises ValueError with a message."""
        p = dict(self.params)
        p["show"] = self._chosen("show")
        p["background"] = self._chosen("background")
        for name in ("scalebar", "north", "grid", "names"):
            p[name] = bool(self.get(name).getState())
        p["title"] = self.get("title").getText().strip()
        p["point_label"] = self.get("point_label").getText().strip()
        p["note"] = self.get("map_note").getText().strip()
        p["marker_symbol"], p["marker_colour"] = self._chosen("marker_symbol"), self._chosen("marker_colour")
        p["markers"] = place.parse_markers(self.get("markers").getText())
        p["around"] = self._chosen("around") if self.lists.get("around", ([], []))[0] == list(place.AROUND[p["show"]]) else p["around"]
        if p["show"] == "admin":
            p["iso"] = self._iso()
            if p["iso"] not in self.countries:
                raise ValueError(t("download.needed", name=download.countries(self.catalogue)[p["iso"]]["name"]))
            p["level"], p["code"], _ = self._target()
        elif p["show"] == "point":
            p["point"] = [place.parse_coord(self.get("lon").getText(), "lon"), place.parse_coord(self.get("lat").getText(), "lat")]
        else:
            box = [place.parse_coord(self.get(k).getText(), axis) for k, axis in
                   (("west", "lon"), ("south", "lat"), ("east", "lon"), ("north_edge", "lat"))]
            place.check_box(*box)
            p["box"] = box
        return p

    def _auto_title(self, p):
        if p["show"] == "admin":
            return ", ".join(self._target()[2])
        if p["show"] == "point":
            return p["point_label"] or place.point_title(*p["point"])
        return t("map.area_of_interest")

    def _update(self):
        show = self._chosen("show")
        sections = {"admin": ["country"] + [f"lvl{n}" for n in range(1, DEPTH + 1)], "point": ["lat", "lon", "point_label"],
                    "box": ["west", "south", "east", "north_edge"]}
        for kind, names in sections.items():
            for name in names:
                self.get(name).setVisible(kind == show)
                self.get(f"{name}_label").setVisible(kind == show)
        around = self.params["around"] if self.lists.get("around", ([], []))[0] != list(place.AROUND[show]) else self._chosen("around")
        if around not in place.AROUND[show]:
            around = 50 if show == "point" else 2
        self._fill("around", list(place.AROUND[show]), [place.around_text(show, z) for z in place.AROUND[show]], around)
        self._offer(None)
        if show == "admin" and self._iso() not in self.countries:  # Insert asks to download it first
            iso = self._iso()
            self._offer([iso])
            return self._valid(True, t("download.note", names=download.countries(self.catalogue)[iso]["name"],
                                       mb=download.megabytes(download.size(self.catalogue, self.packs, [iso]))))
        try:
            p = self._read()
        except ValueError as exc:
            self._valid(False, str(exc))
            return
        if self.auto_title:
            self.get("title").setText(self._auto_title(p))
            p["title"] = self.get("title").getText().strip()
        self.params = p
        note = ""
        if show != "admin":
            under = [i for i in download.overlapping(self.catalogue, search_box(p))[:3] if download.missing(self.catalogue, self.packs, i)]
            if under:
                self._offer(under)
                note = t("download.note", names=", ".join(download.countries(self.catalogue)[i]["name"] for i in under),
                         mb=download.megabytes(download.size(self.catalogue, self.packs, under)))
            elif not self.countries:
                note = t("location.no_boundaries")
        self._valid(True, note)

    def _offer(self, isos):
        """Show the Download button for these countries, or hide it."""
        self.wanted = isos or []
        self.get("download").setVisible(bool(self.wanted))

    def _download(self):
        """Ask, download and show the new boundaries. True when they are here."""
        if not ask_and_download(self.ctx, self.dialog.getPeer(), self.catalogue, self.packs, self.wanted):
            return False
        self.countries, self.units = core.countries(self.packs), {}
        self.busy = True
        try:
            self._fill_countries(self._iso())
            self._fill_levels(path={})
            self._update()
        finally:
            self.busy = False
        return True

    def _valid(self, ok, note):
        self.get("note").setText(note)
        self.get("ok").setEnable(ok)

    def itemStateChanged(self, event):
        if self.busy:
            return
        self.busy = True
        try:
            if event.Source == self.get("country"):
                self._fill_levels(path={})
            elif any(event.Source == self.get(f"lvl{n}") for n in range(1, DEPTH + 1)):
                self._fill_levels()
            self._update()
        finally:
            self.busy = False

    def textChanged(self, event):
        if self.busy:
            return
        self.busy = True
        try:
            if event.Source == self.get("title"):
                self.auto_title = False
            self._update()
        finally:
            self.busy = False

    def actionPerformed(self, event):
        if event.ActionCommand == "download":
            return self._download()
        if self._chosen("show") == "admin" and self._iso() not in self.countries and not self._download():
            return  # an admin area needs its boundaries: stay in the window when they were not downloaded
        try:
            self.result = place.complete_location(self._read())
        except ValueError as exc:
            return self._valid(False, str(exc))
        self.dialog.endExecute()

    def disposing(self, event):
        pass

    def run(self):
        try:
            self.dialog.execute()
            return self.result
        finally:
            self.dialog.dispose()
