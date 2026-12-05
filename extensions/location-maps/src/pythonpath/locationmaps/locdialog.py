"""The first question (what to map) and the dialog for location maps: an admin area, a coordinate or a box."""
import unohelper
from com.sun.star.awt import XActionListener, XItemListener, XTextListener

from . import core, place
from .settings import PAPER, add_control

CHOICES = (("admin", "An admin area", "A province, district or smaller area, shown in red among its neighbours"),
           ("point", "A coordinate", "A point from its latitude and longitude"),
           ("box", "A bounding box", "A rectangle from its west, south, east and north edges"),
           ("thematic", "A thematic map", "Units coloured by values you type in a table"))
DEPTH = 4  # admin levels the dialog has room for


def _dialog(ctx, model):
    new = ctx.ServiceManager.createInstanceWithContext
    dialog = new("com.sun.star.awt.UnoControlDialog", ctx)
    dialog.setModel(model)
    dialog.createPeer(new("com.sun.star.awt.Toolkit", ctx), None)  # before filling the lists, or they look empty
    return dialog


class ChooserDialog(unohelper.Base, XActionListener):
    """What would you like to map? One button per kind of map."""

    def __init__(self, ctx):
        self.picked = None
        model = ctx.ServiceManager.createInstanceWithContext("com.sun.star.awt.UnoControlDialogModel", ctx)
        model.Title, model.Width = "Insert map", 250
        add_control(model, "FixedText", "question", 8, 8, 234, 10, Label="What would you like to map?")
        y = 24
        for i, (key, label, text) in enumerate(CHOICES):
            add_control(model, "Button", key, 8, y, 80, 14, Label=label, TabIndex=i, DefaultButton=i == 0)
            add_control(model, "FixedText", f"{key}_text", 94, y + 1, 150, 20, Label=text, MultiLine=True)
            y += 24
        add_control(model, "Button", "cancel", 192, y + 4, 50, 14, Label="Cancel", PushButtonType=2, TabIndex=10)
        model.Height = y + 24
        self.dialog = _dialog(ctx, model)
        for key, _, _ in CHOICES:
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

    def __init__(self, ctx, title, packs, catalogue, params, ok_label="Insert"):
        self.packs, self.catalogue = packs, catalogue
        self.countries = core.countries(packs)
        self.isos = sorted(self.countries, key=lambda i: self.countries[i]["name"])
        self.units, self.lists, self.busy, self.result = {}, {}, True, None
        p = self.params = place.complete_location(params)
        if p["iso"] not in self.countries and self.isos:
            p["iso"] = self.isos[0]
        self.auto_title = not p["title"]
        model = self.model = ctx.ServiceManager.createInstanceWithContext("com.sun.star.awt.UnoControlDialogModel", ctx)
        model.Title, model.Width = title, 250
        rows = [("show", "Show", "ListBox", 8)]
        rows += [("country", "Country", "ListBox", 28)] + [(f"lvl{n}", f"Admin {n}", "ListBox", 28 + 17 * n) for n in range(1, DEPTH + 1)]
        rows += [("lat", "Latitude", "Edit", 28), ("lon", "Longitude", "Edit", 45), ("point_label", "Label", "Edit", 62)]
        rows += [(k, k.capitalize(), "Edit", 28 + 17 * i) for i, k in enumerate(("west", "south", "east", "north_edge"))]
        y = 28 + 17 * (DEPTH + 1) + 6
        rows += [("around", "Map extent", "ListBox", y), ("title", "Title", "Edit", y + 17), ("background", "Background", "ListBox", y + 34)]
        for i, (name, label, kind, yy) in enumerate(rows):
            add_control(model, "FixedText", f"{name}_label", 8, yy + 2, 62, 10, Label="North" if name == "north_edge" else label)
            extra = {"Dropdown": True, "LineCount": 20} if kind == "ListBox" else {}
            add_control(model, kind, name, 72, yy, 170, 13, TabIndex=i, **extra)
        add_control(model, "FixedText", "markers_label", 8, y + 53, 62, 10, Label="Markers")
        add_control(model, "Edit", "markers", 72, y + 51, 170, 40, MultiLine=True, VScroll=True, TabIndex=12)
        add_control(model, "FixedText", "marker_style_label", 8, y + 97, 62, 10, Label="Marker style")
        add_control(model, "ListBox", "marker_symbol", 72, y + 95, 84, 13, Dropdown=True, LineCount=10, TabIndex=13)
        add_control(model, "ListBox", "marker_colour", 158, y + 95, 84, 13, Dropdown=True, LineCount=10, TabIndex=14)
        add_control(model, "FixedText", "map_note_label", 8, y + 114, 62, 10, Label="Note")
        add_control(model, "Edit", "map_note", 72, y + 112, 170, 26, MultiLine=True, VScroll=True, TabIndex=15)
        y += 144
        for i, (name, label) in enumerate((("scalebar", "Scale bar"), ("north", "North arrow"), ("grid", "Grid of degrees"), ("names", "Names of areas"))):
            add_control(model, "CheckBox", name, 72 + 85 * (i % 2), y + 14 * (i // 2), 84, 12, Label=label, TabIndex=20 + i)
        y += 32
        add_control(model, "FixedText", "note", 8, y, 234, 20, MultiLine=True)
        model.getByName("lat").HelpText = "For example -15.4167, 15.4167 S or 15°25'00\"S"
        model.getByName("lon").HelpText = "For example 28.2833, 28.2833 E or 28°17'00\"E"
        model.getByName("point_label").HelpText = "Written beside the point. Leave empty for none"
        model.getByName("title").HelpText = "Leave empty for a map without a title"
        model.getByName("markers").HelpText = ("One marker per line: latitude, longitude, label. The label is optional. "
                                               "Use ; between them when your numbers have decimal commas")
        model.getByName("map_note").HelpText = "Your own text under the map, for example a source or a disclaimer"
        add_control(model, "Button", "ok", 138, y + 24, 50, 14, Label=ok_label, DefaultButton=True, TabIndex=30)
        add_control(model, "Button", "cancel", 192, y + 24, 50, 14, Label="Cancel", PushButtonType=2, TabIndex=31)
        model.Height = y + 44
        self.dialog = _dialog(ctx, model)
        self.get = self.dialog.getControl

        self._fill("show", list(place.KINDS), list(place.KINDS.values()), p["show"])
        self._fill("country", self.isos, [self.countries[i]["name"] for i in self.isos], p["iso"])
        self._fill("background", list(PAPER), list(PAPER.values()), p["background"])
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
        self._fill("marker_symbol", list(place.SYMBOLS), list(place.SYMBOLS.values()), p["marker_symbol"])
        self._fill("marker_colour", list(place.MARKER_COLOURS), [v[0] for v in place.MARKER_COLOURS.values()], p["marker_colour"])
        self._fill_levels(path=self._path(p))
        self._update()
        for name in ("show", "country", "around", "background", "marker_symbol", "marker_colour") + tuple(f"lvl{n}" for n in range(1, DEPTH + 1)):
            self.get(name).addItemListener(self)
        for name in ("lat", "lon", "point_label", "west", "south", "east", "north_edge", "title", "markers", "map_note"):
            self.get(name).addTextListener(self)
        self.get("ok").addActionListener(self)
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
            self.get(f"{box}_label").setText(names[n].split(" (")[0] if have else f"Admin {n}")
            self.model.getByName(box).HelpText = names[n] if have else f"No admin {n} boundaries on this computer"
            if not have or (n > 1 and above is None):
                self._fill(box, [None], [f"(whole {above_name})" if have else "(not available)"], None)
                self.get(box).setEnable(False)
                above = None
                continue
            units = [u for u in self._units(iso, n) if n == 1 or u[2].get(n - 1) == above]
            chosen = path.get(n, self._chosen(box) if box in self.lists else None)
            self._fill(box, [None] + [u[0] for u in units], [f"(whole {above_name})"] + [u[1] for u in units], chosen)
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
            lon, lat = p["point"]
            return p["point_label"] or f"{abs(lat):.4f}° {'N' if lat >= 0 else 'S'}, {abs(lon):.4f}° {'E' if lon >= 0 else 'W'}"
        return "Area of interest"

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
        if show != "admin" and not self.countries:
            note = "No boundaries are on this computer, so the map shows only the grid."
        self._valid(True, note)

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
