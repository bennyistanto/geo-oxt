"""Statistics for climate and hydrology: trends, frequency analysis, goodness of fit.

Pure Python, since LibreOffice's Python has no numpy or scipy. Each function is tested against scipy (see
tests/test_stats.py), which is the reference implementation where no primary source could be read.

Sources:
- Mann-Kendall test and Theil-Sen slope: Gilbert (1987) as given in PNNL's Visual Sample Plan help,
  https://vsp.pnnl.gov/help/vsample/Design_Trend_Mann_Kendall.htm and
  https://vsp.pnnl.gov/help/vsample/Nonparametric_Estimate_of_Trend.htm (intercept after Conover 1999).
- NSE and PBIAS: Moriasi et al. (2007), Trans. ASABE 50(3), eqs. 1 and 2. KGE: Gupta et al. (2009) as given in
  Knoben et al. (2019), HESS 23, eqs. 2-3.
"""

import math
from statistics import NormalDist

from geofunctions.coords import GeoError
from geofunctions.geodesy import number_of

_N = NormalDist()
EULER = 0.5772156649015329


# Cells ---------------------------------------------------------------------------------------------------------------

def _empty(x):
    return x is None or (isinstance(x, str) and not x.strip())


def numbers(values, name="values", keep=False):
    """The numbers of a range. Empty cells are skipped, or kept as None with keep=True."""
    out = []
    for x in values:
        if _empty(x):
            if keep:
                out.append(None)
            continue
        v = number_of(x, name)
        if not math.isfinite(v):
            raise GeoError("number", f"{x!r} is not a number")
        out.append(v)
    return out


def pairs(a, b, names=("observed", "simulated")):
    """(x, y) pairs of two ranges of the same size, skipping a pair when either cell is empty."""
    if len(a) != len(b):
        raise GeoError("size", "The two ranges have different sizes")
    xs, ys = numbers(a, names[0], keep=True), numbers(b, names[1], keep=True)
    return [(x, y) for x, y in zip(xs, ys) if x is not None and y is not None]


def _mean(v):
    return sum(v) / len(v)


def _sd(v, m=None):
    """Sample standard deviation (n - 1)."""
    m = _mean(v) if m is None else m
    return math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))


def _median(v):
    s = sorted(v)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


# Special functions ---------------------------------------------------------------------------------------------------

def norm_cdf(z):
    return _N.cdf(z)


def norm_ppf(p):
    return _N.inv_cdf(p)


