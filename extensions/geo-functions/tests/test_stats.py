"""Batch C statistics against scipy, which is the reference implementation here, and against the formulas and
worked values of the sources named in geofunctions/stats.py."""

import math
import random
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy import special
from scipy import stats as ss
from scipy.stats import mstats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "pythonpath"))
from geofunctions import stats  # noqa: E402
from geofunctions.coords import GeoError  # noqa: E402

RNG = random.Random(20261208)


def sample(n, kind="gamma"):
    if kind == "gamma":
        return [RNG.gammavariate(2.5, 30.0) for _ in range(n)]
    return [RNG.gauss(100, 15) + 0.8 * i for i in range(n)]


# Special functions ----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("a", [0.05, 0.3, 1.0, 2.5, 7.0, 30.0, 400.0, 40000.0])
def test_gammainc_matches_scipy(a):
    for f in (0.001, 0.1, 0.5, 0.9, 1.0, 1.1, 2.0, 5.0, 20.0):
        x = a * f
        # at very large shapes, a ln x - x - lgamma(a) loses digits to cancellation: about 2e-11 at a = 40000
        tol = 1e-9 if a > 1000 else 1e-11
        assert stats.gammainc(a, x) == pytest.approx(special.gammainc(a, x), rel=tol, abs=1e-14)


@pytest.mark.parametrize("a", [0.2, 1.0, 3.7, 50.0, 4e4])
def test_gamma_ppf_matches_scipy(a):
    for p in (1e-6, 0.01, 0.2, 0.5, 0.8, 0.99, 1 - 1e-6):
        assert stats.gamma_ppf(p, a) == pytest.approx(ss.gamma.ppf(p, a), rel=1e-9)


@pytest.mark.parametrize("g", [-3.0, -1.2, -0.3, -0.01, -5e-4, 0.0, 2e-4, 0.002, 0.4, 1.0, 2.5, 4.0])
def test_pearson3_frequency_factor(g):
    for p in (0.01, 0.1, 0.5, 0.9, 0.98, 0.99, 0.998):
        # below |g| = 0.001 Wilson-Hilferty (error of order g^2); just above it the gamma shape 4/g^2 is huge
        tol = 1e-6 if abs(g) < 1e-3 else 1e-8 if abs(g) < 0.05 else 1e-9
        assert stats.pearson3_k(p, g) == pytest.approx(ss.pearson3.ppf(p, g), abs=tol, rel=tol)


# Trend ------------------------------------------------------------------------------------------------------------------

def test_mann_kendall_variance_with_ties_vsp_example():
    # VSP help: {23, 24, 29, 6, 29, 24, 24, 29, 23} has tied groups of 2, 3 and 3
    x = [23, 24, 29, 6, 29, 24, 24, 29, 23]
    p, z, s, tau = stats.mann_kendall(x)
    var = (9 * 8 * 23 - (2 * 1 * 9 + 2 * 3 * 2 * 11)) / 18
    assert z == pytest.approx((s - 1) / math.sqrt(var) if s > 0 else (s + 1) / math.sqrt(var) if s < 0 else 0)


@pytest.mark.parametrize("seed", range(6))
def test_mann_kendall_against_kendalltau(seed):
    rng = random.Random(seed)
    n = rng.randint(8, 60)
    x = [round(rng.gauss(0, 1) + 0.03 * i * (seed - 2), 1) for i in range(n)]  # rounding makes ties
    p, z, s, tau = stats.mann_kendall(x)
    ref = ss.kendalltau(np.arange(n), x, method="asymptotic")
    assert tau == pytest.approx(ref.statistic, abs=1e-12)
    # scipy's z has no continuity correction: |z_scipy| = |S| / sqrt(var), ours (|S| - 1) / sqrt(var)
    z_scipy = ss.norm.isf(ref.pvalue / 2)
    if s != 0:
        sd = abs(s) / z_scipy
        assert abs(z) == pytest.approx((abs(s) - 1) / sd, rel=1e-9)
        assert math.copysign(1, z) == math.copysign(1, s)
    assert p == pytest.approx(2 * ss.norm.sf(abs(z)), rel=1e-9)


def test_mann_kendall_skips_empty_cells_and_needs_four():
    assert stats.mann_kendall([1, None, 2, "", 3, 5]) == stats.mann_kendall([1, 2, 3, 5])
    with pytest.raises(GeoError):
        stats.mann_kendall([1, 2, 3])
    with pytest.raises(GeoError):
        stats.mann_kendall([4, 4, 4, 4, 4])


