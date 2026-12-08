"""Batch B (sun, weather, ET0) against published references.

FAO-56 worked examples (Allen et al. 1998), chapters 3 and 4, read 2026-12-08 from
https://www.fao.org/4/x0490e/x0490e07.htm and https://www.fao.org/4/x0490e/x0490e08.htm. The examples print rounded
numbers, so each check allows half a unit of the last printed digit plus the rounding carried through the example.

Sunrise, sunset, transit and civil twilight from the US Naval Observatory API (aa.usno.navy.mil/api/rstt/oneday),
fetched 2026-12-08, printed to the minute.
"""

import datetime as dt
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "pythonpath"))
from geofunctions import climate, dates, meteo, sun  # noqa: E402
from geofunctions.coords import GeoError  # noqa: E402


def day(y, m, d):
    return (dt.date(y, m, d) - dates.EPOCH).days


# FAO-56 chapter 3 ---------------------------------------------------------------------------------------------------

def test_fao_example_2_pressure_and_psychrometric_constant():
    assert meteo.pressure(1800) == pytest.approx(81.8, abs=0.05)
    assert meteo.psychro(meteo.pressure(1800)) == pytest.approx(0.054, abs=0.0005)


def test_fao_example_3_saturation_vapour_pressure():
    assert meteo.es(24.5) == pytest.approx(3.075, abs=0.0005)
    assert meteo.es(15) == pytest.approx(1.705, abs=0.0005)
    assert (meteo.es(24.5) + meteo.es(15)) / 2 == pytest.approx(2.39, abs=0.005)
    assert meteo.es(19.75) == pytest.approx(2.30, abs=0.005)


def test_fao_example_5_actual_vapour_pressure():
    assert meteo.es(18) == pytest.approx(2.064, abs=0.0005)
    assert meteo.es(25) == pytest.approx(3.168, abs=0.0005)
    assert climate.ea_daily(18, 25, 54, 82) == pytest.approx(1.70, abs=0.005)       # eq. 17
    assert climate.ea_daily(18, 25, 68, 68) == pytest.approx(1.78, abs=0.005)       # eq. 19, RHmean 68
    assert climate.ea_daily(18, 25, None, 82) == pytest.approx(2.064 * 0.82, abs=0.001)  # eq. 18
    assert climate.ea_daily(18, 25) == pytest.approx(2.064, abs=0.0005)             # eq. 48
    with pytest.raises(GeoError):
        climate.ea_daily(18, 25, 54, None)


def test_fao_examples_8_and_9_extraterrestrial_radiation_and_day_length():
    phi, j, dr, decl, ws = sun.fao_sun(-20, day(2026, 9, 3))
    assert j == 246
    assert dr == pytest.approx(0.985, abs=0.0005)
    assert decl == pytest.approx(0.120, abs=0.0005)
    assert ws == pytest.approx(1.527, abs=0.0005)
    assert sun.ra(-20, day(2026, 9, 3)) == pytest.approx(32.2, abs=0.05)
    assert sun.daylength(-20, day(2026, 9, 3)) == pytest.approx(11.7, abs=0.05)


def test_fao_example_10_angstrom():
    rio = -(22 + 54 / 60)
    assert sun.ra(rio, day(2026, 5, 15)) == pytest.approx(25.1, abs=0.05)
    assert sun.daylength(rio, day(2026, 5, 15)) == pytest.approx(10.9, abs=0.05)
    assert sun.rs(rio, day(2026, 5, 15), 220 / 31) == pytest.approx(14.5, abs=0.1)
    with pytest.raises(GeoError):
        sun.rs(rio, day(2026, 5, 15), 12)  # more sunshine than daylight


def test_fao_example_14_wind_at_2m():
    assert meteo.wind2m(1, 10) == pytest.approx(0.748, abs=0.0005)  # the factor printed in example 18
    assert meteo.wind2m(3.2, 10) == pytest.approx(2.4, abs=0.05)
    assert meteo.wind2m(5, 2) == pytest.approx(5, abs=0.01)


def test_fao_examples_15_and_16_radiation():
    assert sun.ra(45.72, day(2026, 7, 15)) == pytest.approx(40.6, abs=0.05)
    bangkok = 13 + 44 / 60
    assert sun.ra(bangkok, day(2026, 4, 15)) == pytest.approx(38.1, abs=0.05)
    assert sun.rso(bangkok, day(2026, 4, 15), 2) == pytest.approx(28.5, abs=0.06)


# FAO-56 chapter 4: daily ET0 ----------------------------------------------------------------------------------------

def test_fao_example_18_uccle_daily_et0():
    date = day(2026, 7, 6)  # J = 187
    rs = sun.rs(50.80, date, 9.25)
    assert rs == pytest.approx(22.07, abs=0.05)
    p = climate.et0(12.3, 21.5, 50.80, 100, date, rhmin=63, rhmax=84, u2=0.748 * 2.78, rs=22.07, parts=True)
    expected = dict(p=(100.1, 0.05), delta=(0.122, 0.0005), gamma=(0.0666, 0.00005), ea=(1.409, 0.0005),
                    ra=(41.09, 0.005), rso=(30.90, 0.005), rns=(17.00, 0.01), rnl=(3.71, 0.01), rn=(13.28, 0.01),
                    radiation=(2.81, 0.01), aerodynamic=(1.07, 0.01), et0=(3.88, 0.01))
    for key, (want, tol) in expected.items():
        assert p[key] == pytest.approx(want, abs=tol), key


