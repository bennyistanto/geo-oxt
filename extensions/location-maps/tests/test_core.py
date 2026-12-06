import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "pythonpath"))
from locationmaps import core  # noqa: E402

PACK = ROOT / "tests" / "packs" / "zmb_adm2.geojson.gz"  # Zambia: test data, not shipped


def test_projection_matches_proj():
    pyproj = pytest.importorskip("pyproj")
    t = pyproj.Transformer.from_crs("+proj=longlat +R=6371007.181", "+proj=laea +lat_0=-13 +lon_0=28 +R=6371007.181", always_xy=True)
    f = core.laea(28, -13)
    for lon in (22, 25.5, 28, 33.7):
        for lat in (-18, -13, -8.2):
            assert f(lon, lat) == pytest.approx(t.transform(lon, lat), abs=0.01)


def test_drawn_areas_match_official_areas():
    pack = core.load_pack(PACK)
    fr = core.Frame([f["geometry"] for f in pack["features"]], 0, 0, 160000, 160000)
    for f in pack["features"]:
        a = sum(abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(r, r[1:] + r[:1]))) / 2 for r in fr.rings(f["geometry"])[:1])
        if len(core.rings(f["geometry"])) == 1:
            assert a / fr.scale ** 2 / 1e6 == pytest.approx(f["properties"]["area_km2"], rel=0.01)


def test_frame_fits_box():
    pack = core.load_pack(PACK)
    fr = core.Frame([f["geometry"] for f in pack["features"]], 1000, 2000, 16000, 12000)
    pts = [p for f in pack["features"] for r in fr.rings(f["geometry"]) for p in r]
    assert min(p[0] for p in pts) == 1000 and min(p[1] for p in pts) == 2000
    assert max(p[0] for p in pts) <= 17000 and max(p[1] for p in pts) <= 14000
    km, length = fr.scale_bar()
    assert km == 200 and length < fr.width / 4


def test_countries_and_areas():
    c = core.countries(PACK.parent)["zmb"]
    assert c["name"] == "Zambia" and c["levels"] == {1: 10, 2: 116, 3: 156}
    assert ("ZM105", "Lusaka") in c["areas"] and len(c["areas"]) == 10
    pack = core.load_pack(PACK)
    assert sum(len(core.select(pack, code)) for code, _ in c["areas"]) == len(core.select(pack)) == 116


def _inside(rings, x, y):
    return any(a <= x <= b for a, b in core._spans(rings, y))


@pytest.mark.parametrize("level", [1, 2, 3])
def test_label_spot_inside_every_unit(level):
    """Every label point is inside its unit, and a label as wide as the room fits there over its full height.

    Units thinner than a line of 6 pt text on a whole-country map have no room (2 of 116 at adm2, 22 of 156 at adm3).
    """
    feats = core.load_pack(PACK.parent / f"zmb_adm{level}.geojson.gz")["features"]
    frame = core.Frame([f["geometry"] for f in feats], 0, 0, 16000, 16000)
    high, none = 6 * 35.28 * 1.2, 0
    for f in feats:
        r = frame.rings(f["geometry"])
        x, y, room = core.label_spot(r, high)
        none += room == 0
        assert _inside(r, x, y)
        for dy in (-high / 2, 0, high / 2):
            for dx in (-room / 2 * 0.999, room / 2 * 0.999):
                assert room == 0 or _inside(r, x + dx, y + dy), f["properties"]["code"]
    assert none <= 0.15 * len(feats)


def test_label_spot_prefers_wide_part():
    ell = [[(0, 0), (300, 0), (300, 20), (20, 20), (20, 300), (0, 300)]]
    assert core.label_spot(ell, 10) == (150.0, 12.5, 300.0)
    holed = [[(0, 0), (100, 0), (100, 100), (0, 100)], [(40, 40), (60, 40), (60, 60), (40, 60)]]
    x, y, room = core.label_spot(holed, 10)
    assert room == 100 and not 35 <= y <= 65


def test_pack_names_with_longer_keys():
    assert core.pack_name("zmb_adm2.geojson.gz") == ("zmb", 2)
    assert core.pack_name(Path("x") / "esp_2_adm1.geojson.gz") == ("esp_2", 1)


def test_middle_across_the_180th_meridian():
    assert core.middle([20, 30], [-10, -20]) == (25, -15)
    lon, lat = core.middle([177.0, 179.9, -179.9, -178.0], [-16, -19, -16, -17])  # Fiji
    assert abs(abs(lon) - 179.5) < 0.01 and lat == -17.5
    assert core.middle([-170, 170], [0, 0])[0] in (180, -180)


def test_thinned_keeps_the_ends_and_no_step_shorter_than_asked():
    ring = [(28 + i * 1e-5, -15 + (i % 3) * 1e-5) for i in range(1000)] + [(28.0, -15.0)]
    out = core.thinned(ring, 100)  # metres
    assert out[0] is ring[0] and out[-1] is ring[-1] and 5 < len(out) < 100
    step = 100 / core.DEGREE
    for a, b in zip(out[:-2], out[1:-1]):
        assert abs(a[0] - b[0]) > step or abs(a[1] - b[1]) > step
    short = ring[:7]
    assert core.thinned(short, 1e6) is short  # too few points to thin


def test_too_small_never_drops_what_the_page_would_keep():
    box = (28.0, -15.0, 28.01, -14.99)  # about 1.1 km across
    assert core.too_small(box, 0.001, 10)  # 1.1 mm a km... 1.1 units: far under 10
    assert not core.too_small(box, 0.01, 10)  # 11 units: kept
    assert not core.too_small(box, 0.006, 10)  # 6.6 units, but within the factor of 2 kept for the projection


def test_count_units_matches_the_pack():
    assert core.count_units(PACK) == len(core.load_pack(PACK)["features"])


def test_packs_are_read_once_within_cached():
    a = core.load_pack(PACK)
    assert core.load_pack(PACK) is not a
    with core.cached():
        b = core.load_pack(PACK)
        with core.cached():
            assert core.load_pack(PACK) is b
        assert core.load_pack(PACK) is b  # the inner one ending keeps the cache
    assert core._cache is None and core.load_pack(PACK) is not b


def test_all_spans_matches_spans():
    pack = core.load_pack(PACK)
    fr = core.Frame([f["geometry"] for f in pack["features"]], 0, 0, 16000, 16000)
    for f in pack["features"][:20]:
        r = fr.rings(f["geometry"])
        ys = [p[1] for ring in r for p in ring]
        heights = [min(ys) + (max(ys) - min(ys)) * i / 17 for i in range(18)] + ys[:5]  # vertices on the line too
        spans = core._all_spans(r, heights)
        for y in heights:
            assert spans[y] == core._spans(r, y)


def test_frame_keeps_a_unit_smaller_than_a_step():
    big = {"type": "Polygon", "coordinates": [[(20, -18), (34, -18), (34, -8), (20, -8), (20, -18)]]}
    tiny = {"type": "Polygon", "coordinates": [[(28, -15), (28.002, -15), (28.002, -14.998), (28, -14.998), (28, -15)]]}
    fr = core.Frame([big, tiny], 0, 0, 16000, 16000)  # the tiny one is about 2.4 page units across, under MIN_STEP
    assert len(fr.rings(tiny)) == 1 and len(fr.rings(big)) == 1

