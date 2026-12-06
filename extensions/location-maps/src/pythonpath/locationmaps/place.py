"""Location maps without LibreOffice: reading coordinates, the part of the earth to show, clipping and the grid."""
import math
import re

from .core import DEGREE, MIN_RING, MIN_STEP, RADIUS, laea, middle, ring_bounds, rings, thinned, too_small
from .i18n import t

ASPECT = 0.75           # height / width of the map area of a location map
KINDS = {"admin": "chooser.admin", "point": "chooser.point", "box": "chooser.box"}  # text keys, see i18n.py
AROUND = {"admin": (1, 1.5, 2, 3, 5), "box": (1, 1.5, 2, 3, 5), "point": (2, 5, 10, 25, 50, 100, 250, 500, 1000)}
STEPS = (0.01, 0.02, 0.05, 0.1, 0.2, 0.25, 0.5, 1, 2, 5, 10, 15, 30)  # grid spacing in degrees


LOCATION = {"show": "admin", "iso": None, "level": 0, "code": None, "point": [106.8451, -6.2293], "point_label": "",
            "box": [27.5, -16.0, 29.0, -15.0], "around": 2, "title": "", "scalebar": True, "north": True, "grid": True,
            "names": True, "background": "white", "markers": [], "marker_symbol": "circle", "marker_colour": "blue", "note": ""}
PAPERS = ("white", "grey", "none")
SYMBOLS = {"circle": "symbol.circle", "square": "symbol.square", "triangle": "symbol.triangle", "diamond": "symbol.diamond",
           "star": "symbol.star", "none": "symbol.none"}
MARKER_COLOURS = {"blue": ("colour.dark_blue", 0x1F4E79), "black": ("colour.black", 0x222222), "red": ("colour.red", 0xC00000),
                  "orange": ("colour.orange", 0xE66101), "green": ("colour.green", 0x1B7837), "purple": ("colour.purple", 0x5E3C99)}
MOST_MARKERS = 500


def parse_markers(text):
    """Markers from text, one per line: latitude, longitude, label. [[lon, lat, label]].

    The label is optional and may hold commas. Lines may also be separated by semicolons or tabs, which allows
    decimal commas in the numbers. Raises ValueError naming the line.
    """
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        sep = "\t" if "\t" in line else ";" if ";" in line else ","
        parts = [x.strip() for x in line.split(sep, 2)]
        if len(parts) < 2:
            raise ValueError(t("markers.missing", n=n))
        try:
            lat, lon = parse_coord(parts[0], "lat"), parse_coord(parts[1], "lon")
        except ValueError as exc:
            raise ValueError(t("markers.line", n=n, error=exc)) from None
        out.append([lon, lat, parts[2] if len(parts) > 2 else ""])
    if len(out) > MOST_MARKERS:
        raise ValueError(t("markers.too_many", most=MOST_MARKERS))
    return out


def markers_text(markers):
    """The text the dialog shows for a list of markers."""
    return "\n".join(f"{lat:.6g}, {lon:.6g}" + (f", {label}" if label else "") for lon, lat, label in markers)


def star(x, y, r):
    """A five-pointed star around (x, y), its points r from the middle."""
    pts = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((x + rr * math.cos(a), y - rr * math.sin(a)))
    return pts


