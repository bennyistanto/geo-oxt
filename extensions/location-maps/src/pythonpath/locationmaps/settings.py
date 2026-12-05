"""The settings dialog: symbology, data column, colours and classes, with a live legend."""
import struct
import tempfile
import zlib
from pathlib import Path

import unohelper
from com.sun.star.awt import XActionListener, XItemListener, XTextListener
from com.sun.star.beans import PropertyValue

from . import style as st

HUES = {"all": "All", "single": "Single hue", "multi": "Multi-hue"}
NODATA = {"hatch": "Hatched", "grey": "Grey", "white": "White"}
PAPER = {"white": "White", "grey": "Light grey", "none": "None (transparent)"}
CUSTOM = -1
ROWS = max(st.MOST.values()) + 1
FIELDS = (  # name, label, control. The order is the order of choosing.
    ("symbology", "Symbology", "ListBox"), ("column", "Data column", "ListBox"), ("divide", "Divide by", "ListBox"),
    ("per", "Per", "ListBox"), ("colour", "Fill colour", "ListBox"),
    ("scheme", "Colour scheme", "ListBox"), ("method", "Method", "ListBox"), ("classes", "Classes", "ListBox"),
    ("limits", "Limits", "Edit"), ("middle", "Middle value", "Edit"), ("hue", "Hues", "ListBox"), ("palette", "Colour ramp", "ListBox"),
    ("safe", "", "CheckBox"), ("reverse", "", "CheckBox"), ("nodata", "Units without data", "ListBox"), ("background", "Background", "ListBox"),
    ("labels", "Labels", "ListBox"), ("label_size", "Label size", "ListBox"), ("label_fit", "", "CheckBox"),
    ("title", "Title", "Edit"), ("scalebar", "", "CheckBox"), ("north", "", "CheckBox"))
GAP_AFTER = ("per", "colour", "middle", "reverse", "background", "label_fit")  # small gaps between the groups of choices


