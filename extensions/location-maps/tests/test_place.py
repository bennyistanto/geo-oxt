"""Location maps without LibreOffice: coordinates, extent, clipping, grid."""
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "pythonpath"))
from locationmaps import core, place  # noqa: E402

PACKS = ROOT / "tests" / "packs"  # Zambia: test data, not shipped


@pytest.mark.parametrize("text, axis, want", [
    ("-15.4167", "lat", -15.4167), ("15.4167 S", "lat", -15.4167), ("S 15.4167", "lat", -15.4167),
    ("15°25'00\"S", "lat", -(15 + 25 / 60)), ("15 25 30 S", "lat", -(15 + 25 / 60 + 30 / 3600)),
    ("28,2833", "lon", 28.2833), ("28°17′E", "lon", 28 + 17 / 60), ("-0 30", "lon", -0.5), ("12 w", "lon", -12)])
def test_parse_coord(text, axis, want):
    assert place.parse_coord(text, axis) == pytest.approx(want)


@pytest.mark.parametrize("text, axis", [("", "lat"), ("abc", "lat"), ("15 E", "lat"), ("91", "lat"), ("181", "lon"),
                                        ("-15 S", "lat"), ("15 70", "lat"), ("1 2 3 4", "lon")])
def test_parse_coord_refuses(text, axis):
    with pytest.raises(ValueError):
        place.parse_coord(text, axis)


@pytest.mark.parametrize("v, axis, step, want", [(28, "lon", 1, "28°E"), (-15.5, "lat", 0.5, "15°30'S"), (-15.25, "lat", 0.25, "15°15'S"),
                                                 (0.02, "lon", 0.02, "0.02°E"), (-0.0, "lat", 1, "0°N")])
def test_degrees(v, axis, step, want):
    assert place.degrees(v, axis, step) == want


def test_box_must_be_a_box():
    with pytest.raises(ValueError):
        place.check_box(29, -16, 27.5, -15)


def _view(kind, around, **kw):
    return place.View(*place.extent(kind, around, **kw), 0, 0, 16000)


def test_point_extent_and_centre():
    v = _view("point", 50, point=(28.2833, -15.4167))
    assert v.width == 16000 and v.height == pytest.approx(16000 * place.ASPECT)
    assert v.point(28.2833, -15.4167) == pytest.approx((8000, 6000))
    assert v.width / v.scale == pytest.approx(50_000)
    assert v.centre() == pytest.approx((28.2833, -15.4167), abs=1e-6)


@pytest.mark.parametrize("around", [1, 2, 3])
def test_box_fits_inside_and_fills_its_share(around):
    box = (27.5, -16.0, 29.0, -15.0)
    v = _view("box", around, box=box)
    r = v.rings({"type": "Polygon", "coordinates": [place.box_ring(*box)]})[0]
    xs, ys = [p[0] for p in r], [p[1] for p in r]
    assert min(xs) >= 0 and max(xs) <= v.width and min(ys) >= 0 and max(ys) <= v.height
    share = max((max(xs) - min(xs)) / v.width, (max(ys) - min(ys)) / v.height)
    assert share == pytest.approx(1 / around, rel=0.02)


def test_admin_area_is_in_the_middle():
    unit = next(f for f in core.pack(PACKS, "zmb", 2)["features"] if f["properties"]["code"] == "ZM101001")
    v = _view("admin", 2, geometry=unit["geometry"])
    pts = [p for r in v.rings(unit["geometry"]) for p in r]
    mx = (min(p[0] for p in pts) + max(p[0] for p in pts)) / 2
    my = (min(p[1] for p in pts) + max(p[1] for p in pts)) / 2
    assert mx == pytest.approx(v.width / 2, abs=20) and my == pytest.approx(v.height / 2, abs=20)


def test_clip_keeps_the_inside():
    square = [(-10, -10), (10, -10), (10, 10), (-10, 10)]
    out = place.clip(square, 0, 0, 20, 20)
    assert sorted(out) == sorted([(0, 0), (10, 0), (10, 10), (0, 10)])
    assert place.clip([(30, 30), (40, 30), (40, 40)], 0, 0, 20, 20) == []


def test_clip_line_cuts_at_the_edges():
    parts = place.clip_line([(-5, 5), (25, 5), (25, 15), (-5, 15)], 0, 0, 20, 20)
    assert parts == [[(0, 5), (20, 5)], [(20, 15), (0, 15)]]


def test_rings_outside_the_view_are_dropped():
    v = _view("point", 10, point=(28.2833, -15.4167))
    far = {"type": "Polygon", "coordinates": [place.box_ring(0, 0, 1, 1)]}
    assert v.rings(far) == []
    zambia = core.pack(PACKS, "zmb", 0)["features"][0]["geometry"]
    r = v.rings(zambia)  # Lusaka is inside Zambia, so the whole view is covered
    pts = [p for ring in r for p in ring]
    assert pts and all(0 <= x <= v.width and 0 <= y <= v.height for x, y in pts)