def gammainc(a, x):
    """Regularised lower incomplete gamma P(a, x): a power series below x = a + 1, a continued fraction (modified
    Lentz) above. Tested against scipy.special.gammainc."""
    if a <= 0:
        raise GeoError("range", "The gamma shape must be above 0")
    if x <= 0:
        return 0.0
    log_front = a * math.log(x) - x - math.lgamma(a)
    if x < a + 1:
        term = total = 1.0 / a
        ap = a
        for _ in range(100000):
            ap += 1
            term *= x / ap
            total += term
            if abs(term) < abs(total) * 1e-16:
                break
        return min(1.0, total * math.exp(log_front))
    tiny = 1e-300
    b = x + 1 - a
    c = 1 / tiny
    d = 1 / b
    h = d
    for i in range(1, 100000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = tiny if abs(d) < tiny else d
        c = b + an / c
        c = tiny if abs(c) < tiny else c
        d = 1 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-16:
            break
    return max(0.0, 1.0 - math.exp(log_front) * h)


def gamma_ppf(p, a):
    """x with P(a, x) = p (unit scale): Newton steps kept inside a bracket, from the Wilson-Hilferty guess."""
    if not 0 < p < 1:
        raise GeoError("range", "The probability must be between 0 and 1")
    z = norm_ppf(p)
    c = 1 / (9 * a)
    x = a * (1 - c + z * math.sqrt(c)) ** 3
    lo, hi = 0.0, max(2 * a + 50, 10.0)
    while gammainc(a, hi) < p:
        hi *= 2
    if not lo < x < hi:
        x = (lo + hi) / 2
    lg = math.lgamma(a)
    for _ in range(200):
        f = gammainc(a, x) - p
        if f > 0:
            hi = x
        else:
            lo = x
        dens = math.exp((a - 1) * math.log(x) - x - lg) if x > 0 else 0.0
        step = f / dens if dens > 0 else math.inf
        nx = x - step
        if not lo < nx < hi:
            nx = (lo + hi) / 2
        if abs(nx - x) <= 1e-14 * max(1.0, abs(x)):
            return nx
        x = nx
    return x


# Trend ---------------------------------------------------------------------------------------------------------------

def mann_kendall(values):
    """The Mann-Kendall test on values in time order (empty cells skipped). Returns (p, z, s, tau):
    two-sided p from the normal approximation, Z with the continuity correction, S, and Kendall's tau-b."""
    x = numbers(values)
    n = len(x)
    if n < 4:
        raise GeoError("size", "The Mann-Kendall test needs 4 values or more")
    s = 0
    for k in range(n - 1):
        xk = x[k]
        for j in range(k + 1, n):
            d = x[j] - xk
            s += (d > 0) - (d < 0)
    counts = {}
    for v in x:
        counts[v] = counts.get(v, 0) + 1
    ties = [t for t in counts.values() if t > 1]
    var = (n * (n - 1) * (2 * n + 5) - sum(t * (t - 1) * (2 * t + 5) for t in ties)) / 18
    if var <= 0:
        raise GeoError("size", "All the values are the same")
    z = (s - 1) / math.sqrt(var) if s > 0 else (s + 1) / math.sqrt(var) if s < 0 else 0.0
    p = 2 * (1 - norm_cdf(abs(z)))
    pairs_all = n * (n - 1) / 2
    tau = s / math.sqrt(pairs_all * (pairs_all - sum(t * (t - 1) / 2 for t in ties)))
    return p, z, float(s), tau


def sen_slope(values, times=None):
    """Theil-Sen slope (median of all pairwise slopes) and intercept (median y - slope x median t).
    times default to 1, 2, ... in the order of the values; a pair is skipped when either cell is empty."""
    if times is None:
        pts = [(i + 1.0, y) for i, y in enumerate(numbers(values, keep=True)) if y is not None]
    else:
        pts = [(t, y) for y, t in pairs(values, times, ("values", "times"))]
    if len(pts) < 2:
        raise GeoError("size", "A slope needs 2 values or more")
    slopes = []
    for k in range(len(pts) - 1):
        tk, yk = pts[k]
        for j in range(k + 1, len(pts)):
            tj, yj = pts[j]
            if tj != tk:
                slopes.append((yj - yk) / (tj - tk))
    if not slopes:
        raise GeoError("size", "All the times are the same")
    b = _median(slopes)
    return b, _median([y for _, y in pts]) - b * _median([t for t, _ in pts])


# Frequency analysis --------------------------------------------------------------------------------------------------

PLOTTING = {"weibull": 0.0, "blom": 0.375, "cunnane": 0.4, "gringorten": 0.44, "hazen": 0.5}


def plotting_positions(values, method=None):
    """For each cell (None for an empty one): (non-exceedance probability, exceedance probability, return period).
    Rank i from the smallest, (i - a) / (n + 1 - 2a) with a from PLOTTING (Weibull by default).
    Equal values take successive ranks in the order of the cells."""
    key = "weibull" if method is None else str(method).strip().lower()
    if key not in PLOTTING:
        raise GeoError("method", f"{method!r} is not one of: {', '.join(PLOTTING)}")
    a = PLOTTING[key]
    x = numbers(values, keep=True)
    order = sorted((v, i) for i, v in enumerate(x) if v is not None)
    n = len(order)
    if n < 2:
        raise GeoError("size", "Plotting positions need 2 values or more")
    out = [None] * len(x)
    for rank, (_, i) in enumerate(order, 1):
        f = (rank - a) / (n + 1 - 2 * a)
        out[i] = (f, 1 - f, 1 / (1 - f))
    return out


def _period(t):
    t = number_of(t, "return period")
    if not t > 1:
        raise GeoError("range", "The return period must be above 1 (years)")
    return t


def gumbel_params(values, method=None):
    """(location, scale) of a Gumbel (EV1) fit: by moments with the sample standard deviation (default), or by
    maximum likelihood ("mle")."""
    x = numbers(values)
    if len(x) < 3:
        raise GeoError("size", "A Gumbel fit needs 3 values or more")
    key = "moments" if method is None else str(method).strip().lower()
    m = _mean(x)
    if key in ("moments", "mom", "momen"):
        beta = math.sqrt(6) * _sd(x, m) / math.pi
        if beta <= 0:
            raise GeoError("size", "All the values are the same")
        return m - EULER * beta, beta
    if key not in ("mle", "ml"):
        raise GeoError("method", f"{method!r} is not moments or mle")
    lo_x = min(x)
    if max(x) == lo_x:
        raise GeoError("size", "All the values are the same")

    def f(beta):  # zero at the likelihood maximum: beta - mean + sum(x w) / sum(w), w = exp(-x / beta)
        w = [math.exp(-(v - lo_x) / beta) for v in x]
        return beta - m + sum(v * wi for v, wi in zip(x, w)) / sum(w)

    lo, hi = 1e-12 * (max(x) - lo_x), _sd(x, m) * 10 + 1e-12
    while f(hi) < 0:
        hi *= 2
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(mid) > 0:
            hi = mid
        else:
            lo = mid
    beta = (lo + hi) / 2
    mu = lo_x - beta * math.log(_mean([math.exp(-(v - lo_x) / beta) for v in x]))
    return mu, beta


def gumbel_at(params, t):
    """The value with return period t (years) from Gumbel (location, scale)."""
    mu, beta = params
    return mu - beta * math.log(-math.log(1 - 1 / _period(t)))


def gumbel(values, t, method=None):
    """The value with return period t (years) from a Gumbel fit to annual maxima."""
    return gumbel_at(gumbel_params(values, method), t)


def pearson3_k(p, g):
    """Frequency factor: the standardised Pearson type III quantile for non-exceedance p and skew g."""
    if not 0 < p < 1:
        raise GeoError("range", "The probability must be between 0 and 1")
    if abs(g) < 1e-3:  # Wilson-Hilferty, error of order g squared
        z = norm_ppf(p)
        return z if g == 0 else 2 / g * ((1 + g * z / 6 - g * g / 36) ** 3 - 1)
    if g < 0:
        return -pearson3_k(1 - p, -g)
    a = 4 / (g * g)  # gamma with shape 4/g^2 and scale g/2 has mean 2/g, standard deviation 1 and skew g
    return gamma_ppf(p, a) * g / 2 - 2 / g


def lp3_params(values, skew=None):
    """(mean, standard deviation, skew) of the base-10 logarithms: sample moments with the bias-corrected skew, or
    the skew given (e.g. a regional one)."""
    x = numbers(values)
    if any(v <= 0 for v in x):
        raise GeoError("range", "Log-Pearson III needs values above 0")
    n = len(x)
    if n < 3:
        raise GeoError("size", "A log-Pearson III fit needs 3 values or more")
    y = [math.log10(v) for v in x]
    m = _mean(y)
    s = _sd(y, m)
    if s <= 0:
        raise GeoError("size", "All the values are the same")
    if skew is None:
        g = n * sum((v - m) ** 3 for v in y) / ((n - 1) * (n - 2) * s ** 3)
    else:
        g = number_of(skew, "skew")
    return m, s, g


def lp3_at(params, t):
    m, s, g = params
    return 10 ** (m + pearson3_k(1 - 1 / _period(t), g) * s)


def lp3(values, t, skew=None):
    """The value with return period t from a log-Pearson type III fit by moments of the base-10 logarithms.
    Not Bulletin 17C: no expected moments, no low-outlier test, no skew weighting."""
    return lp3_at(lp3_params(values, skew), t)


# Goodness of fit -----------------------------------------------------------------------------------------------------

def _fit_pairs(obs, sim):
    p = pairs(obs, sim)
    if len(p) < 2:
        raise GeoError("size", "Give 2 pairs of values or more")
    return [o for o, _ in p], [s for _, s in p]


def nse(obs, sim):
    """Nash-Sutcliffe efficiency: 1 is perfect, 0 is no better than the observed mean."""
    o, s = _fit_pairs(obs, sim)
    m = _mean(o)
    den = sum((v - m) ** 2 for v in o)
    if den == 0:
        raise GeoError("size", "The observed values are all the same")
    return 1 - sum((a - b) ** 2 for a, b in zip(o, s)) / den


def pbias(obs, sim):
    """Percent bias, 100 sum(obs - sim) / sum(obs): positive when the model underestimates (Moriasi et al. 2007)."""
    o, s = _fit_pairs(obs, sim)
    total = sum(o)
    if total == 0:
        raise GeoError("size", "The observed values add up to 0")
    return 100 * sum(a - b for a, b in zip(o, s)) / total


def kge(obs, sim):
    """Kling-Gupta efficiency (Gupta et al. 2009), 1 is perfect; the observed mean as a model scores 1 - sqrt(2)."""
    o, s = _fit_pairs(obs, sim)
    mo, ms = _mean(o), _mean(s)
    so, ss = _sd(o, mo), _sd(s, ms)
    if so == 0 or mo == 0:
        raise GeoError("size", "The observed values are all the same, or their mean is 0")
    # A constant simulation has no correlation; r = 0 there, which gives Knoben et al.'s 1 - sqrt(2) for the mean
    if ss == 0:
        r = 0.0
    else:
        r = sum((a - mo) * (b - ms) for a, b in zip(o, s)) / ((len(o) - 1) * so * ss)
    return 1 - math.sqrt((r - 1) ** 2 + (ss / so - 1) ** 2 + (ms / mo - 1) ** 2)