def complete_location(params):
    """Fill in defaults and correct what cannot be drawn, so settings from a file or a macro are always usable."""
    p = {**LOCATION, **{k: v for k, v in dict(params or {}).items() if k in LOCATION}}
    p["show"] = p["show"] if p["show"] in KINDS else "admin"
    p["level"] = max(0, int(p["level"] or 0))
    p["point"] = [float(x) for x in p["point"]][:2]
    p["box"] = [float(x) for x in p["box"]][:4]
    try:
        p["around"] = float(p["around"])
    except (TypeError, ValueError):
        p["around"] = 0
    if p["around"] not in AROUND[p["show"]]:
        p["around"] = 50 if p["show"] == "point" else 2
    p["around"] = int(p["around"]) if p["around"] == int(p["around"]) else p["around"]
    for k in ("scalebar", "north", "grid", "names"):
        p[k] = bool(p[k])
    p["title"], p["point_label"] = str(p["title"] or "").strip(), str(p["point_label"] or "").strip()
    p["background"] = p["background"] if p["background"] in PAPERS else "white"
    kept = []
    for m in p["markers"] if isinstance(p["markers"], (list, tuple)) else []:
        try:
            lon, lat = float(m[0]), float(m[1])
        except (TypeError, ValueError, IndexError):
            continue
        if abs(lat) <= 90 and abs(lon) <= 180:
            kept.append([lon, lat, str(m[2]).strip() if len(m) > 2 and m[2] is not None else ""])
    p["markers"] = kept[:MOST_MARKERS]
    p["marker_symbol"] = p["marker_symbol"] if p["marker_symbol"] in SYMBOLS else "circle"
    p["marker_colour"] = p["marker_colour"] if p["marker_colour"] in MARKER_COLOURS else "blue"
    p["note"] = str(p["note"] or "").strip()
    return p


def around_text(kind, z):
    """How a zoom choice reads in the dialog."""
    if kind == "point":
        return t("around.point", km=f"{z:g}")
    return t("around.just") if z == 1 else t("around.times", times=f"{z:g}")


def parse_coord(text, axis):
    """Degrees from text such as -15.42, 15.42 S, 15°25'12"S or 15 25 12 S. axis is "lat" or "lon".

    Raises ValueError with a message for the dialog.
    """
    text = text.strip().upper().replace(",", ".")
    if not text:
        raise ValueError(t(f"coord.empty.{axis}"))
    sign = 0
    letters = sorted(directions().items(), key=lambda kv: -len(kv[0]))  # longest first: "LS" before "S"
    for letter, (which, value) in letters:
        if text.endswith(letter) or text.startswith(letter):
            if which != axis:
                raise ValueError(t(f"coord.direction.{axis}", letter=letter))
            sign = value
            text = text[:-len(letter)] if text.endswith(letter) else text[len(letter):]
            break
    parts = re.sub(r"[°º'’′\"”″]", " ", text).split()
    try:
        nums = [float(p) for p in parts]
    except ValueError:
        raise ValueError(t(f"coord.degrees.{axis}")) from None
    if not 1 <= len(nums) <= 3 or any(n < 0 for n in nums[1:]) or any(n >= 60 for n in nums[1:]):
        raise ValueError(t(f"coord.degrees.{axis}"))
    if nums[0] < 0 and sign:
        raise ValueError(t(f"coord.both.{axis}"))
    value = abs(nums[0]) + sum(n / 60 ** i for i, n in enumerate(nums[1:], 1))
    value *= sign or (-1 if nums[0] < 0 or parts[0].startswith("-") else 1)
    if abs(value) > (90 if axis == "lat" else 180):
        raise ValueError(t(f"coord.range.{axis}"))
    return value


def directions():
    """{letters: (axis, sign)}: N, S, E and W, and the letters of the language in use, such as LU, LS, BT and BB."""
    out = {}
    for code in ("en", None):
        for key, axis, sign in (("n", "lat", 1), ("s", "lat", -1), ("e", "lon", 1), ("w", "lon", -1)):
            letter = ({"n": "N", "s": "S", "e": "E", "w": "W"}[key] if code else t(f"hemisphere.{key}")).upper()
            out[letter] = (axis, sign)
    return out


def point_title(lon, lat):
    """The title of a point without a label: 15.4167° S, 28.2833° E."""
    return t("map.point_title", lat=f"{abs(lat):.4f}° {hemisphere(lat, 'lat')}", lon=f"{abs(lon):.4f}° {hemisphere(lon, 'lon')}")


def hemisphere(value, axis):
    """The letters after a coordinate in the language in use: N or S, E or W."""
    return t(f"hemisphere.{('n' if value >= 0 else 's') if axis == 'lat' else ('e' if value >= 0 else 'w')}")