def test_fao_example_20_lyon_temperatures_only():
    date = day(2026, 7, 15)  # J = 196
    p = climate.et0(14.8, 26.6, 45.72, 200, date, parts=True)
    expected = dict(u2=(2, 0), delta=(0.150, 0.0005), ea=(1.68, 0.005), es=(2.58, 0.005), ra=(40.55, 0.005),
                    rs=(22.29, 0.01), rso=(30.58, 0.01), rnl=(3.68, 0.01), rn=(13.48, 0.02), radiation=(3.17, 0.01),
                    aerodynamic=(1.39, 0.01), et0=(4.56, 0.02))
    for key, (want, tol) in expected.items():
        assert p[key] == pytest.approx(want, abs=tol), key
    assert climate.et0(14.8, 26.6, 45.72, 200, date, u2=1) == pytest.approx(4.2, abs=0.05)
    assert climate.et0(14.8, 26.6, 45.72, 200, date, u2=3) == pytest.approx(4.8, abs=0.05)
    assert climate.et0_hargreaves(14.8, 26.6, 45.72, date) == pytest.approx(5.0, abs=0.05)


def test_et0_missing_values_and_limits():
    date = day(2026, 7, 15)
    base = climate.et0(14.8, 26.6, 45.72, 200, date)
    assert climate.et0(14.8, 26.6, 45.72, 200, date, 0, 0, 0, 0) == base  # empty cells arrive as 0: missing
    assert climate.et0(14.8, 26.6, 45.72, 200, date, u2=0.1) == climate.et0(14.8, 26.6, 45.72, 200, date, u2=0.5)
    coastal = climate.et0(14.8, 26.6, 45.72, 200, date, krs=0.19)
    assert coastal >= base
    with pytest.raises(GeoError):
        climate.et0(26.6, 14.8, 45.72, 200, date)  # Tmin above Tmax


# Humidity and wind --------------------------------------------------------------------------------------------------

def test_dewpoint_and_rh_are_inverses():
    for t in (-30, -5, 0, 12.5, 25, 40):
        for r in (5, 33.3, 60, 99, 100):
            td = meteo.dewpoint(t, r)
            assert meteo.rh(t, td) == pytest.approx(r, rel=1e-12)
            assert meteo.es(td) == pytest.approx(meteo.ea(t, r), rel=1e-12)
        assert meteo.dewpoint(t, 100) == pytest.approx(t, abs=1e-12)
    assert meteo.vpd(25, 60) == pytest.approx(meteo.es(25) * 0.4)
    for bad in ((25, 0), (25, 101), (150, 50)):
        with pytest.raises(GeoError):
            meteo.dewpoint(*bad)


def test_slope_is_the_derivative_of_es():
    for t in (-10, 0, 16.9, 30.2):
        h = 1e-5
        # eq. 13 writes 4098 for 17.27 x 237.3 = 4098.171, so it is the derivative to 4e-5
        assert meteo.slope(t) == pytest.approx((meteo.es(t + h) - meteo.es(t - h)) / (2 * h), rel=5e-5)
    assert meteo.slope(16.9) == pytest.approx(0.122, abs=0.0005)   # FAO-56 example 18
    assert meteo.slope(30.2) == pytest.approx(0.246, abs=0.0005)   # FAO-56 example 17


def test_wind_components():
    assert meteo.wind_uv(10, 0) == pytest.approx((0, -10), abs=1e-12)    # from the north: blows south
    assert meteo.wind_uv(10, 90) == pytest.approx((-10, 0), abs=1e-12)   # from the east: blows west
    assert meteo.wind_uv(10, 225) == pytest.approx((10 / math.sqrt(2), 10 / math.sqrt(2)), abs=1e-12)
    for s, d in ((5, 0), (5, 45), (3, 180), (7.5, 359)):
        assert meteo.wind_sd(*meteo.wind_uv(s, d)) == pytest.approx((s, d), abs=1e-9)
    assert meteo.wind_sd(0, 0) == (0, 0)


def test_wind_mean_is_a_vector_mean():
    d, s, steady = meteo.wind_mean([350, 10])
    assert min(d, 360 - d) == pytest.approx(0, abs=1e-9)                 # AVERAGE would say 180
    assert s == pytest.approx(math.cos(math.radians(10)))
    d, s, steady = meteo.wind_mean([90, 270], [4, 4])
    assert s == pytest.approx(0, abs=1e-12) and steady == pytest.approx(0, abs=1e-12)
    d, s, steady = meteo.wind_mean([0, 90, None], [2, 2, None])
    assert d == pytest.approx(45) and s == pytest.approx(math.sqrt(2)) and steady == pytest.approx(math.sqrt(2) / 2)
    with pytest.raises(GeoError):
        meteo.wind_mean([0, None], [2, 3])


