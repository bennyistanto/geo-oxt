"""Climate indices: the Standardized Precipitation Index, anomalies, and the ETCCDI precipitation indices.

SPI: a gamma distribution, fitted per calendar period (each month, or each dekad) over a base period, with the
share of zero totals as a separate probability, then turned into a standard normal value. The gamma shape is Thom's
(1958) approximation of the maximum-likelihood estimate. This follows the steps in WMO-No. 1090 (2012) as summarised
by the Ontario Ministry of Natural Resources and Forestry (2016), and the same choices as the precip-index package
(github.com/bennyistanto/precip-index): at least 4 non-zero totals per period, probability kept within 1e-10 of
0 and 1, SPI kept within -3.09 and 3.09.

ETCCDI precipitation indices: definitions at https://etccdi.pacificclimate.org/list_27_indices.shtml.
"""

import math

from geofunctions import dates, stats
from geofunctions.coords import GeoError
from geofunctions.geodesy import number_of

MIN_NONZERO = 4
SPI_LIMIT = 3.09
_EPS = 1e-10


def _whole_number(x, name, lo=1):
    v = number_of(x, name)
    if v != int(v) or v < lo:
        raise GeoError("range", f"The {name} must be a whole number from {lo}")
    return int(v)


def _calendar(n, when, per_year, consecutive):
    """(group, year) of each of n values: the month or dekad of the year from dates, else the position modulo
    per_year (year None). With consecutive, the dates must follow each other without a gap."""
    if when is None:
        return [(i % per_year, None) for i in range(n)]
    if len(when) != n:
        raise GeoError("size", "The dates and the values have different sizes")
    if per_year not in (12, 36):
        raise GeoError("range", "With dates, the periods per year are 12 (months) or 36 (dekads)")
    out = []
    for w in when:
        d = dates.date_of(w)[0]
        out.append((d.month - 1 if per_year == 12 else dates.dekad(w) - 1, d.year))
    if consecutive:
        for (g0, y0), (g1, y1) in zip(out, out[1:]):
            if (g0 + 1) % per_year != g1 or y1 != y0 + (g1 == 0):
                raise GeoError("order", "The dates must be consecutive " + ("months" if per_year == 12 else "dekads")
                               + ", oldest first, without gaps")
    return out


def _base(cal, base_from, base_to):
    """Whether each value is in the base (reference) period, from and to given as years."""
    if base_from is None and base_to is None:
        return [True] * len(cal)
    if cal and cal[0][1] is None:
        raise GeoError("base", "Give the dates to use a base period")
    lo = -math.inf if base_from is None else _whole_number(base_from, "first base year")
    hi = math.inf if base_to is None else _whole_number(base_to, "last base year")
    if lo > hi:
        raise GeoError("base", "The base period ends before it starts")
    return [lo <= y <= hi for _, y in cal]


def gamma_fit(totals):
    """(shape, scale, probability of zero) from the totals of one calendar period, or None when there are fewer
    than 4 non-zero totals or they are all the same."""
    if not totals:
        return None
    q = sum(1 for t in totals if t == 0) / len(totals)
    nz = [t for t in totals if t > 0]
    if len(nz) < MIN_NONZERO:
        return None
    mean = sum(nz) / len(nz)
    a = math.log(mean) - sum(math.log(t) for t in nz) / len(nz)
    if a <= 0:
        return None
    shape = (1 + math.sqrt(1 + 4 * a / 3)) / (4 * a)
    return shape, mean / shape, q


def spi_of(total, fit):
    """The SPI of one total from (shape, scale, probability of zero)."""
    shape, scale, q = fit
    h = q if total == 0 else q + (1 - q) * stats.gammainc(shape, total / scale)
    z = stats.norm_ppf(min(max(h, _EPS), 1 - _EPS))
    return min(max(z, -SPI_LIMIT), SPI_LIMIT)


def spi(precip, scale, when=None, base_from=None, base_to=None, per_year=None):
    """The SPI of each value of a series of precipitation totals (oldest first, one per month or per dekad).

    scale: how many periods are added up (1, 3, 6, 12...). when: the date of each value, for the calendar and the
    base period. per_year: 12 (default) or 36; without dates any number, counted from the first value.
    Returns a list: None where there is no total (the first scale - 1 values, or a window with an empty cell),
    NaN where the calendar period has too few totals for a fit."""
    p = stats.numbers(precip, "precipitation", keep=True)
    if any(v is not None and v < 0 for v in p):
        raise GeoError("range", "Precipitation cannot be negative")
    k = _whole_number(scale, "scale")
    per = 12 if per_year is None else _whole_number(per_year, "periods per year")
    cal = _calendar(len(p), when, per, consecutive=True)
    in_base = _base(cal, base_from, base_to)
    totals = [None] * len(p)
    for i in range(k - 1, len(p)):
        window = p[i - k + 1:i + 1]
        if all(v is not None for v in window):
            totals[i] = sum(window)
    fits = {}
    for g in range(per):
        fits[g] = gamma_fit([t for t, (gg, _), b in zip(totals, cal, in_base) if gg == g and b and t is not None])
    return [None if t is None else math.nan if fits[g] is None else spi_of(t, fits[g])
            for t, (g, _) in zip(totals, cal)]


# The SPI classes of WMO-No. 1090 as listed by Ontario MNRF (2016), table 1. The Indonesian names are this
# extension's own translation, not an official BMKG wording.
_CLASSES = {
    3: ("Extremely wet", "Basah ekstrem"),
    2: ("Very wet", "Sangat basah"),
    1: ("Moderately wet", "Agak basah"),
    0: ("Near normal", "Mendekati normal"),
    -1: ("Moderately dry", "Agak kering"),
    -2: ("Severely dry", "Sangat kering"),
    -3: ("Extremely dry", "Kering ekstrem"),
}


