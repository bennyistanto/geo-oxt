"""Draw the extension logo into assets/: "the spreadsheet wrapped round the Earth".
A globe whose graticule cells are spreadsheet cells: plain grid on the left, filling on the right with the five
quantile classes of ColorBrewer YlGnBu, as in Location Maps' logo; one geodesic in amber between two points, the
shortest path GEO_DIST measures.
Run:  python tools/build_logo.py          (writes assets/logo.svg and logo-<px>.png)
      python tools/build_logo.py try DIR  (writes DIR/logo-try-<px>.png only, for a look)"""
import math
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, FancyBboxPatch, PathPatch  # noqa: E402
from matplotlib.path import Path as MPath  # noqa: E402
from shapely.geometry import Point, Polygon  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "assets"
BG = "#0D1828"                                                   # as Location Maps
LINE = "#C9D6E8"
RAMP = ["#C7E9B4", "#7FCDBB", "#41B6C4", "#1D91C0", "#225EA8"]   # ColorBrewer YlGnBu
ACCENT = "#F6B04A"
LAT0, LON0 = 22.0, 112.0       # the centre of the view
STEP = 20                      # degrees per cell
ARC = ((-10.0, 50.0), (60.0, 170.0))  # a route from the plain grid to the coloured cells, bowing like a flight path
R = 1.0


def ortho(lat, lon):
    """(x, y, front) of an orthographic view centred on LAT0, LON0."""
    p, l = np.radians(lat), np.radians(lon - LON0)
    p0 = math.radians(LAT0)
    x = np.cos(p) * np.sin(l)
    y = math.cos(p0) * np.sin(p) - math.sin(p0) * np.cos(p) * np.cos(l)
    front = math.sin(p0) * np.sin(p) + math.cos(p0) * np.cos(p) * np.cos(l)
    return R * x, R * y, front


def visible(lats, lons):
    """The visible part of the ring through these points as a shapely polygon (points behind are pushed to the
    limb), or None."""
    x, y, f = ortho(lats, lons)
    if (f <= 0).all():
        return None
    r = np.hypot(x, y)
    k = np.where(f <= 0, R / np.maximum(r, 1e-9), 1.0)
    g = Polygon(np.c_[x * k, y * k]).buffer(0).intersection(Point(0, 0).buffer(R, 256))
    return None if g.is_empty or g.area < 1e-4 else g


def cell(lat1, lat2, lon1, lon2, n=24):
    """A graticule cell; at a pole, one cap for all longitudes."""
    if lat2 >= 90 or lat1 <= -90:
        edge = lat1 if lat2 >= 90 else lat2
        return visible(np.full(4 * n, edge), np.linspace(-180, 180, 4 * n))
    lats = np.r_[np.full(n, lat1), np.linspace(lat1, lat2, n), np.full(n, lat2), np.linspace(lat2, lat1, n)]
    lons = np.r_[np.linspace(lon1, lon2, n), np.full(n, lon2), np.linspace(lon2, lon1, n), np.full(n, lon1)]
    return visible(lats, lons)


def great_circle(a, b, n=200):
    """Points along the great circle from a to b (lat, lon in degrees)."""
    def xyz(lat, lon):
        p, l = math.radians(lat), math.radians(lon)
        return np.array([math.cos(p) * math.cos(l), math.cos(p) * math.sin(l), math.sin(p)])
    u, v = xyz(*a), xyz(*b)
    w = math.acos(float(np.clip(u @ v, -1, 1)))
    t = np.linspace(0, 1, n)[:, None]
    pts = (np.sin((1 - t) * w) * u + np.sin(t * w) * v) / math.sin(w)
    return np.degrees(np.arcsin(pts[:, 2])), np.degrees(np.arctan2(pts[:, 1], pts[:, 0]))


def patch_of(geom, **kw):
    verts, codes = [], []
    for p in getattr(geom, "geoms", [geom]):
        for ring in [p.exterior, *p.interiors]:
            xy = np.asarray(ring.coords)
            verts += xy.tolist()
            codes += [MPath.MOVETO] + [MPath.LINETO] * (len(xy) - 2) + [MPath.CLOSEPOLY]
    return PathPatch(MPath(verts, codes), **kw)


def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def mix(c1, c2, a):
    c1, c2 = np.array(matplotlib.colors.to_rgb(c1)), np.array(matplotlib.colors.to_rgb(c2))
    return tuple(c1 * (1 - a) + c2 * a)


def draw(path, px):
    fig = plt.figure(figsize=(1, 1), dpi=px)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(-1.28, 1.28)
    ax.set_ylim(-1.28, 1.28)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.patch.set_alpha(0)
    ax.add_patch(FancyBboxPatch((-1.28, -1.28), 2.56, 2.56, boxstyle="round,pad=0,rounding_size=0.45", fc=BG,
                                ec="none"))
    lw = px / 512                                                # line widths are in points: 1 pt = px / 72
    gap = 0.014 if px >= 128 else 0.026                          # the dark lines between cells
    cells = []
    edges = [-90] + list(range(-80, 81, STEP)) + [90]           # bands of STEP, and a small cap at each pole
    for lat1, lat2 in zip(edges, edges[1:]):
        polar = lat2 >= 90 or lat1 <= -90
        for lon1 in range(-180, -180 + STEP if polar else 180, STEP):
            g = cell(lat1, lat2, lon1, lon1 + STEP)
            if g is not None:
                c = g.centroid
                # a smooth field, classed by quantiles like a thematic map
                v = math.sin(2.1 * c.x + 1.3 * c.y + 0.7) * math.cos(1.7 * c.y - 0.6 * c.x)
                cells.append((g, c.x, v))
    fill = [smooth(-0.45, 0.55, x) for _, x, _ in cells]
    vals = np.array([v for _, _, v in cells])
    brk = np.quantile(vals[np.array(fill) > 0.3], [0.2, 0.4, 0.6, 0.8])
    for (g, x, v), a in zip(cells, fill):
        k = int(np.searchsorted(brk, v))
        shrunk = g.buffer(-gap, join_style="round")
        if shrunk.is_empty or shrunk.area < 0.006:  # slivers at the edge of the globe read as dashes
            continue
        if a < 0.98:
            ax.add_patch(patch_of(shrunk, fc="none", ec=LINE, lw=0.55 * lw, alpha=0.6 * (1 - a), zorder=3))
        if a > 0.02:
            ax.add_patch(patch_of(shrunk, fc=mix(BG, RAMP[k], a), ec="none", zorder=2))
    ax.add_patch(Circle((0, 0), R + 0.075, fc="none", ec=LINE, lw=1.0 * lw, alpha=0.35, zorder=5))
    a, b = ARC
    lat, lon = great_circle(a, b)
    x, y, _ = ortho(lat, lon)
    ax.plot(x, y, color=BG, lw=3.4 * lw, solid_capstyle="round", zorder=6)   # a dark edge so the arc reads
    ax.plot(x, y, color=ACCENT, lw=1.8 * lw, solid_capstyle="round", zorder=7)
    for p in (a, b):
        qx, qy, _ = ortho(*p)
        ax.add_patch(Circle((qx, qy), 0.075, fc=ACCENT, ec=BG, lw=1.2 * lw, zorder=8))
    fig.savefig(path, dpi=px, transparent=True)
    plt.close(fig)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "try":
        for px in (512, 64):
            draw(Path(sys.argv[2]) / f"logo-try-{px}.png", px)
    else:
        OUT.mkdir(exist_ok=True)
        draw(OUT / "logo.svg", 512)
        for px in (512, 256, 128, 64):
            draw(OUT / f"logo-{px}.png", px)
    print("ok")
