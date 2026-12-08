"""Batch C climate indices: SPI against a scipy implementation of the same steps, the SPI classes of WMO-No. 1090
as listed by Ontario MNRF (2016) table 1, anomalies, and the ETCCDI definitions."""

import datetime as dt
import math
import random
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy import stats as ss

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "pythonpath"))
from geofunctions import dates, indices  # noqa: E402
from geofunctions.coords import GeoError  # noqa: E402


def serial(y, m, d=1):
    return float((dt.date(y, m, d) - dates.EPOCH).days)


def monthly(first_year, years, seed=1, dry=0.15):
    """Monthly totals with a seasonal cycle and some zero months; the Calc dates of each month."""
    rng = random.Random(seed)
    p, when = [], []
    for y in range(first_year, first_year + years):
        for m in range(1, 13):
            mean = 120 + 100 * math.sin((m - 1) / 12 * 2 * math.pi)
            p.append(0.0 if rng.random() < dry else rng.gammavariate(2.0, mean / 2))
            when.append(serial(y, m, 15))
    return p, when


def reference_spi(p, scale, group, in_base):
    """The same steps with numpy and scipy: rolling sums, Thom's gamma per group, mixed probability, normal."""
    x = np.array(p, float)
    tot = np.full(len(x), np.nan)
    for i in range(scale - 1, len(x)):
        tot[i] = x[i - scale + 1:i + 1].sum()
    out = np.full(len(x), np.nan)
    for g in set(group):
        idx = [i for i in range(len(x)) if group[i] == g]
        base = np.array([tot[i] for i in idx if in_base[i] and not np.isnan(tot[i])])
        q = np.mean(base == 0)
        nz = base[base > 0]
        a = np.log(nz.mean()) - np.log(nz).mean()
        shape = (1 + np.sqrt(1 + 4 * a / 3)) / (4 * a)
        scale_ = nz.mean() / shape
        for i in idx:
            if not np.isnan(tot[i]):
                h = q + (1 - q) * ss.gamma.cdf(tot[i], shape, scale=scale_)
                out[i] = np.clip(ss.norm.ppf(np.clip(h, 1e-10, 1 - 1e-10)), -3.09, 3.09)
    return out


@pytest.mark.parametrize("scale", [1, 3, 6, 12])
def test_spi_against_scipy(scale):
    p, when = monthly(1981, 40)
    got = indices.spi(p, scale, when)
    ref = reference_spi(p, scale, [i % 12 for i in range(len(p))], [True] * len(p))
    assert got[:scale - 1] == [None] * (scale - 1)
    assert np.allclose(np.array(got[scale - 1:], float), ref[scale - 1:], rtol=0, atol=1e-9)


def test_spi_base_period_and_start_month():
    p, when = monthly(1975, 50, seed=3)
    p, when = p[4:], when[4:]  # the series starts in May
    got = indices.spi(p, 3, when, 1991, 2020)
    years = [dates.date_of(w)[0].year for w in when]
    months = [dates.date_of(w)[0].month for w in when]
    ref = reference_spi(p, 3, months, [1991 <= y <= 2020 for y in years])
    assert np.allclose(np.array(got[2:], float), ref[2:], atol=1e-9)
    # without dates the calendar is counted from the first value, so the fit is the same
    assert indices.spi(p, 3) == pytest.approx(indices.spi(p, 3, when), abs=1e-12, nan_ok=True)


def test_spi_mean_month_is_near_zero_and_symmetric():
    p, when = monthly(1981, 40, seed=7, dry=0)
    z = np.array(indices.spi(p, 1, when), float)
    assert abs(np.median(z)) < 0.15
    assert np.all(np.abs(z) <= 3.09)


def test_spi_empty_cells_and_errors():
    p, when = monthly(1981, 30)
    p[100] = None
    got = indices.spi(p, 3, when)
    assert got[100] is None and got[101] is None and got[102] is None and got[103] is not None
    with pytest.raises(GeoError):  # a month missing from the dates
        indices.spi(p[:50] + p[51:], 3, when[:50] + when[51:])
    with pytest.raises(GeoError):  # a base period needs dates
        indices.spi(p, 3, None, 1991, 2020)
    with pytest.raises(GeoError):
        indices.spi([-1.0] + p[1:], 3, when)
    few = indices.spi(p[:36], 1, when[:36])  # 3 years: fewer than 4 non-zero totals a month
    assert all(math.isnan(v) for v in few)


