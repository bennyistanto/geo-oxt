"""Batch C hydrology against the worked examples of the sources named in geofunctions/hydro.py.

NEH 630 chapter 10 (July 2004), examples 10-1, 10-2 and 10-4, in inches; read 2026-12-08.
TxDOT Hydraulic Design Manual chapter 4 section 11, "Application of the Kerby-Kirpich Method", in feet; read
2026-12-08 at https://www.txdot.gov/manuals/des/hyd/chapter-4--hydrology/section-11--time-of-concentration.html.
"""

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "pythonpath"))
from geofunctions import hydro  # noqa: E402
from geofunctions.coords import GeoError  # noqa: E402

IN, FT = 25.4, 0.3048


@pytest.mark.parametrize("p, cn, q", [
    (4.3, 74, 1.82),   # example 10-1
    (4.3, 55, 0.65),   # example 10-2, ARC I
    (4.3, 88, 3.01),   # example 10-2, ARC III
    (5.1, 73, 2.36),   # example 10-4
    (5.1, 72.8, 2.34),  # example 10-4, unrounded CN
])
def test_scs_neh_examples(p, cn, q):
    assert hydro.scs_runoff(p * IN, cn) / IN == pytest.approx(q, abs=0.005)


def test_scs_limits():
    assert hydro.scs_runoff(10, 74) == 0  # below Ia = 0.2 S = 17.8 mm
    assert hydro.scs_runoff(80, 100) == pytest.approx(80)  # CN 100: all of it runs off
    s = 25400 / 80 - 254
    assert hydro.scs_runoff(100, 80, 0.05) == pytest.approx((100 - 0.05 * s) ** 2 / (100 - 0.05 * s + s))
    for bad in ((-1, 70), (50, 0), (50, 101)):
        with pytest.raises(GeoError):
            hydro.scs_runoff(*bad)


def test_rational_metric_constant():
    # C i A / 360 with i mm/h and A ha is the same as C i A / 3.6 with A km2
    assert hydro.rational(0.5, 100, 36) == pytest.approx(0.5 * 100 * 0.36 / 3.6)
    with pytest.raises(GeoError):
        hydro.rational(1.2, 50, 10)


def test_kerby_kirpich_txdot_example():
    # 5,280 ft main channel, 50 ft fall, of which 500 ft overland flow on average grass at 2 %
    tov = hydro.tc(500 * FT, 0.02, "kerby", 0.40)
    tch = hydro.tc((5280 - 500) * FT, 50 / 5280)
    assert round(tov) == 25   # "tov is about 25 minutes"
    assert round(tch) == 32   # "tch is about 32 minutes"
    assert round(tov + tch) == 57
    # the SI coefficient against the US one, K = 0.0078 with feet
    assert tch == pytest.approx(0.0078 * 4780 ** 0.770 * (50 / 5280) ** -0.385, rel=2e-3)
    assert tov == pytest.approx(0.828 * (500 * 0.40) ** 0.467 * 0.02 ** -0.235, rel=2e-3)


def kirpich(L, S):
    return 0.0195 * L ** 0.770 * S ** -0.385


def test_tc_low_slope_adjustment():
    # TxDOT: below 0.002 a low-slope condition exists and S + 0.0005 should be used; from 0.002 the slope as given
    assert hydro.tc(5000, 0.001) == pytest.approx(kirpich(5000, 0.0015))
    assert hydro.tc(5000, 0) == pytest.approx(kirpich(5000, 0.0005))
    assert hydro.tc(5000, 0.002) == pytest.approx(kirpich(5000, 0.002))
    assert hydro.tc(100, 0.001, "kerby", 0.2) == pytest.approx(1.44 * (100 * 0.2) ** 0.467 * 0.0015 ** -0.235)


@pytest.mark.parametrize("args", [
    (400, 0.02, "kerby", 0.4),        # overland flow beyond 1,200 ft
    (200, 0.02, "kerby", 0.3),        # N between table values
    (200, 0.02, "kerby"),             # no N
    (1200, 0.01),                     # cannot be part of a main channel of 1 mile or more
    (81000, 0.01),                    # beyond 50 miles
    (5000, 0.025),                    # main-channel slope above 0.02
    (5000, -0.01),
    (5000, 0.01, "nrcs"),
])
def test_tc_out_of_range(args):
    with pytest.raises(GeoError):
        hydro.tc(*args)


def test_tc_range_edges():
    assert hydro.tc(hydro.MILE - 1200 * FT, 0.02) > 0
    assert hydro.tc(50 * hydro.MILE, 0.002) > 0
    for n in hydro.KERBY_N:
        assert hydro.tc(1200 * FT, 0.05, "kerby", n) > 0  # no upper slope limit is given for overland flow


def test_idf_forms():
    assert hydro.idf(30, 1000, 10, 0.8) == pytest.approx(1000 / 40 ** 0.8)
    assert hydro.idf(30, 5000, 25) == pytest.approx(5000 / 55)  # Talbot
    assert hydro.idf(60, 300, None, 0.5) == pytest.approx(300 / math.sqrt(60))


def test_sections():
    d = 1.2
    a, p, r, t = hydro.section("circle", d, d / 2)
    assert (a, p, r, t) == pytest.approx((math.pi * d * d / 8, math.pi * d / 2, d / 4, d))
    a, p, r, t = hydro.section("circle", d, d)
    assert (a, p, r) == pytest.approx((math.pi * d * d / 4, math.pi * d, d / 4))
    assert t == pytest.approx(0, abs=1e-12)
    assert hydro.section("trapezoid", 3, 1.5, 2) == pytest.approx(
        ((3 + 3) * 1.5, 3 + 2 * 1.5 * math.sqrt(5), 9 / (3 + 3 * math.sqrt(5)), 9))
    assert hydro.section("rectangle", 4, 2) == pytest.approx((8, 8, 1, 4))
    assert hydro.section("triangle", None, 2, 1.5) == pytest.approx((6, 4 * math.sqrt(3.25), 6 / (4 * math.sqrt(3.25)), 6))
    with pytest.raises(GeoError):
        hydro.section("circle", 1, 1.5)
    with pytest.raises(GeoError):
        hydro.section("triangle", None, 2)


def test_manning():
    a, p, _, _ = hydro.section("rectangle", 4, 2)
    v, q = hydro.manning(0.03, a, p, 0.001)
    assert v == pytest.approx(1 / 0.03 * 1 * math.sqrt(0.001))
    assert q == pytest.approx(v * 8)