@pytest.mark.parametrize("seed", range(5))
def test_sen_slope_against_theilslopes(seed):
    rng = random.Random(100 + seed)
    n = rng.randint(5, 50)
    t = sorted(rng.uniform(1950, 2025) for _ in range(n))
    y = [rng.gauss(10, 3) + 0.05 * (ti - 1950) for ti in t]
    ref = ss.theilslopes(y, t, method="separate")
    b, a = stats.sen_slope(y, t)
    assert b == pytest.approx(ref.slope, rel=1e-12)
    assert a == pytest.approx(ref.intercept, rel=1e-9, abs=1e-9)
    # without times: 1, 2, ..., n
    ref = ss.theilslopes(y, np.arange(1, n + 1), method="separate")
    assert stats.sen_slope(y) == pytest.approx((ref.slope, ref.intercept), rel=1e-12)


# Frequency analysis -----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("method", list(stats.PLOTTING))
def test_plotting_positions_against_scipy(method):
    x = sample(25)
    a = stats.PLOTTING[method]
    ref = mstats.plotting_positions(np.array(x), alpha=a, beta=a)
    got = stats.plotting_positions(x, method)
    for (f, e, t), r in zip(got, ref):
        assert f == pytest.approx(r, rel=1e-12)
        assert e == pytest.approx(1 - r, rel=1e-12)
        assert t == pytest.approx(1 / (1 - r), rel=1e-12)


def test_plotting_positions_weibull_and_empty_cells():
    got = stats.plotting_positions([30, None, 10, 20])
    assert got[1] is None
    assert [g[0] for g in (got[2], got[3], got[0])] == pytest.approx([0.25, 0.5, 0.75])
    assert got[0][2] == pytest.approx(4.0)  # largest of 3: return period n + 1


def test_gumbel_moments():
    x = sample(40)
    m, s = np.mean(x), np.std(x, ddof=1)
    scale = math.sqrt(6) * s / math.pi
    loc = m - np.euler_gamma * scale
    for t in (2, 10, 50, 100):
        assert stats.gumbel(x, t) == pytest.approx(ss.gumbel_r.ppf(1 - 1 / t, loc, scale), rel=1e-12)


def test_gumbel_mle_against_scipy_fit():
    x = [RNG.gumbelvariate(300, 80) if hasattr(RNG, "gumbelvariate") else 300 - 80 * math.log(-math.log(RNG.random()))
         for _ in range(60)]
    loc, scale = ss.gumbel_r.fit(x)
    mu, beta = stats.gumbel_params(x, "mle")
    assert mu == pytest.approx(loc, rel=1e-5)
    assert beta == pytest.approx(scale, rel=1e-4)


def test_lp3_against_scipy():
    x = sample(35)
    y = np.log10(x)
    m, s, g = y.mean(), y.std(ddof=1), ss.skew(y, bias=False)
    for t in (2, 5, 25, 100, 500):
        ref = 10 ** (m + ss.pearson3.ppf(1 - 1 / t, g) * s)
        assert stats.lp3(x, t) == pytest.approx(ref, rel=1e-9)
    assert stats.lp3(x, 100, -0.2) == pytest.approx(10 ** (m + ss.pearson3.ppf(0.99, -0.2) * s), rel=1e-9)


def test_frequency_errors():
    with pytest.raises(GeoError):
        stats.gumbel([1, 2, 3], 1)
    with pytest.raises(GeoError):
        stats.lp3([1, 0, 3, 4], 10)
    with pytest.raises(GeoError):
        stats.gumbel([1, 2, 3], 10, "lmoments")


# Goodness of fit --------------------------------------------------------------------------------------------------------

def test_scores_against_numpy():
    o = np.array(sample(30))
    s = o * 0.9 + np.array([RNG.gauss(0, 8) for _ in o])
    nse = 1 - np.sum((s - o) ** 2) / np.sum((o - o.mean()) ** 2)
    r = np.corrcoef(o, s)[0, 1]
    kge = 1 - math.sqrt((r - 1) ** 2 + (s.std() / o.std() - 1) ** 2 + (s.mean() / o.mean() - 1) ** 2)
    pb = 100 * np.sum(o - s) / np.sum(o)
    assert stats.nse(list(o), list(s)) == pytest.approx(nse, rel=1e-12)
    assert stats.kge(list(o), list(s)) == pytest.approx(kge, rel=1e-12)
    assert stats.pbias(list(o), list(s)) == pytest.approx(pb, rel=1e-12)
    assert pb > 0  # the model is low: Moriasi's positive sign for underestimation


def test_scores_benchmarks():
    o = sample(20)
    mean = [sum(o) / len(o)] * len(o)
    assert stats.nse(o, o) == 1 and stats.kge(o, o) == pytest.approx(1)
    assert stats.nse(o, mean) == pytest.approx(0, abs=1e-12)
    assert stats.kge(o, mean) == pytest.approx(1 - math.sqrt(2))  # Knoben et al. (2019)
    assert stats.pbias(o, o) == 0


def test_scores_skip_pairs_with_an_empty_cell():
    assert stats.nse([1, 2, None, 4], [1.1, 2.2, 3, ""]) == stats.nse([1, 2], [1.1, 2.2])
    with pytest.raises(GeoError):
        stats.nse([1, 2, 3], [1, 2])
