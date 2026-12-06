"""The rules build_pack.py uses to decide what to build. Needs geopandas and shapely, like the tool."""
import sys
from pathlib import Path

import numpy as np
import pytest

gpd = pytest.importorskip("geopandas")
shapely = pytest.importorskip("shapely")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build_pack  # noqa: E402


def square(x, y, size=1.0):
    return shapely.box(x, y, x + size, y + size)


def frame(rows):
    return gpd.GeoDataFrame(rows, geometry=[r.pop("geometry") for r in rows])


def levels():
    adm0 = frame([{"adm0_pcode": "XX", "geometry": square(0, 0, 2)}])
    adm1 = frame([{"adm0_pcode": "XX", "adm1_pcode": "XX1", "geometry": shapely.box(0, 0, 1, 2)},
                  {"adm0_pcode": "XX", "adm1_pcode": "XX2", "geometry": shapely.box(1, 0, 2, 2)}])
    adm2 = frame([{"adm0_pcode": "XX", "adm1_pcode": "XX1", "adm2_pcode": f"XX1{i}", "geometry": square(0, i)} for i in (0, 1)]
                 + [{"adm0_pcode": "XX", "adm1_pcode": "XX2", "adm2_pcode": f"XX2{i}", "geometry": square(1, i)} for i in (0, 1)])
    return {0: adm0, 1: adm1, 2: adm2}


def test_every_level_is_kept_when_codes_nest():
    assert build_pack.nesting(levels()) == 2


def test_a_level_with_other_codes_is_left_out(capsys):
    lv = levels()
    lv[2].loc[0, "adm1_pcode"] = "XX9"  # a finest level that names a province that does not exist
    assert build_pack.nesting(lv) == 1
    assert "adm2 left out" in capsys.readouterr().out


def test_a_level_covering_part_of_the_country_is_left_out():
    lv = levels()
    lv[2] = lv[2][lv[2]["adm1_pcode"] == "XX1"]  # only one province has districts
    assert build_pack.nesting(lv) == 1


def test_no_nesting_level_stops_the_build():
    lv = levels()
    lv[1].loc[0, "adm0_pcode"] = "YY"
    lv[2].loc[0, "adm0_pcode"] = "YY"
    with pytest.raises(SystemExit):
        build_pack.nesting(lv)


def test_a_repair_keeps_only_polygons():
    mixed = shapely.GeometryCollection([square(0, 0), shapely.LineString([(5, 5), (6, 6)]), shapely.Point(9, 9)])
    assert build_pack.polygonal(mixed).equals(square(0, 0))
    assert build_pack.polygonal(shapely.LineString([(0, 0), (1, 1)])).is_empty


def test_border_mismatch_is_measured_as_a_share():
    clean = [square(0, 0), square(1, 0)]
    assert build_pack.borders(clean) == pytest.approx((0.0, 0.0, 0.0))
    bulge = [square(0, 0), shapely.Polygon([(1, 0), (2, 0), (2, 1), (1, 1), (0.999, 0.5)])]  # pokes into its neighbour
    km, share, overlap = build_pack.borders(bulge)
    assert 0 < share < 1 and overlap == pytest.approx(0.0005 / 1e6)  # m2 in, km2 out


def test_antimeridian_cuts_a_part_that_wraps_round_the_globe():
    wraps = shapely.Polygon([(179.5, -17), (-179.5, -17), (-179.5, -16), (179.5, -16)])
    plain = shapely.Polygon([(10, 0), (11, 0), (11, 1), (10, 1)])
    cut, kept = build_pack.antimeridian([wraps, plain])
    assert kept.equals(plain)
    assert cut.geom_type == "MultiPolygon" and len(cut.geoms) == 2
    assert all(q.bounds[2] - q.bounds[0] <= 0.5 + 1e-9 for q in cut.geoms)
    assert abs(cut.area - 1.0) < 1e-9


@pytest.mark.skipif(not hasattr(shapely, "coverage_clean"), reason="coverage_clean needs shapely 2.2")
def test_clean_closes_a_thin_gap_and_matches_the_shared_border():
    # Two 1 km squares whose shared border is 0.5 m apart and has a vertex on one side only, as in sources that
    # were digitised separately. After cleaning they form a valid coverage with almost the same areas.
    left = shapely.Polygon([(0, 0), (1000, 0), (1000, 500), (1000, 1000), (0, 1000)])
    right = shapely.box(1000.5, 0, 2000, 1000)
    geoms = build_pack.clean(np.array([left, right], dtype=object))
    assert shapely.coverage_is_valid(geoms)
    assert abs(shapely.area(geoms).sum() - 2e6) < 1000


@pytest.mark.skipif(not hasattr(shapely, "coverage_clean"), reason="coverage_clean needs shapely 2.2")
def test_clean_rejects_an_attempt_that_erases_a_unit(monkeypatch):
    left, right = shapely.box(0, 0, 1000, 1000), shapely.box(1000.5, 0, 2000, 1000)
    real = shapely.coverage_clean

    def faulty(geoms, snapping_distance=-1, **kw):  # GEOS 3.14 at a fixed snap: a whole valid unit can vanish
        out = real(geoms, snapping_distance=snapping_distance, **kw)
        if snapping_distance >= 0:
            out[1] = shapely.Polygon()
        return out

    monkeypatch.setattr(shapely, "coverage_clean", faulty)
    geoms = build_pack.clean(np.array([left, right], dtype=object))
    assert all(shapely.area(geoms) > 9e5)


def test_repaired_keeps_area_when_the_first_repair_empties_a_shape(monkeypatch):
    bad = shapely.Polygon([(0, 0), (4, 0), (4, 4), (0, 4)], [[(5, 5), (6, 5), (6, 6), (5, 6)]])  # hole outside: invalid
    real = shapely.make_valid

    def emptying(g, method="linework", **kw):  # GEOS's default repair can return a valid but empty shape
        return shapely.Polygon() if method == "linework" else real(g, method=method, **kw)

    monkeypatch.setattr(shapely, "make_valid", emptying)
    out = build_pack.repaired(bad)
    assert out.is_valid and out.area > 8


def test_a_unit_given_back_after_cleaning_is_cut_out_of_its_neighbour():
    # cleaning emptied unit 1, a sliver inside unit 0's corner, and gave its area to unit 0
    before = np.array([shapely.difference(square(0, 0, 10), square(0, 0, 1)), square(0, 0, 1), square(20, 0, 10)], dtype=object)
    after = np.array([square(0, 0, 10), shapely.Polygon(), square(20, 0, 10)], dtype=object)
    out, lost = build_pack.give_back(before, after)
    assert list(lost) == [False, True, False]
    assert out[1].equals(square(0, 0, 1))
    assert shapely.area(shapely.intersection(out[0], out[1])) == 0 and abs(out[0].area - 99) < 1e-9
    assert out[2].equals(square(20, 0, 10))
