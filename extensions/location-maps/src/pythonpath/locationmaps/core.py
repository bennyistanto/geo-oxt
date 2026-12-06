"""Boundary packs and projection. Standard library only."""
import bisect
import contextlib
import gzip
import json
import math
from pathlib import Path

RADIUS = 6371007.181  # metres, sphere with the same area as the WGS 84 ellipsoid
DEGREE = RADIUS * math.pi / 180  # metres in a degree along a great circle
# Rings smaller than MIN_RING across are left out, and vertices closer than MIN_STEP to the last one kept are skipped
# (page units, 1/100 mm). A whole-country map of Indonesia has 10,294 rings, 84% under 0.1 mm across: thinner than the
# border lines around them, and slow to draw. Both are first applied in longitude and latitude with half the distance,
# so that the many vertices too close to matter are never projected.
MIN_RING, MIN_STEP = 10, 3

_cache = None  # {(path, mtime, size): pack} while a command runs, see cached()
WORLD = Path(__file__).with_name("world.geojson.gz")  # every country's outline, coarse: tools/build_world.py


@contextlib.contextmanager
def cached():
    """Within it, a pack read once is not read again. One command reads the same pack several times (the table, the
    map, the title), and the largest take half a second each. Nothing is kept after the outermost one ends."""
    global _cache
    outer = _cache is None
    if outer:
        _cache = {}
    try:
        yield
    finally:
        if outer:
            _cache = None


def load_pack(path):
    key = None
    if _cache is not None:
        st = Path(path).stat()
        key = (str(path), st.st_mtime_ns, st.st_size)
        if key in _cache:
            return _cache[key]
    with gzip.open(path, "rt", encoding="utf8") as f:
        pack = json.load(f)
    if key is not None:
        _cache[key] = pack
    return pack


def count_units(path):
    """How many units a pack has, without reading it as JSON (a tenth of the time for the largest)."""
    with gzip.open(path, "rb") as f:
        n = f.read().count(b'{"type":"Feature",')
    return n or len(load_pack(path)["features"])  # a pack written with other spacing


def world():
    """The outlines of every country, for neighbours whose own packs are not on disk. Each feature has code, name, key
    (the file key of its packs, such as zmb or esp_2) and box (west, south, east, north)."""
    return load_pack(WORLD) if WORLD.exists() else {"type": "FeatureCollection", "pack": {}, "features": []}


def folders(packs):
    """One folder or a list of them, the first one first."""
    return [Path(packs)] if isinstance(packs, (str, Path)) else [Path(f) for f in packs]


def pack_path(packs, iso, level):
    """The file of one country and level. packs is a folder or a list of folders, searched in order."""
    for folder in folders(packs):
        path = folder / f"{iso}_adm{level}.geojson.gz"
        if path.exists():
            return path
    raise FileNotFoundError(f"no boundaries for {iso.upper()} adm{level}")


def pack_name(path):
    """(key, level) of a pack file: zmb_adm2.geojson.gz gives ("zmb", 2), esp_2_adm1.geojson.gz gives ("esp_2", 1)."""
    stem = Path(path).name[:-len(".geojson.gz")]
    key, level = stem.rsplit("_adm", 1)
    return key, int(level)


def pack(packs, iso, level):
    return load_pack(pack_path(packs, iso, level))


def select(pack, area=None):
    """The units of a pack, or only those inside one adm1 unit."""
    return [f for f in pack["features"] if area is None or area in (f["properties"]["code"], f["properties"].get("adm1_code"))]


def countries(packs):
    """{iso: {"name", "levels": {level: unit count}, "areas": [(code, name)]}} for every pack in the folders.

    A country and level found in more than one folder is taken from the first.
    """
    out, seen = {}, set()
    paths = [p for f in folders(packs) if f.is_dir() for p in sorted(f.glob("*_adm[0-9].geojson.gz"))]
    for path in paths:
        iso, level = pack_name(path)
        if (iso, level) in seen:
            continue
        seen.add((iso, level))
        c = out.setdefault(iso, {"name": iso.upper(), "levels": {}, "areas": []})
        if level >= 2:  # only the count is needed
            c["levels"][level] = count_units(path)
            continue
        feats = load_pack(path)["features"]
        if level == 0:
            c["name"] = feats[0]["properties"]["name"]
            continue
        c["levels"][level] = len(feats)
        c["areas"] = sorted(((f["properties"]["code"], f["properties"]["name"]) for f in feats), key=lambda a: a[1])
    return out


