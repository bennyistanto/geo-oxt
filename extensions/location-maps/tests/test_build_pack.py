"""The rules build_pack.py uses to decide what to build. Needs geopandas and shapely, like the tool."""
import sys
from pathlib import Path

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