def degrees(value, axis, step=1.0):
    """15.5, "lat" -> 15°30'S. Minutes only when the step needs them."""
    h = hemisphere(value, axis)
    v = abs(value)
    if step >= 1 or abs(v - round(v)) < 1e-9:
        return f"{round(v)}°{h}"
    d, m = int(v), (v - int(v)) * 60
    if step >= 1 / 60 - 1e-9 and abs(m - round(m)) < 1e-6:
        return f"{d}°{round(m):02d}'{h}"
    return f"{v:.2f}°{h}"


def check_box(west, south, east, north):
    """Raises ValueError for a box that is not one."""
    if not (west < east and south < north):
        raise ValueError(t("box.order"))


def box_ring(west, south, east, north, n=16):
    """A box as a ring with its edges divided, so it keeps its shape after projecting."""
    ring = []
    for i in range(n):
        ring.append((west + (east - west) * i / n, south))
    for i in range(n):
        ring.append((east, south + (north - south) * i / n))
    for i in range(n):
        ring.append((east - (east - west) * i / n, north))
    for i in range(n):
        ring.append((west, north - (north - south) * i / n))
    return ring + [ring[0]]


def extent(kind, around, geometry=None, point=None, box=None):
    """What to show: (project, centre x, centre y, width, height) in metres. The map is ASPECT as high as wide.

    admin: geometry is the area. point: (lon, lat), around is the width in km. box: (west, south, east, north).
    For an area or a box, around is how many times its size the map shows.
    """
    if kind == "point":
        project = laea(*point)
        w = max(around, 0.1) * 1000
        return project, 0.0, 0.0, w, w * ASPECT
    if kind == "admin":  # thinned to a thousandth of the area's size: the extent barely moves, and it is much quicker
        w, s, e, n = bounds(geometry)
        step = max(n - s, (e - w) * math.cos(math.radians(min(abs(s), abs(n))))) * DEGREE / 1000
        pts = [p for r in rings(geometry) for p in thinned(r, step)]
    else:
        pts = box_ring(*box)
    lons, lats = [p[0] for p in pts], [p[1] for p in pts]
    project = laea(*middle(lons, lats))
    xy = [project(*p[:2]) for p in pts]
    x0, x1 = min(p[0] for p in xy), max(p[0] for p in xy)
    y0, y1 = min(p[1] for p in xy), max(p[1] for p in xy)
    w, h = max(x1 - x0, 1000) * around, max(y1 - y0, 1000) * around
    if h / w < ASPECT:
        h = w * ASPECT
    else:
        w = h / ASPECT
    return project, (x0 + x1) / 2, (y0 + y1) / 2, w, h


def clip(ring, x0, y0, x1, y1):
    """The part of a closed ring inside a rectangle (Sutherland-Hodgman). Page coordinates."""
    pts = list(ring)
    for inside, cut in (
            (lambda p: p[0] >= x0, lambda a, b: (x0, a[1] + (b[1] - a[1]) * (x0 - a[0]) / (b[0] - a[0]))),
            (lambda p: p[0] <= x1, lambda a, b: (x1, a[1] + (b[1] - a[1]) * (x1 - a[0]) / (b[0] - a[0]))),
            (lambda p: p[1] >= y0, lambda a, b: (a[0] + (b[0] - a[0]) * (y0 - a[1]) / (b[1] - a[1]), y0)),
            (lambda p: p[1] <= y1, lambda a, b: (a[0] + (b[0] - a[0]) * (y1 - a[1]) / (b[1] - a[1]), y1))):
        out = []
        for i, b in enumerate(pts):
            a = pts[i - 1]
            if inside(b):
                if not inside(a):
                    out.append(cut(a, b))
                out.append(b)
            elif inside(a):
                out.append(cut(a, b))
        pts = out
        if not pts:
            break
    return pts