def rings(geometry):
    """All rings of a Polygon or MultiPolygon. Holes are separate rings, filled by the even-odd rule."""
    polys = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
    return [ring for poly in polys for ring in poly]


def thinned(ring, step):
    """A ring without the vertices closer than step metres, in both directions, to the last one kept. Measured in
    degrees at the ring's widest latitude, so no step is ever longer than asked. The last vertex is always kept."""
    if len(ring) < 8:
        return ring
    dlat = step / DEGREE
    dlon = dlat / max(math.cos(math.radians(min(abs(p[1]) for p in ring))), 0.01)
    out = [ring[0]]
    lon, lat = ring[0][0], ring[0][1]
    for p in ring:
        if abs(p[0] - lon) > dlon or abs(p[1] - lat) > dlat:
            out.append(p)
            lon, lat = p[0], p[1]
    if out[-1] is not ring[-1]:
        out.append(ring[-1])
    return out


def ring_bounds(ring):
    """(west, south, east, north) of one ring."""
    lons, lats = [p[0] for p in ring], [p[1] for p in ring]
    return min(lons), min(lats), max(lons), max(lats)


def too_small(box, scale, size):
    """A ring whose (west, south, east, north) box is under size page units across at scale page units per metre,
    with room to spare for the projection, which is checked again later."""
    w, s, e, n = box
    across = max((n - s) * DEGREE, (e - w) * DEGREE * math.cos(math.radians(min(abs(s), abs(n)) if s * n > 0 else 0)))
    return across * scale * 2 < size


def middle(lons, lats):
    """(lon, lat) in the middle of points. Points on both sides of the 180th meridian (Fiji, Kiribati, Russia's east)
    lie close together when measured from 0 to 360, so their middle is found there, not near longitude 0."""
    w, e = min(lons), max(lons)
    lat = (min(lats) + max(lats)) / 2
    if e - w > 180:
        east = [x % 360 for x in lons]
        if max(east) - min(east) < e - w:
            m = (min(east) + max(east)) / 2 % 360
            return (m - 360 if m > 180 else m), lat
    return (w + e) / 2, lat


def laea(lon0, lat0):
    """Spherical Lambert azimuthal equal-area, so areas compare fairly between units."""
    l0, p0 = math.radians(lon0), math.radians(lat0)
    s0, c0 = math.sin(p0), math.cos(p0)

    def project(lon, lat):
        dl, p = math.radians(lon) - l0, math.radians(lat)
        s, c, cd = math.sin(p), math.cos(p), math.cos(dl)
        k = RADIUS * math.sqrt(2 / (1 + s0 * s + c0 * c * cd))
        return k * c * math.sin(dl), k * (c0 * s - s0 * c * cd)

    project.origin = (lon0, lat0)
    return project