def test_rings_too_small_to_see_are_dropped_and_thinned():
    v = _view("point", 1000, point=(28.2833, -15.4167))  # about 0.012 mm a kilometre: a 100 m islet is far below 0.1 mm
    islet = {"type": "Polygon", "coordinates": [place.box_ring(28.0, -15.0, 28.001, -14.999)]}
    assert v.rings(islet) == []
    big = {"type": "Polygon", "coordinates": [place.box_ring(27, -16, 29, -14, n=2000)]}
    ring = v.rings(big)[0]
    steps = [max(abs(a[0] - b[0]), abs(a[1] - b[1])) for a, b in zip(ring, ring[1:])]
    assert len(ring) < 4 * 2000 / 2 and min(steps) > place.MIN_STEP  # edges divided every 0.02 mm or so

def test_grid_lines_are_round_and_inside():
    v = _view("point", 250, point=(28.2833, -15.4167))
    lines, step = v.grid()
    assert step in place.STEPS and 2 <= len([1 for a, _, _ in lines if a == "lon"]) <= 6
    for axis, value, parts in lines:
        assert abs(value / step - round(value / step)) < 1e-9
        assert all(0 <= x <= v.width + 1e-6 and 0 <= y <= v.height + 1e-6 for part in parts for x, y in part)


@pytest.mark.parametrize("width, levels, want", [(1_000_000, [0, 1, 2, 3], 1), (200_000, [0, 1, 2, 3], 2), (50_000, [0, 1, 2, 3], 3),
                                                 (50_000, [0, 1], 1), (50_000, [0], 0)])
def test_context_level(width, levels, want):
    assert place.context_level(width, levels) == want


def test_scale_bar_reads_in_metres_when_short():
    assert place.scale_bar(16000, 16000 / 2000)[0] == "200 m"
    text, length = place.scale_bar(16000, 16000 / 500_000)
    assert text == "100 km" and length == pytest.approx(3200)


def test_complete_location_corrects():
    p = place.complete_location({"show": "nonsense", "around": 7, "north": 0, "point": ["1", "2"]})
    assert p["show"] == "admin" and p["around"] == 2 and p["north"] is False and p["point"] == [1.0, 2.0]
    assert place.complete_location({"show": "point", "around": "25"})["around"] == 25


def test_packs_from_several_folders(tmp_path):
    (tmp_path / "zmb_adm1.geojson.gz").write_bytes((PACKS / "zmb_adm1.geojson.gz").read_bytes())
    assert core.pack_path([tmp_path, PACKS], "zmb", 1).parent == tmp_path
    assert core.pack_path([tmp_path, PACKS], "zmb", 2).parent == PACKS
    assert core.countries([tmp_path, PACKS])["zmb"]["levels"] == {1: 10, 2: 116, 3: 156}
    with pytest.raises(FileNotFoundError):
        core.pack_path([tmp_path], "zmb", 4)


def test_level_names_from_the_catalogue():
    cat = {"countries": {"zmb": {"levels": {"1": {"name": "Province"}, "2": {"name": None}}}}}
    assert place.level_names(cat, "zmb", {1: 10, 2: 116}) == {1: "Province (admin 1, 10 units)", 2: "Admin 2 (116 units)"}


def test_parse_markers():
    text = "-15.4167, 28.2833, Lusaka\n\n12 58 S; 28 38 E; Ndola, Copperbelt\n-13,5\t27,25\n-10.2, 31.1"
    assert place.parse_markers(text) == [
        [pytest.approx(28.2833), pytest.approx(-15.4167), "Lusaka"],
        [pytest.approx(28 + 38 / 60), pytest.approx(-(12 + 58 / 60)), "Ndola, Copperbelt"],
        [27.25, -13.5, ""], [31.1, -10.2, ""]]


def test_parse_markers_keeps_commas_in_labels():
    assert place.parse_markers("-15, 28, Lusaka, the capital")[0][2] == "Lusaka, the capital"


@pytest.mark.parametrize("text, line", [("-15.4, 28.3\nabc", 2), ("-15.4", 1), ("95, 28", 1)])
def test_parse_markers_names_the_line(text, line):
    with pytest.raises(ValueError, match=f"line {line}"):
        place.parse_markers(text)


def test_markers_round_trip():
    markers = [[28.2833, -15.4167, "Lusaka"], [31.1, -10.2, ""]]
    assert place.parse_markers(place.markers_text(markers)) == markers


def test_complete_location_keeps_good_markers():
    p = place.complete_location({"markers": [[28, -15, "A"], [200, 0, "far"], ["x", 1], [30, -12]],
                                 "marker_symbol": "hexagon", "marker_colour": "pink", "note": "  Source: me  "})
    assert p["markers"] == [[28.0, -15.0, "A"], [30.0, -12.0, ""]]
    assert p["marker_symbol"] == "circle" and p["marker_colour"] == "blue" and p["note"] == "Source: me"


def test_star_has_ten_points_around_the_middle():
    pts = place.star(100, 100, 50)
    assert len(pts) == 10 and pts[0] == pytest.approx((100, 50))
    assert max(math.hypot(x - 100, y - 100) for x, y in pts) == pytest.approx(50)