def clip_line(line, x0, y0, x1, y1):
    """The parts of a line inside a rectangle: [[(x, y)]]. Each segment is cut by Liang-Barsky."""
    parts, current = [], []
    for a, b in zip(line, line[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t0, t1, keep = 0.0, 1.0, True
        for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
            if p == 0:
                if q < 0:
                    keep = False
                    break
            else:
                t = q / p
                if p < 0:
                    t0 = max(t0, t)
                else:
                    t1 = min(t1, t)
        if not keep or t0 > t1:
            if current:
                parts.append(current)
                current = []
            continue
        start, end = [(min(max(a[0] + t * dx, x0), x1), min(max(a[1] + t * dy, y0), y1)) for t in (t0, t1)]
        if not current:
            current = [start]
        current.append(end)
        if t1 < 1:
            parts.append(current)
            current = []
    if current:
        parts.append(current)
    return [p for p in parts if len(p) > 1]


class View:
    """A part of the earth fitted to a box on the page. Page units are 1/100 mm with y downwards."""

    def __init__(self, project, cx, cy, w, h, x, y, width):
        self.project, self.x, self.y = project, x, y
        self.scale = width / w  # page units per metre
        self.width, self.height = width, h * self.scale
        self.x0, self.y1 = cx - w / 2, cy + h / 2
        self.box = (x, y, x + self.width, y + self.height)

    def point(self, lon, lat):
        px, py = self.project(lon, lat)
        return self.x + (px - self.x0) * self.scale, self.y + (self.y1 - py) * self.scale

    def seen(self):
        """(west, south, east, north) in degrees that holds the whole map with room to spare, or None where that is hard
        to say (maps across the 180th meridian, near a pole, or wider than 40 degrees)."""
        if not hasattr(self, "_seen"):
            lon0, lat0 = self.centre()
            wide, high = self.span()
            box = (lon0 - wide, lat0 - high, lon0 + wide, lat0 + high)
            self._seen = box if wide <= 40 and abs(lat0) + high <= 80 and -180 <= box[0] and box[2] <= 180 else None
        return self._seen

    def rings(self, geometry):
        """The rings of a geometry on the page, cut to the map area. Empty when it lies outside.

        Rings far outside the map or too small to see are left out before they are projected, and so are vertices too
        close to the last one kept. The checks on the page below are the exact ones."""
        out, seen, step = [], self.seen(), MIN_STEP / 2 / self.scale
        for ring in rings(geometry):
            b = ring_bounds(ring)
            if seen is not None and (b[2] < seen[0] or b[0] > seen[2] or b[3] < seen[1] or b[1] > seen[3]):
                continue
            if too_small(b, self.scale, MIN_RING):
                continue
            ring = thinned(ring, step)
            if seen is None and self._beyond(ring):
                continue  # on the far side of the earth, where the projection wraps it around the whole map
            pts = [self.point(p[0], p[1]) for p in ring]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            if max(xs) < self.box[0] or min(xs) > self.box[2] or max(ys) < self.box[1] or min(ys) > self.box[3]:
                continue
            if max(max(xs) - min(xs), max(ys) - min(ys)) < MIN_RING:
                continue  # an islet or hole too small to see in print
            kept = []
            for p in clip(pts, *self.box):
                q = (round(p[0]), round(p[1]))
                if not kept or abs(q[0] - kept[-1][0]) > MIN_STEP or abs(q[1] - kept[-1][1]) > MIN_STEP:
                    kept.append(q)
            if len(kept) > 2 and abs(kept[0][0] - kept[-1][0]) <= MIN_STEP and abs(kept[0][1] - kept[-1][1]) <= MIN_STEP:
                kept.pop()
            if len(kept) > 2:
                out.append(kept)
        return out

    def _beyond(self, ring):
        """A ring with a vertex over 90 degrees from the middle of the projection. No map here is that wide, and the
        far half of the earth projects as a ring around the near half, so such a ring would cover the whole map."""
        lon0, lat0 = getattr(self.project, "origin", self.centre())
        s0, c0 = math.sin(math.radians(lat0)), math.cos(math.radians(lat0))
        for lon, lat in ((p[0], p[1]) for p in ring):
            p = math.radians(lat)
            if s0 * math.sin(p) + c0 * math.cos(p) * math.cos(math.radians(lon - lon0)) < 0:
                return True
        return False

    def scale_bar(self):
        return scale_bar(self.width, self.scale)

    def span(self):
        """Degrees of longitude and latitude across the map, roughly."""
        _, lat = self.centre()
        return self.width / self.scale / DEGREE / max(math.cos(math.radians(lat)), 0.05), self.height / self.scale / DEGREE

    def centre(self):
        """Longitude and latitude of the middle of the map, found by searching, as there is no inverse here."""
        if not hasattr(self, "_centre"):
            tx, ty = self.x + self.width / 2, self.y + self.height / 2
            lon, lat = getattr(self.project, "origin", (0.0, 0.0))
            for _ in range(60):  # Newton steps with a numeric derivative
                x, y = self.point(lon, lat)
                ex, ey = tx - x, ty - y
                if abs(ex) < 0.01 and abs(ey) < 0.01:
                    break
                d = 1e-4
                xa, ya = self.point(lon + d, lat)
                xb, yb = self.point(lon, lat + d)
                a, b, c, e = (xa - x) / d, (xb - x) / d, (ya - y) / d, (yb - y) / d
                det = a * e - b * c
                if det == 0:
                    break
                lon += (ex * e - b * ey) / det
                lat += (a * ey - c * ex) / det
                lat = max(-89.9, min(89.9, lat))
            self._centre = (lon, lat)
        return self._centre

    def grid(self, lines=4):
        """Grid lines every few degrees: [(axis, value, [[(x, y)]])]. axis "lon" lines run north-south."""
        lon0, lat0 = self.centre()
        wide, high = self.span()
        step = next((s for s in STEPS if max(wide, high) / s <= lines + 1), STEPS[-1])
        out = []
        for axis, middle, along, middle2, along2 in (("lon", lon0, wide, lat0, high), ("lat", lat0, high, lon0, wide)):
            first = math.floor((middle - along) / step) * step
            v = first
            while v <= middle + along + 1e-9:
                if axis == "lat" and abs(v) > 89:
                    v += step
                    continue
                samples = [middle2 - along2 + 2 * along2 * i / 40 for i in range(41)]
                if axis == "lon":
                    line = [self.point(v, max(-89.9, min(89.9, t))) for t in samples]
                else:
                    line = [self.point(t, v) for t in samples]
                parts = clip_line(line, *self.box)
                if parts:
                    out.append((axis, round(v / step) * step, parts))
                v += step
        return out, step


def around(frame, box):
    """A View with the projection and scale of a core.Frame, covering box (left, top, right, bottom) on the page: what
    lies around a thematic map, cut to its frame, lines up with the units the Frame placed."""
    s, (x0, y0, x1, y1) = frame.scale, box
    w, h = (x1 - x0) / s, (y1 - y0) / s
    left, up = frame.x0 - (frame.x - x0) / s, frame.y1 + (frame.y - y0) / s
    return View(frame.project, left + w / 2, up - h / 2, w, h, x0, y0, x1 - x0)


def scale_bar(width, scale):
    """A round length close to a fifth of the map width: (text, page units)."""
    target = width / scale / 5  # metres
    base = 10 ** math.floor(math.log10(target))
    metres = max(m * base for m in (1, 2, 5) if m * base <= target)
    text = f"{metres / 1000:g} km" if metres >= 1000 else f"{metres:g} m"
    return text, metres * scale


def context_level(width_m, levels):
    """Which admin level gives useful context lines for a map this many metres wide."""
    want = 1 if width_m > 400_000 else 2 if width_m > 100_000 else 3
    have = [n for n in levels if n >= 1]
    return min(want, max(have)) if have else 0


def overlaps(a, b):
    """Two (west, south, east, north) boxes share some area."""
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


def bounds(geometry):
    pts = [p for r in rings(geometry) for p in r]
    return min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)


def level_names(catalogue, iso, levels):
    """{level: "Admin 2 (116 units)"}, with the everyday name when the catalogue has one, starting with a capital letter
    (the data has "province (provinsi)" as well as "Province")."""
    known = catalogue.get("countries", {}).get(iso, {}).get("levels", {})
    out = {}
    for n, count in levels.items():
        name = (known.get(str(n)) or {}).get("name")
        name = name and name[:1].upper() + name[1:]
        out[n] = t("location.level_named", name=name, n=n, count=count) if name else t("location.level_plain", n=n, count=count)
    return out