def test_spi_dekads():
    rng = random.Random(5)
    when, p = [], []
    for y in range(1991, 2021):
        for m in range(1, 13):
            for d in (1, 11, 21):
                when.append(serial(y, m, d))
                p.append(rng.gammavariate(1.5, 20))
    got = indices.spi(p, 3, when, per_year=36)
    ref = reference_spi(p, 3, [i % 36 for i in range(len(p))], [True] * len(p))
    assert np.allclose(np.array(got[2:], float), ref[2:], atol=1e-9)


@pytest.mark.parametrize("x, code", [
    (2.5, 3), (2.0, 3), (1.99, 2), (1.5, 2), (1.49, 1), (1.0, 1), (0.99, 0), (0, 0), (-0.99, 0),
    (-1.0, -1), (-1.49, -1), (-1.5, -2), (-1.99, -2), (-2.0, -3), (-3.09, -3)])
def test_spi_classes_table1(x, code):
    assert indices.spi_class(x, "number") == code
    names = {3: "Extremely wet", 2: "Very wet", 1: "Moderately wet", 0: "Near normal", -1: "Moderately dry",
             -2: "Severely dry", -3: "Extremely dry"}
    assert indices.spi_class(x) == names[code]
    assert indices.spi_class(x, "id")


def test_anomaly():
    p, when = monthly(1981, 40, seed=2)
    jan = [v for v, w in zip(p, when) if dates.date_of(w)[0].month == 1 and 1991 <= dates.date_of(w)[0].year <= 2020]
    m, sd = np.mean(jan), np.std(jan, ddof=1)
    got = indices.anomaly(p, when, 1991, 2020)
    z = indices.anomaly(p, when, 1991, 2020, "z")
    pc = indices.anomaly(p, when, 1991, 2020, "percent")
    for i in range(0, len(p), 12):  # Januaries
        assert got[i] == pytest.approx(p[i] - m)
        assert z[i] == pytest.approx((p[i] - m) / sd)
        assert pc[i] == pytest.approx(100 * (p[i] - m) / m)
    # without dates: the whole series is one group
    assert indices.anomaly([1, 2, None, 6]) == pytest.approx([-2, -1, None, 3])


DAYS = [0, 0.4, 1.0, 12, 25, 0, 0, 0, 0.9, 3, 3, 3, 0, 21, 0]


@pytest.mark.parametrize("index, want", [
    ("rx1day", 25), ("rx5day", 38.4), ("r10mm", 3), ("r20mm", 2), ("cdd", 4), ("cwd", 3),
    ("prcptot", 1 + 12 + 25 + 3 * 3 + 21), ("sdii", (1 + 12 + 25 + 3 * 3 + 21) / 7)])
def test_etccdi(index, want):
    assert indices.etccdi(DAYS, index) == pytest.approx(want)


def test_etccdi_threshold_and_missing():
    assert indices.etccdi(DAYS, "rnnmm", 3) == 6
    with pytest.raises(GeoError):
        indices.etccdi(DAYS, "rnnmm")
    assert indices.etccdi(DAYS, "cdd", 5) == 8  # a 5 mm wet day: no longer ETCCDI, but allowed
    assert indices.etccdi(DAYS[:6] + [None] + DAYS[7:], "cdd") == 2  # a missing day breaks the run
    assert indices.etccdi(DAYS[:2] + [None] + DAYS[3:], "rx5day") == 37  # no window holds a missing day
    with pytest.raises(GeoError):
        indices.etccdi(DAYS, "r95ptot")


PRECIP_INDEX = ROOT.parents[2] / "precip-index" / "src"


@pytest.mark.skipif(not (PRECIP_INDEX / "compute.py").exists(), reason="precip-index is not next to this repository")
@pytest.mark.parametrize("scale", [1, 3, 6, 12, 24])
def test_spi_against_precip_index(scale):
    """The same series through precip-index (github.com/bennyistanto/precip-index), compute_spi_1d with gamma."""
    sys.path.insert(0, str(PRECIP_INDEX))
    try:
        import compute
        import config
    finally:
        sys.path.remove(str(PRECIP_INDEX))
    p, when = monthly(1961, 60, seed=11, dry=0.1)
    ref, _ = compute.compute_spi_1d(np.array(p), scale, 1961, 1991, 2020, config.Periodicity.monthly)
    got = np.array([np.nan if v is None else v for v in indices.spi(p, scale, when, 1991, 2020)])
    assert np.array_equal(np.isnan(ref), np.isnan(got))
    assert np.nanmax(np.abs(ref - got)) < 1e-11
