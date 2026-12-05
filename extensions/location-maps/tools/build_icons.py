"""Draw the two toolbar icons into src/icons. Needs Pillow."""
import math
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "src" / "icons"
EDGE = (70, 96, 120, 255)
AREAS = (((2, 8), (11, 3), (13, 13), (4, 17)), (0x9E, 0xCA, 0xE1)), (((11, 3), (22, 7), (20, 14), (13, 13)), (0x31, 0x82, 0xBD)), \
        (((4, 17), (13, 13), (20, 14), (21, 21), (9, 22)), (0xDE, 0xEB, 0xF7))


def icon(size, gear):
    k = size * 8 / 24  # drawn eight times larger, then reduced
    im = Image.new("RGBA", (size * 8, size * 8))
    d = ImageDraw.Draw(im)
    for points, colour in AREAS:
        pts = [(x * k, y * k) for x, y in points]
        d.polygon(pts, fill=colour + (255,))
        d.line(pts + pts[:1], fill=EDGE, width=round(1.2 * k), joint="curve")
    if gear:
        cx, cy = 16.5 * k, 16.5 * k
        teeth = [(cx + r * k * math.cos(a), cy + r * k * math.sin(a)) for i in range(32)
                 for a, r in [(math.pi * i / 16, 7.2 if i % 4 in (0, 1) else 5.4)]]
        d.polygon(teeth, fill=(90, 90, 90, 255), outline=(255, 255, 255, 255), width=round(0.9 * k))
        d.ellipse([cx - 2.4 * k, cy - 2.4 * k, cx + 2.4 * k, cy + 2.4 * k], fill=(255, 255, 255, 255))
    return im.resize((size, size), Image.LANCZOS)


OUT.mkdir(exist_ok=True)
for name, gear in (("map", False), ("settings", True)):
    for size in (16, 26):
        icon(size, gear).save(OUT / f"{name}_{size}.png", optimize=True)