def swatch(colours, width=96, height=12):
    """A PNG with one block per colour, as a file URL. LibreOffice lists can only show pictures from a file."""
    folder = Path(tempfile.gettempdir()) / "location-maps-swatches"
    path = folder / ("-".join(f"{c:06x}" for c in colours) + f"-{width}.png")
    if not path.exists():
        folder.mkdir(exist_ok=True)
        n = len(colours)
        line = b"\0" + b"".join(colours[x * n // width].to_bytes(3, "big") for x in range(width))

        def chunk(kind, data):
            return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

        path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                         + chunk(b"IDAT", zlib.compress(line * height)) + chunk(b"IEND", b""))
    return path.as_uri()


def add_control(model, kind, name, x, y, w, h, **values):
    m = model.createInstance(f"com.sun.star.awt.UnoControl{kind}Model")
    m.Name, m.PositionX, m.PositionY, m.Width, m.Height = name, x, y, w, h
    for k, v in values.items():
        setattr(m, k, v)
    model.insertByName(name, m)
    return m


class SettingsDialog(unohelper.Base, XItemListener, XTextListener, XActionListener):
    """columns: [(position, header)]. cells(position): the values of a column. apply(style) redraws the map."""

    def __init__(self, ctx, title, columns, cells, style, current, apply):
        self.ctx, self.columns, self.cells, self.apply = ctx, columns, cells, apply
        self.style = st.complete(style)
        self.style["column"], self.style["column_index"] = dict(columns).get(current), current
        self.applied, self.valid, self.busy, self.lists = dict(self.style), True, True, {}
        self.fills = dict(st.FILLS)
        if self.style["colour"] not in self.fills:
            self.fills[self.style["colour"]] = f"#{self.style['colour']:06X}"
        new = ctx.ServiceManager.createInstanceWithContext
        model = self.model = new("com.sun.star.awt.UnoControlDialogModel", ctx)
        model.Title, model.Width, model.Height = title, 336, 282
        y = 8
        for i, (name, label, kind) in enumerate(FIELDS):
            extra = {"Dropdown": True, "LineCount": 16} if kind == "ListBox" else {}
            if kind == "CheckBox":
                extra = {"Label": {"safe": "Only colour-blind safe ramps", "reverse": "Invert colour ramp",
                                   "label_fit": "Hide labels that do not fit inside their unit", "scalebar": "Scale bar",
                                   "north": "North arrow"}[name]}
            if label:
                add_control(model, "FixedText", f"{name}_label", 8, y + 2, 66, 10, Label=label)
            add_control(model, kind, name, 76, y, 124, 13, TabIndex=i, **extra)
            y += 14 if kind == "CheckBox" else 17
            if name in GAP_AFTER:
                y += 4
        model.getByName("limits").HelpText = "Separate with semicolons, for example 10; 50; 100"
        model.getByName("middle").HelpText = "Values below and above it get different colours"
        model.getByName("title").HelpText = "Leave empty to use the column header, and the title follows the header"
        model.getByName("divide").HelpText = "For example the area column for a density, or a population column you add for a rate"
        add_control(model, "FixedText", "preview_label", 212, 10, 116, 10, Label="Legend and number of units")
        for i in range(ROWS):
            add_control(model, "FixedText", f"box{i}", 212, 24 + 13 * i, 14, 10, Border=2, BorderColor=0x9A9A9A)
            add_control(model, "FixedText", f"row{i}", 230, 25 + 13 * i, 98, 10)
        add_control(model, "FixedText", "note", 8, y + 4, 320, 10)
        for i, (name, label, x) in enumerate((("ok", "OK", 168), ("cancel", "Cancel", 222), ("apply", "Apply", 276))):
            extra = {"PushButtonType": 2} if name == "cancel" else {"DefaultButton": name == "ok"}
            add_control(model, "Button", name, x, y + 20, 50, 14, Label=label, TabIndex=30 + i, **extra)
        model.Height = y + 42
        self.dialog = new("com.sun.star.awt.UnoControlDialog", ctx)
        self.dialog.setModel(model)
        self.dialog.createPeer(new("com.sun.star.awt.Toolkit", ctx), None)  # before filling the lists, or they look empty
        self.get = self.dialog.getControl
        s = self.style
        self._fill("column", [i for i, _ in columns], [h or f"(column {i + 1}, no header)" for i, h in columns], current)
        s["divide_index"] = self._divisor(s)
        s["divide"] = dict(columns).get(s["divide_index"])
        for name, options in (("symbology", st.SYMBOLOGY), ("hue", HUES), ("nodata", NODATA), ("background", PAPER), ("labels", st.LABELS)):
            self._fill(name, list(options), list(options.values()), s.get(name, "all"))
        self._fill("label_size", list(st.LABEL_SIZES), [f"{n} pt" for n in st.LABEL_SIZES], s["label_size"])
        self._fill("per", list(st.PER), [f"{n:,}" for n in st.PER], s["per"])
        self.get("label_fit").setState(int(s["label_fit"]))
        self.get("title").setText(s["title"])
        self.get("scalebar").setState(int(s["scalebar"]))
        self.get("north").setState(int(s["north"]))
        self._fill_colours()
        self.get("reverse").setState(int(s["reverse"]))
        self.get("middle").setText(f"{s['middle']:.10g}")
        self.get("limits").setText("; ".join(f"{x:.10g}" for x in s["limits"]))
        self._update(initial=True)
        for name, _, kind in FIELDS:
            if kind == "Edit":
                self.get(name).addTextListener(self)
            else:
                self.get(name).addItemListener(self)
        for name in ("ok", "apply"):
            self.get(name).setActionCommand(name)
            self.get(name).addActionListener(self)
        self.busy = False

    def _divisor(self, s):
        """Position of the column to divide by: by header, else by position, else None."""
        for i, h in self.columns:
            if s.get("divide") and h == s["divide"]:
                return i
        return s.get("divide_index") if s.get("divide_index") in dict(self.columns) else None

    def _fill(self, name, keys, texts, chosen, pictures=None):
        """Replace the entries of a list, if they changed. self.lists holds what each entry means."""
        box, m = self.get(name), self.model.getByName(name)
        if self.lists.get(name) != (keys, texts, pictures):
            m.removeAllItems()
            for i, text in enumerate(texts):
                if pictures:
                    m.insertItem(i, text, pictures[i])
                else:
                    m.insertItemText(i, text)
            self.lists[name] = (keys, texts, pictures)
        box.selectItemPos(keys.index(chosen) if chosen in keys else 0, True)

    def _chosen(self, name):
        return self.lists[name][0][max(0, self.get(name).getSelectedItemPos())]

    def _fill_colours(self):
        keys = list(self.fills) + [CUSTOM]
        self._fill("colour", keys, list(self.fills.values()) + ["Other colour..."], self.style["colour"],
                   [swatch([c], 24) for c in self.fills] + [swatch([0xFFFFFF, 0xFFFFFF], 24)])

    def _pick_colour(self):
        """LibreOffice's own colour dialog. Returns None when cancelled."""
        picker = self.ctx.ServiceManager.createInstanceWithContext("com.sun.star.ui.dialogs.ColorPicker", self.ctx)
        p = PropertyValue()
        p.Name, p.Value = "Color", self.style["colour"]
        picker.setPropertyValues((p,))
        if picker.execute() != 1:
            return None
        return next(v.Value for v in picker.getPropertyValues() if v.Name == "Color") & 0xFFFFFF

    def _read(self):
        """The style as it stands in the dialog. Raises ValueError for text that is not a number."""
        s = dict(self.style)
        for name in ("symbology", "scheme", "method", "classes", "palette", "nodata", "background", "per", "labels", "label_size"):
            s[name] = self._chosen(name)
        s["divide_index"] = self._chosen("divide")
        s["divide"] = dict(self.columns).get(s["divide_index"])
        s["label_fit"] = bool(self.get("label_fit").getState())
        s["title"] = self.get("title").getText().strip()
        s["scalebar"], s["north"] = bool(self.get("scalebar").getState()), bool(self.get("north").getState())
        s["column_index"] = self._chosen("column")
        s["column"] = dict(self.columns)[s["column_index"]]
        colour = self._chosen("colour")
        if colour == CUSTOM:
            colour = self._pick_colour()
            if colour is not None and colour not in self.fills:
                self.fills[colour] = f"#{colour:06X}"
        s["colour"] = self.style["colour"] if colour is None else colour
        s["reverse"] = bool(self.get("reverse").getState())
        if s["symbology"] == "graduated" and s["scheme"] == "div":
            try:
                s["middle"] = float(self.get("middle").getText().replace(",", "."))
            except ValueError:
                raise ValueError("The middle value is not a number.") from None
        if s["symbology"] == "graduated" and s["method"] == "manual":
            try:
                s["limits"] = st.parse_limits(self.get("limits").getText())
            except ValueError:
                raise ValueError("Limits must be numbers, separated with semicolons.") from None
            most = st.MOST[s["scheme"]] - 1
            if not 1 <= len(s["limits"]) <= most:
                raise ValueError(f"Enter 1 to {most} limits.")
        return s

    def _update(self, initial=False):
        """Bring every part of the dialog in line with the current choices."""
        if not initial:
            try:
                s = self._read()
            except ValueError as exc:
                self._valid(False, str(exc))
                return
            old = self.style
            if s["symbology"] != old["symbology"]:
                s["scheme"] = "qual" if s["symbology"] == "unique" else "seq" if s["scheme"] == "qual" else s["scheme"]
            if s["divide_index"] != old["divide_index"] and s["divide"]:  # a likely "per" for a new divisor
                low = s["divide"].lower()
                s["per"] = 100000 if "pop" in low else 1 if "km" in low or "area" in low else s["per"]
            if s["scheme"] != old["scheme"]:
                s["palette"] = st.FIRST[s["scheme"]]
                s["classes"] = min(s["classes"], st.MOST[s["scheme"]])
            self.style = s
        s = self.style
        kind, scheme = s["symbology"], s["scheme"]
        graduated, manual = kind == "graduated", s["method"] == "manual"
        schemes = {k: v for k, v in st.SCHEMES.items() if k != "qual" or kind != "graduated"}
        self._fill("divide", [None] + [i for i, _ in self.columns],
                   ["None"] + [h or f"(column {i + 1}, no header)" for i, h in self.columns], s["divide_index"])
        self._fill("per", list(st.PER), [f"{n:,}" for n in st.PER], s["per"])
        self._fill("scheme", list(schemes), list(schemes.values()), scheme)
        self._fill("method", list(st.METHODS), list(st.METHODS.values()), s["method"])
        sizes = list(range(3, st.MOST[scheme] + 1))
        self._fill("classes", sizes, [str(n) for n in sizes], s["classes"])
        self._fill_colours()
        hue, safe = self._chosen("hue"), bool(self.get("safe").getState())
        size = min(max(st.slots(s), 3), st.MOST[scheme]) if graduated else st.MOST[scheme]
        fitting, note = st.palettes(scheme, size, hue, safe), ""
        if not fitting:
            fitting = st.palettes(scheme, size)
            note = "No ramp matches these filters, so all are shown."
        if s["palette"] not in fitting:
            s["palette"] = st.FIRST[scheme] if st.FIRST[scheme] in fitting else fitting[0]
        shown = st.slots(s) if graduated and not manual else 5
        self._fill("palette", fitting, fitting, s["palette"], [swatch(st.colours(p, max(3, min(shown, st.MOST[scheme])), reverse=s["reverse"])) for p in fitting])
        cells = self.cells(s)
        scheme_now = st.Scheme(cells, s)
        if graduated and not manual:
            self._quietly(self.get("limits").setText, "; ".join(f"{x:.10g}" for x in scheme_now.limits))  # a start for Manual
        enable = {"colour": kind == "single", "scheme": kind != "single", "method": graduated,
                  "classes": graduated and s["method"] not in ("manual", "headtail"), "limits": graduated and manual,
                  "middle": graduated and scheme == "div", "hue": kind != "single" and scheme == "seq",
                  "palette": kind != "single", "safe": kind != "single", "reverse": kind != "single",
                  "divide": graduated, "per": graduated and s["divide_index"] is not None,
                  "label_size": s["labels"] != "none", "label_fit": s["labels"] != "none"}
        for name, on in enable.items():
            self.get(name).setEnable(on)
            if self.model.hasByName(f"{name}_label"):
                self.get(f"{name}_label").setEnable(on)
        if kind == "single":
            rows = [(s["colour"], "every unit", len(cells))]
        else:
            rows = list(zip(scheme_now.colours, scheme_now.labels, scheme_now.counts))
            rows += [(None, "no data", scheme_now.missing)] if scheme_now.missing else []
        blank = {"hatch": 0xE4E4E4, "grey": 0xD0D0D0, "white": 0xFFFFFF}[s["nodata"]]
        for i in range(ROWS):
            on = i < len(rows)
            self.get(f"box{i}").setVisible(on)
            self.get(f"row{i}").setVisible(on)
            if on:
                self.model.getByName(f"box{i}").BackgroundColor = blank if rows[i][0] is None else rows[i][0]
                self.get(f"row{i}").setText(f"{rows[i][1]}  ({rows[i][2]})")
        if kind != "single" and not scheme_now.labels:
            note = "This column has no numbers. For text, choose Unique values." if graduated else "This column is empty."
        elif graduated and s["method"] not in ("manual", "headtail") and len(scheme_now.labels) < s["classes"]:
            note = f"Equal values stay together, so there are only {len(scheme_now.labels)} classes."
        elif kind == "single":
            note = "Single symbol shows no legend."
        elif graduated and s["divide_index"] is None and not note and st.counts_like(cells):
            note = "These look like counts. Dividing by area or population compares units of different size fairly."
        self._valid(True, note)

    def _valid(self, ok, note):
        self.valid = ok
        self.get("note").setText(note)
        self.get("ok").setEnable(ok)
        self.get("apply").setEnable(ok)

    def _quietly(self, action, *args):
        before, self.busy = self.busy, True
        try:
            action(*args)
        finally:
            self.busy = before

    def itemStateChanged(self, event):
        if not self.busy:
            self._quietly(self._update)

    def textChanged(self, event):
        if not self.busy:
            self._quietly(self._update)

    def actionPerformed(self, event):
        if self.valid and self.style != self.applied:
            self.applied = dict(self.style)
            self.apply(dict(self.style))
        if event.ActionCommand == "ok":
            self.dialog.endExecute()

    def disposing(self, event):
        pass

    def run(self):
        try:
            self.dialog.execute()
        finally:
            self.dialog.dispose()
