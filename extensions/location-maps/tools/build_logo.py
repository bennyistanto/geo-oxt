"""Draw the extension logo into assets/: "the table becomes the map".
Spreadsheet cells on the left loosen into irregular map regions on the right,
coloured in five quantile classes of ColorBrewer YlGnBu, with one area in amber.
Run:  python tools/build_logo.py      (writes assets/logo.svg and logo-<px>.png)
      python tools/build_logo.py 5    (tries another layout, logo-try-5.png in the current folder)"""
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, FancyBboxPatch
from matplotlib.path import Path as MPath
import shapely
from shapely.geometry import Point, MultiPoint, box

OUT = Path(__file__).resolve().parents[1] / "assets"
SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 23
N = 9
BG = "#0D1828"
LINE = "#C9D6E8"
RAMP = ["#C7E9B4", "#7FCDBB", "#41B6C4", "#1D91C0", "#225EA8"]   # ColorBrewer YlGnBu
ACCENT = "#F6B04A"


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def build():
    rng = np.random.default_rng(SEED)
    h = 2.0 / N
    c = -1 + h / 2 + h * np.arange(N)
    X, Y = np.meshgrid(c, c)
    pts = np.c_[X.ravel(), Y.ravel()]
    t = smooth(-0.55, 0.75, pts[:, 0])
    pts = pts + (rng.uniform(-0.5, 0.5, pts.shape) * h * 0.95) * t[:, None]
    lens = Point(0, 0).buffer(1.0, 256)
    vor = shapely.voronoi_polygons(MultiPoint(pts), extend_to=box(-3, -3, 3, 3))
    cells = []
    for poly in vor.geoms:
        inside = [i for i, p in enumerate(pts) if poly.contains(Point(p))]
        if not inside:
            continue
        i = inside[0]
        g = poly.intersection(lens)
        if g.is_empty or g.area < 1e-4:
            continue
        cells.append((pts[i], t[i], g))
    return cells


def patch_of(geom, **kw):
    verts, codes = [], []
    polys = getattr(geom, "geoms", [geom])
    for p in polys:
        for ring in [p.exterior, *p.interiors]:
            xy = np.asarray(ring.coords)
            verts += xy.tolist(); codes += [MPath.MOVETO] + [MPath.LINETO] * (len(xy) - 2) + [MPath.CLOSEPOLY]
    return PathPatch(MPath(verts, codes), **kw)


def mix(c1, c2, a):
    c1 = np.array(matplotlib.colors.to_rgb(c1)); c2 = np.array(matplotlib.colors.to_rgb(c2))
    return tuple(c1 * (1 - a) + c2 * a)


def draw(path, px, cells, ring=True):
    fig = plt.figure(figsize=(1, 1), dpi=px)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(-1.28, 1.28); ax.set_ylim(-1.28, 1.28)
    ax.set_aspect("equal"); ax.axis("off"); fig.patch.set_alpha(0)
    ax.add_patch(FancyBboxPatch((-1.28, -1.28), 2.56, 2.56, boxstyle="round,pad=0,rounding_size=0.45",
                                fc=BG, ec="none"))
    lw = px / 512
    vals = np.array([0.5 + 0.5 * np.sin(2.4 * p[0] + 1.7 * p[1] + 0.9) * np.cos(1.5 * p[1] - 0.5 * p[0])
                     for p, t, g in cells])
    alph = np.array([smooth(0.15, 0.85, t) for p, t, g in cells])
    brk = np.quantile(vals[alph > 0.3], [0.2, 0.4, 0.6, 0.8])          # quantile classes
    cand = [i for i, (p, t, g) in enumerate(cells) if p[0] > 0.35 and abs(p[1]) < 0.35]
    best = max(cand, key=lambda i: cells[i][2].area)
    for i, (p, t, g) in enumerate(cells):
        k = int(np.searchsorted(brk, vals[i]))
        shrunk = g.buffer(-0.024, join_style="round").buffer(0.010, join_style="round")
        if shrunk.is_empty:
            continue
        a = alph[i]
        if i == best:
            ax.add_patch(patch_of(shrunk, fc=ACCENT, ec="none", zorder=4))
            continue
        if a < 0.98:
            ax.add_patch(patch_of(shrunk, fc="none", ec=LINE, lw=0.9 * lw, alpha=0.6 * (1 - a), zorder=3))
        if a > 0.02:
            ax.add_patch(patch_of(shrunk, fc=mix(BG, RAMP[k], a), ec="none", zorder=2))
    if ring:
        from matplotlib.patches import Circle
        ax.add_patch(Circle((0, 0), 1.075, fc="none", ec=LINE, lw=1.0 * lw, alpha=0.35, zorder=5))
    fig.savefig(path, dpi=px, transparent=True)
    plt.close(fig)


if __name__ == "__main__":
    cells = build()
    if len(sys.argv) > 1:                      # trying seeds
        draw(Path(f"logo-try-{SEED}.png"), 512, cells)
    else:                                      # the chosen logo
        OUT.mkdir(exist_ok=True)
        draw(OUT / "logo.svg", 512, cells)
        for px in (512, 256, 128, 64):
            draw(OUT / f"logo-{px}.png", px, cells)
    print("ok", len(cells))
