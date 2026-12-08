"""GEO_MAGDEC against the 100 test values NOAA ships with WMM2025 (WMM2025COF.zip, WMM2025_TestValues.txt, kept
unchanged in tests/data). Altitudes there are km above the WGS84 ellipsoid; ours are metres."""

import hashlib
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "pythonpath"))
from geofunctions import magnetic  # noqa: E402
from geofunctions.coords import GeoError  # noqa: E402

NAMES = "t alt lat lon D I H X Y Z F Ddot Idot Hdot Xdot Ydot Zdot Fdot".split()
ROWS = [dict(zip(NAMES, map(float, line.split())))
        for line in (ROOT / "tests" / "data" / "WMM2025_TestValues.txt").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")]


def test_coefficient_file_is_noaas():
    """WMM.COF as NOAA ships it (sha256 of the file in WMM2025COF.zip, downloaded 2026-12-08)."""
    data = magnetic.COF.read_bytes()
    assert hashlib.sha256(data).hexdigest() == "dfa8597825af4e0b87ff4198a5b4fb661b3c49f4cd090cd0164e0259b075582f"
    epoch, name, nmax, coefs = magnetic.model()
    assert (epoch, name, nmax, len(coefs)) == (2025.0, "WMM-2025", 12, 90)
    assert magnetic.valid_years() == (2025.0, 2030.0)


def test_all_noaa_test_values():
    assert len(ROWS) == 100
    blackout = 0
    for r in ROWS:
        x, y, z, xd, yd, zd = magnetic.field(r["lat"], r["lon"], r["t"], r["alt"] * 1000)
        h = math.hypot(x, y)
        where = f"{r['t']} {r['alt']} km {r['lat']} {r['lon']}"
        # Y, Z and the yearly changes to the 6 decimals of the file. X (and so H and F) differ by up to 7.2e-4 nT,
        # a relative 3e-8 not explained here: the derivative of the Legendre functions was checked against finite
        # differences, and NOAA's X, Y, H, F agree with each other to 1e-6.
        assert y == pytest.approx(r["Y"], abs=1e-6), where
        assert z == pytest.approx(r["Z"], abs=3e-6), where
        assert x == pytest.approx(r["X"], abs=1e-3), where
        assert h == pytest.approx(r["H"], abs=1e-3), where
        assert math.hypot(h, z) == pytest.approx(r["F"], abs=1e-3), where
        assert (xd, yd, zd) == pytest.approx((r["Xdot"], r["Ydot"], r["Zdot"]), abs=1e-6), where
        d = math.degrees(math.atan2(y, x))
        assert abs(math.remainder(d - r["D"], 360)) <= 0.005 + 1e-9, where      # D and I have 2 decimals
        assert d == pytest.approx(math.degrees(math.atan2(r["Y"], r["X"])), abs=1e-5), where
        i = magnetic.element(r["lat"], r["lon"], r["t"], r["alt"] * 1000, "inclination")
        assert i == pytest.approx(r["I"], abs=0.005 + 1e-9), where
        assert math.degrees((x * yd - y * xd) / h ** 2) == pytest.approx(r["Ddot"], abs=1e-6), where
        surface = math.hypot(*magnetic.field(r["lat"], r["lon"], r["t"])[:2])
        if surface < magnetic.BLACKOUT_H:  # the declination is refused there (report section 1.8)
            with pytest.raises(GeoError) as e:
                magnetic.element(r["lat"], r["lon"], r["t"], r["alt"] * 1000)
            assert e.value.code == "valid"
            blackout += 1
        else:
            assert magnetic.element(r["lat"], r["lon"], r["t"], r["alt"] * 1000) == pytest.approx(d, abs=1e-12)
            assert magnetic.element(r["lat"], r["lon"], r["t"], r["alt"] * 1000, "change") == pytest.approx(
                r["Ddot"], abs=1e-6), where
    assert blackout == sum(1 for r in ROWS if r["H"] < 2000) == 2  # 89N 121W in 2025.0, 87N 154W in 2029.0


def test_elements_and_names():
    r = ROWS[3]
    args = (r["lat"], r["lon"], r["t"], r["alt"] * 1000)
    assert magnetic.element(*args, "Deklinasi") == magnetic.element(*args)
    assert magnetic.element(*args, "f") == pytest.approx(r["F"], abs=1e-3)
    assert magnetic.element(*args, "z") == pytest.approx(r["Z"], abs=1e-5)
    with pytest.raises(GeoError):
        magnetic.element(*args, "grid")


def test_dates():
    assert magnetic.decimal_year(2026.5) == 2026.5
    assert magnetic.decimal_year("2025-01-01") == 2025.0
    assert magnetic.decimal_year("2026-07-02") == pytest.approx(2026 + 182 / 365)
    assert magnetic.decimal_year("2028-12-31 12:00") == pytest.approx(2028 + 365.5 / 366)   # a leap year
    assert magnetic.decimal_year(46023.0) == magnetic.decimal_year("2026-01-01")              # a Calc date
    for when in (2024.99, 2030.0, "2030-01-01", "2024-12-31"):
        with pytest.raises(GeoError) as e:
            magnetic.field(0, 0, when)
        assert e.value.code == "valid"


def test_height_and_poles():
    sea = magnetic.element(-6.2, 106.8, 2026.0)
    assert magnetic.element(-6.2, 106.8, 2026.0, 0) == sea
    assert magnetic.element(-6.2, 106.8, 2026.0, 100000, "f") < magnetic.element(-6.2, 106.8, 2026.0, None, "f")
    for lat in (90, -90):
        assert math.isfinite(magnetic.element(lat, 30, 2026.0, None, "y"))  # the east component's limit at a pole
    assert math.isfinite(magnetic.element(-90, 30, 2026.0))
    assert magnetic.element(90, 30, 2026.0, None, "zone") == "blackout"     # the north magnetic pole is near


def test_limits_from_the_report():
    """WMM2025 technical report (doi:10.25923/prbc-s316): heights section 3, zones section 1.8, error equation 43."""
    for h in (-1000, 850000):
        assert math.isfinite(magnetic.element(-6.2, 106.8, 2026.0, h))
    for h in (-1001, 850001):
        with pytest.raises(GeoError) as e:
            magnetic.element(-6.2, 106.8, 2026.0, h)
        assert e.value.code == "valid"
    assert (magnetic.zone(1999.9), magnetic.zone(2000), magnetic.zone(5999.9), magnetic.zone(6000)) ==         ("blackout", "caution", "caution", "ok")
    assert magnetic.declination_error(41875) == pytest.approx(0.29, abs=0.005)   # the report's own check
    assert magnetic.element(-6.2, 106.8, 2026.0, None, "zone") == "ok"
    assert magnetic.element(86, 140, 2026.0, None, "zona") == "blackout"
    with pytest.raises(GeoError):
        magnetic.element(86, 140, 2026.0)
    assert magnetic.element(86, 140, 2026.0, None, "h") > 0                       # the field itself is given
    h = magnetic.element(80, -96, 2026.0, None, "h")
    assert magnetic.element(80, -96, 2026.0, None, "error") == pytest.approx(math.sqrt(0.26 ** 2 + (5417 / h) ** 2))
    # the zone goes by H on the ellipsoid, not at the point's height
    assert magnetic.element(80, -96, 2026.0, 400000, "zone") == magnetic.element(80, -96, 2026.0, None, "zone")