def _class_code(x):
    """Table 1 bounds: 2.0 and above, 1.5 to 1.99, 1.0 to 1.49, -0.99 to 0.99, -1.0 to -1.49, -1.5 to -1.99,
    -2.0 and below."""
    if x >= 1:
        return 3 if x >= 2 else 2 if x >= 1.5 else 1
    if x <= -1:
        return -3 if x <= -2 else -2 if x <= -1.5 else -1
    return 0


def spi_class(value, lang=None):
    """The class of an SPI (or SPEI) value: 2 and above extremely wet, ..., -2 and below extremely dry.
    lang: "en" (default), "id", or "number" for -3 to 3."""
    x = number_of(value, "index")
    if math.isnan(x):
        raise GeoError("number", "The index is not a number")
    key = "en" if lang is None else str(lang).strip().lower()
    if key not in ("en", "id", "number", "angka"):
        raise GeoError("lang", f"{lang!r} is not en, id or number")
    code = _class_code(x)
    if key in ("number", "angka"):
        return float(code)
    return _CLASSES[code][1 if key == "id" else 0]


_HOW = {"difference": "d", "diff": "d", "selisih": "d", "percent": "p", "persen": "p", "%": "p",
        "z": "z", "standardised": "z", "standardized": "z", "baku": "z"}


def anomaly(values, when=None, base_from=None, base_to=None, how=None, per_year=None):
    """Each value minus the mean of its calendar period (month or dekad from the dates; without dates the whole
    series, or the position modulo per_year) over the base period. how: difference (default), percent of the
    mean, or z (divided by the sample standard deviation). None for an empty cell, NaN when the base has too few."""
    x = stats.numbers(values, keep=True)
    mode = "d" if how is None else _HOW.get(str(how).strip().lower())
    if mode is None:
        raise GeoError("how", f"{how!r} is not difference, percent or z")
    per = (12 if when is not None else 1) if per_year is None else _whole_number(per_year, "periods per year")
    cal = _calendar(len(x), when, per, consecutive=False)
    in_base = _base(cal, base_from, base_to)
    ref = {}
    for g in range(per):
        v = [a for a, (gg, _), b in zip(x, cal, in_base) if gg == g and b and a is not None]
        m = sum(v) / len(v) if v else None
        sd = stats._sd(v, m) if len(v) > 1 else None
        ref[g] = (m, sd)
    out = []
    for a, (g, _) in zip(x, cal):
        m, sd = ref[g]
        if a is None:
            out.append(None)
        elif m is None or (mode == "z" and not sd) or (mode == "p" and m == 0):
            out.append(math.nan)
        else:
            out.append(a - m if mode == "d" else 100 * (a - m) / m if mode == "p" else (a - m) / sd)
    return out


ETCCDI = ("rx1day", "rx5day", "sdii", "r10mm", "r20mm", "rnnmm", "cdd", "cwd", "prcptot")


def etccdi(precip, index, threshold=None):
    """One ETCCDI precipitation index over the daily totals given (mm, oldest first), e.g. one year of them.

    rx1day, rx5day: the largest 1-day and 5-consecutive-day totals. sdii: total on wet days / number of wet days.
    r10mm, r20mm, rnnmm: days with at least 10, 20 or threshold mm. cdd, cwd: the longest run of dry (< 1 mm) or
    wet (>= 1 mm) days. prcptot: total on wet days. Empty cells are missing days: they are skipped, break a run, and
    a 5-day window with one is not counted. threshold replaces the 1 mm wet day (no longer the ETCCDI definition)
    except for rnnmm, where it is nn."""
    p = stats.numbers(precip, "precipitation", keep=True)
    if any(v is not None and v < 0 for v in p):
        raise GeoError("range", "Precipitation cannot be negative")
    have = [v for v in p if v is not None]
    if not have:
        raise GeoError("empty", "There are no values")
    key = str(index).strip().lower().replace(" ", "")
    if key not in ETCCDI:
        raise GeoError("index", f"{index!r} is not one of: {', '.join(ETCCDI)}")
    thr = None if threshold is None else number_of(threshold, "threshold")
    if thr is not None and thr <= 0:
        raise GeoError("range", "The threshold must be above 0")
    wet = 1.0 if thr is None or key == "rnnmm" else thr
    if key == "rx1day":
        return max(have)
    if key == "rx5day":
        sums = [sum(p[i:i + 5]) for i in range(len(p) - 4) if all(v is not None for v in p[i:i + 5])]
        if not sums:
            raise GeoError("size", "There are no 5 consecutive days")
        return max(sums)
    if key in ("r10mm", "r20mm", "rnnmm"):
        level = {"r10mm": 10.0, "r20mm": 20.0}.get(key, thr)
        if level is None:
            raise GeoError("threshold", "rnnmm needs the threshold nn, in mm")
        return float(sum(1 for v in have if v >= level))
    wet_days = [v for v in have if v >= wet]
    if key == "prcptot":
        return sum(wet_days)
    if key == "sdii":
        if not wet_days:
            raise GeoError("size", "There are no wet days")
        return sum(wet_days) / len(wet_days)
    best = run = 0
    for v in p:
        hit = v is not None and ((v >= wet) if key == "cwd" else (v < wet))
        run = run + 1 if hit else 0
        best = max(best, run)
    return float(best)