class Frame:
    """Fits a set of geometries into a box on the page. Page units are 1/100 mm with y downwards."""

    def __init__(self, geometries, x, y, width, height):
        boxes = [ring_bounds(r) for g in geometries for r in rings(g)]
        lons = [b[0] for b in boxes] + [b[2] for b in boxes]
        self.project = laea(*middle(lons, [b[1] for b in boxes] + [b[3] for b in boxes]))
        # A first scale from the corners of every ring's box, close enough to thin the rings before projecting them
        corners = [self.project(b[i], b[j]) for b in boxes for i, j in ((0, 1), (0, 3), (2, 1), (2, 3))]
        guess = min(width / max(max(p[0] for p in corners) - min(p[0] for p in corners), 1.0),
                    height / max(max(p[1] for p in corners) - min(p[1] for p in corners), 1.0))
        self._step = MIN_STEP / 2 / guess  # metres
        self._xy = {id(g): self._projected(g) for g in geometries}
        xy = [p for rs in self._xy.values() for r in rs for p in r]
        self.x0, self.y1 = min(p[0] for p in xy), max(p[1] for p in xy)
        w, h = max(p[0] for p in xy) - self.x0, self.y1 - min(p[1] for p in xy)
        self.scale = min(width / w, height / h)  # page units per metre
        self.x, self.y = x, y
        self.width, self.height = w * self.scale, h * self.scale

    def _projected(self, geometry):
        return [[self.project(p[0], p[1]) for p in thinned(r, self._step)] for r in rings(geometry)]

    def rings(self, geometry):
        """The rings on the page. Rings under MIN_RING across are left out, except a geometry's largest, so every unit
        keeps a shape; vertices closer than MIN_STEP to the last one kept are skipped."""
        xy = self._xy.get(id(geometry)) or self._projected(geometry)
        out = self._page(xy, MIN_STEP) or self._page(xy, 0)  # a unit too small for the step keeps its tiny shape
        if len(out) > 1:
            size = [max(max(p[0] for p in r) - min(p[0] for p in r), max(p[1] for p in r) - min(p[1] for p in r)) for r in out]
            biggest = max(range(len(out)), key=size.__getitem__)
            out = [r for i, r in enumerate(out) if i == biggest or size[i] >= MIN_RING]
        return out

    def _page(self, xy, step):
        out = []
        for ring in xy:
            pts = []
            for px, py in ring:
                q = (round(self.x + (px - self.x0) * self.scale), round(self.y + (self.y1 - py) * self.scale))
                if not pts or abs(q[0] - pts[-1][0]) > step or abs(q[1] - pts[-1][1]) > step:
                    pts.append(q)
            if len(pts) > 2 and abs(pts[0][0] - pts[-1][0]) <= step and abs(pts[0][1] - pts[-1][1]) <= step:
                pts.pop()
            if len(pts) > 2:
                out.append(pts)
        return out

    def scale_bar(self):
        """A round length close to a fifth of the map width: (kilometres, page units)."""
        target = self.width / self.scale / 5000
        base = 10 ** math.floor(math.log10(target))
        km = max(m * base for m in (1, 2, 5) if m * base <= target)
        return km, km * 1000 * self.scale


def _spans(rings, y):
    """The parts of a horizontal line at y that lie inside the rings, by the even-odd rule: [(left, right)]."""
    xs = sorted(x1 + (y - y1) * (x2 - x1) / (y2 - y1)
                for r in rings for (x1, y1), (x2, y2) in zip(r, r[1:] + r[:1]) if (y1 <= y) != (y2 <= y))
    return list(zip(xs[::2], xs[1::2]))


def _all_spans(rings, ys):
    """_spans() for many heights at once, reading each edge once: {y: [(left, right)]}."""
    order = sorted(set(ys))
    hits = {y: [] for y in order}
    for r in rings:
        for (x1, y1), (x2, y2) in zip(r, r[1:] + r[:1]):
            if y1 == y2:
                continue
            lo, hi = (y1, y2) if y1 < y2 else (y2, y1)
            k = (x2 - x1) / (y2 - y1)
            for j in range(bisect.bisect_left(order, lo), bisect.bisect_left(order, hi)):  # lo <= y < hi, as in _spans
                y = order[j]
                hits[y].append(x1 + (y - y1) * k)
    out = {}
    for y, xs in hits.items():
        xs.sort()
        out[y] = list(zip(xs[::2], xs[1::2]))
    return out


def label_spot(rings, height, lines=24):
    """Where a label centred on a unit has the most horizontal room: (x, y, room).

    room is the widest label that fits inside the unit at that point, over the label's full height. Candidates are
    the middles of the inside parts of evenly spaced horizontal lines, and ties go to the one nearest the middle.
    """
    ys = [p[1] for r in rings for p in r]
    if not ys:
        return 0, 0, 0
    top, bottom = min(ys), max(ys)
    middle, best = (top + bottom) / 2, None
    offsets = (-height / 2, -height / 4, 0, height / 4, height / 2)
    spans = _all_spans(rings, [top + (bottom - top) * i / lines + d for i in range(1, lines) for d in offsets])
    for i in range(1, lines):
        y = top + (bottom - top) * i / lines
        for left, right in spans[y]:
            x, room = (left + right) / 2, math.inf
            for yy in (y + d for d in offsets):
                inside = [s for s in spans[yy] if s[0] <= x <= s[1]]
                room = min(room, 2 * min(x - inside[0][0], inside[0][1] - x) if inside else 0)
            key = (room, -abs(y - middle))
            if best is None or key > best[0]:
                best = (key, x, y, room)
    if best is None:
        return (min(p[0] for r in rings for p in r) + max(p[0] for r in rings for p in r)) / 2, middle, 0
    return best[1], best[2], best[3]