# Dekads ---------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("date, year, month", [
    ((2026, 1, 1), 1, 1), ((2026, 1, 10), 1, 1), ((2026, 1, 11), 2, 2), ((2026, 1, 21), 3, 3), ((2026, 1, 31), 3, 3),
    ((2026, 2, 28), 6, 3), ((2024, 2, 29), 6, 3), ((2026, 12, 20), 35, 2), ((2026, 12, 31), 36, 3),
])
def test_dekad(date, year, month):
    assert dates.dekad(day(*date)) == year
    assert dates.dekad(day(*date), "month") == month
    assert dates.dekad("%04d-%02d-%02d" % date) == year


def test_dates_read():
    assert dates.serial_of("2026-12-08 06:00") == day(2026, 12, 8) + 0.25
    assert dates.day_of_year(day(2024, 12, 31)) == 366
    for bad in ("8/12/2026", "2026-02-30", True, -5):
        with pytest.raises(GeoError):
            dates.serial_of(bad)


# The sun against USNO ------------------------------------------------------------------------------------------------

USNO = [  # (date, lat, lon, tz, begin civil twilight, rise, transit, set, end civil twilight)
    ((2026, 12, 8), -6.2, 106.8, 7, "05:08", "05:30", "11:45", "17:59", "18:21"),
    ((2026, 6, 21), 51.5, -0.13, 1, "03:55", "04:43", "13:02", "21:21", "22:09"),
    ((2026, 3, 20), 69.65, 18.96, 1, "04:44", "05:44", "11:52", "18:01", "19:02"),
    ((2026, 1, 15), -33.87, 151.21, 11, "05:31", "05:59", "13:04", "20:09", "20:37"),
    ((2026, 9, 23), -0.18, -78.47, -5, "05:42", "06:03", "12:06", "18:09", "18:30"),
    ((2026, 12, 21), 61.2, -149.9, -9, "09:12", "10:14", "12:58", "15:42", "16:44"),
]


def minutes(fraction):
    return fraction * 1440


def hm(text):
    h, m = text.split(":")
    return int(h) * 60 + int(m)


@pytest.mark.parametrize("case", USNO, ids=[f"{c[1]},{c[2]}" for c in USNO])
def test_sun_events_match_usno(case):
    date, lat, lon, tz, bct, rise, transit, set_, ect = case
    d = day(*date)
    # USNO prints whole minutes (rounded); NOAA's method is good to about a minute below 72°
    tol = 1.5
    assert minutes(sun.sunrise(lat, lon, d, tz)) == pytest.approx(hm(rise), abs=tol)
    assert minutes(sun.sunset(lat, lon, d, tz)) == pytest.approx(hm(set_), abs=tol)
    assert minutes(sun.noon(lon, d, tz)) == pytest.approx(hm(transit), abs=tol)
    assert minutes(sun.sunrise(lat, lon, d, tz, -6)) == pytest.approx(hm(bct), abs=tol)
    assert minutes(sun.sunset(lat, lon, d, tz, -6)) == pytest.approx(hm(ect), abs=tol)


def test_midnight_sun_and_polar_night():
    with pytest.raises(GeoError):
        sun.sunrise(78.2, 15.6, day(2026, 6, 21), 2)      # USNO: continuously above the horizon
    with pytest.raises(GeoError):
        sun.sunset(78.2, 15.6, day(2026, 12, 21), 1)
    assert sun.daylength(78.2, day(2026, 6, 21)) == pytest.approx(24)
    assert sun.daylength(78.2, day(2026, 12, 21)) == pytest.approx(0)


def test_position_agrees_with_rise_and_noon():
    d = day(2026, 12, 8)
    rise = sun.sunrise(-6.2, 106.8, d, 7)
    assert sun.elevation(-6.2, 106.8, d + rise, 7, False) == pytest.approx(sun.RISE_ANGLE, abs=0.01)
    noon = sun.noon(106.8, d, 7)
    decl, _ = sun._solar(sun._jd(d + noon - 7 / 24))
    assert sun.elevation(-6.2, 106.8, d + noon, 7, False) == pytest.approx(90 - abs(-6.2 - decl), abs=0.01)
    assert sun.azimuth(-6.2, 106.8, d + noon - 0.01, 7) > 180 - 60   # morning: east of south
    assert sun.azimuth(-6.2, 106.8, d + rise, 7) == pytest.approx(90 + 23, abs=2)  # rises south of east in December
    assert sun.azimuth(51.5, -0.13, day(2026, 6, 21) + sun.noon(-0.13, day(2026, 6, 21), 1), 1) == pytest.approx(180, abs=0.5)
    # Refraction lifts the sun by about half a degree at the horizon and by nothing overhead
    assert 0.3 < sun.elevation(-6.2, 106.8, d + rise, 7) - sun.elevation(-6.2, 106.8, d + rise, 7, False) < 0.7
