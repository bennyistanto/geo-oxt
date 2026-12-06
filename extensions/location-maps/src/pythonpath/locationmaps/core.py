"""Boundary packs and projection. Standard library only."""
import gzip
import json
import math
from pathlib import Path

RADIUS = 6371007.181  # metres, sphere with the same area as the WGS 84 ellipsoid


def load_pack(path):
    with gzip.open(path, "rt", encoding="utf8") as f:
        return json.load(f)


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
        feats = load_pack(path)["features"]
        c = out.setdefault(iso, {"name": iso.upper(), "levels": {}, "areas": []})
        if level == 0:
            c["name"] = feats[0]["properties"]["name"]
            continue
        c["levels"][level] = len(feats)
        if level == 1:
            c["areas"] = sorted(((f["properties"]["code"], f["properties"]["name"]) for f in feats), key=lambda a: a[1])
    return out


def rings(geometry):
    """All rings of a Polygon or MultiPolygon. Holes are separate rings, filled by the even-odd rule."""
    polys = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
    return [ring for poly in polys for ring in poly]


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
        pts = [p for g in geometries for r in rings(g) for p in r]
        lons, lats = [p[0] for p in pts], [p[1] for p in pts]
        self.project = laea(*middle(lons, lats))
        xy = [self.project(*p[:2]) for p in pts]
        self.x0, self.y1 = min(p[0] for p in xy), max(p[1] for p in xy)
        w, h = max(p[0] for p in xy) - self.x0, self.y1 - min(p[1] for p in xy)
        self.scale = min(width / w, height / h)  # page units per metre
        self.x, self.y = x, y
        self.width, self.height = w * self.scale, h * self.scale

    def rings(self, geometry):
        out = []
        for ring in rings(geometry):
            pts = []
            for p in ring:
                px, py = self.project(*p[:2])
                q = (round(self.x + (px - self.x0) * self.scale), round(self.y + (self.y1 - py) * self.scale))
                if not pts or q != pts[-1]:
                    pts.append(q)
            if len(pts) > 3:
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
    for i in range(1, lines):
        y = top + (bottom - top) * i / lines
        for left, right in _spans(rings, y):
            x, room = (left + right) / 2, math.inf
            for yy in (y - height / 2, y - height / 4, y, y + height / 4, y + height / 2):
                inside = [s for s in _spans(rings, yy) if s[0] <= x <= s[1]]
                room = min(room, 2 * min(x - inside[0][0], inside[0][1] - x) if inside else 0)
            key = (room, -abs(y - middle))
            if best is None or key > best[0]:
                best = (key, x, y, room)
    if best is None:
        return (min(p[0] for r in rings for p in r) + max(p[0] for r in rings for p in r)) / 2, middle, 0
    return best[1], best[2], best[3]
