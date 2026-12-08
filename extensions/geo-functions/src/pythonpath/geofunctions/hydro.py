"""Hydrology and hydraulics for small catchments and channels, in SI units.

Sources:
- SCS curve number runoff: USDA NRCS National Engineering Handbook part 630, chapter 10, "Estimation of Direct
  Runoff from Storm Rainfall" (210-VI-NEH, July 2004), eqs. 10-9 to 10-13, from directives.nrcs.usda.gov.
- Rational method (eq. 4-20), IDF power law (eq. 4-21), Kerby (eq. 4-14) and Kirpich (eq. 4-15) times: TxDOT
  Hydraulic Design Manual, chapter 4 (https://www.txdot.gov/manuals/des/hyd/chapter-4--hydrology.html).
- Manning's equation: TxDOT Hydraulic Design Manual, chapter 6, eqs. 6-2 and 6-3, with z = 1 for metric units.
"""

import math

from geofunctions.coords import GeoError
from geofunctions.geodesy import number_of

MILE = 1609.344
KERBY_MAX_LENGTH = 1200 * 0.3048   # m: the longest overland flow in the development of the Kerby equation (TxDOT)
KERBY_N = (0.02, 0.10, 0.20, 0.40, 0.60, 0.80)  # TxDOT table 4-5 retardance values
MAIN_CHANNEL_MAX = 50 * MILE       # Kerby-Kirpich main channels: 1 to 50 miles (TxDOT, after Roussel et al. 2005)
KIRPICH_MIN_LENGTH = MILE - KERBY_MAX_LENGTH  # the shortest channel part of a 1-mile main channel
MAIN_SLOPE_MAX = 0.02              # main-channel slopes 0.002 to 0.02; below 0.002 the low-slope adjustment applies
LOW_SLOPE = 0.002
LOW_SLOPE_ADD = 0.0005             # Cleveland et al. 2012, as given by TxDOT


def _positive(x, name, zero=False):
    v = number_of(x, name)
    if not (v >= 0 if zero else v > 0):
        raise GeoError("range", f"The {name} must be {'0 or more' if zero else 'above 0'}")
    return v


def scs_runoff(p, cn, ia_ratio=None):
    """Direct runoff Q, mm, from storm rainfall p, mm, and curve number cn (NEH 630 ch. 10): S = 25400/CN - 254,
    Ia = 0.2 S, Q = (P - Ia)^2 / (P - Ia + S), 0 when P <= Ia. Published curve numbers assume Ia = 0.2 S."""
    rain = _positive(p, "rainfall", zero=True)
    c = number_of(cn, "curve number")
    if not 0 < c <= 100:
        raise GeoError("valid", "The curve number must be above 0 and at most 100")
    r = 0.2 if ia_ratio is None else number_of(ia_ratio, "Ia ratio")
    if not 0 <= r <= 1:
        raise GeoError("range", "The Ia ratio must be 0 to 1")
    s = 25400 / c - 254                                                         # eq. 10-13
    ia = r * s
    return 0.0 if rain <= ia else (rain - ia) ** 2 / (rain - ia + s)            # eqs. 10-9, 10-1


def rational(c, i, area):
    """Peak discharge, m3/s, from runoff coefficient c, rainfall intensity i (mm/h) and area (ha): Q = C i A / 360."""
    k = number_of(c, "runoff coefficient")
    if not 0 <= k <= 1:
        raise GeoError("range", "The runoff coefficient must be 0 to 1")
    return k * _positive(i, "intensity", zero=True) * _positive(area, "area") / 360


# GeoError code "valid": outside the range a method's source gives. Calc shows it as #NUM!; other bad input as Err:502.


def tc(length, slope, method=None, retardance=None):
    """Time of concentration, minutes, along a flow length (m) of dimensionless slope (m/m), within the ranges TxDOT
    gives for the Kerby-Kirpich method (Roussel et al. 2005; low slopes after Cleveland et al. 2012).

    kirpich (default): channel flow, 0.0195 L^0.770 S^-0.385. The main channel (divide to outlet) must be 1 to 50
    miles long; L is the main channel less any overland part, which Kerby limits to 1,200 ft, so L must be at least
    1 mile - 1,200 ft and at most 50 miles. Its slope, the main-channel slope, at most 0.02.
    kerby: overland flow, 1.44 (L N)^0.467 S^-0.235, L at most 1,200 ft, N one of the TxDOT table values (not
    interpolated). Both: a slope below 0.002 is a low-slope condition and S + 0.0005 is used, as TxDOT says it should.
    """
    L = _positive(length, "length")
    S = _positive(slope, "slope", zero=True)
    key = "kirpich" if method is None else str(method).strip().lower()
    if key not in ("kirpich", "kerby"):
        raise GeoError("method", f"{method!r} is not kirpich or kerby")
    s_used = S + LOW_SLOPE_ADD if S < LOW_SLOPE else S
    if key == "kirpich":
        if retardance is not None:
            raise GeoError("method", "A retardance is for the Kerby method")
        if not KIRPICH_MIN_LENGTH <= L <= MAIN_CHANNEL_MAX:
            raise GeoError("valid", "Kerby-Kirpich holds for main channels of 1 to 50 miles: the channel length "
                                    "must be 1,244 m (1 mile less the longest overland flow) to 80,467 m")
        if S > MAIN_SLOPE_MAX:
            raise GeoError("valid", "Kerby-Kirpich holds for main-channel slopes up to 0.02")
        return 0.0195 * L ** 0.770 * s_used ** -0.385
    if retardance is None:
        raise GeoError("method", "The Kerby method needs the retardance N (0.02 pavement to 0.8 dense grass)")
    N = _positive(retardance, "retardance")
    if not any(abs(N - k) < 1e-9 for k in KERBY_N):
        raise GeoError("valid", "The retardance N is one of 0.02, 0.10, 0.20, 0.40, 0.60 or 0.80 (TxDOT table 4-5; "
                                "do not interpolate)")
    if L > KERBY_MAX_LENGTH:
        raise GeoError("valid", "The Kerby equation was developed for overland flow up to 1,200 ft (366 m)")
    return 1.44 * (L * N) ** 0.467 * s_used ** -0.235


def idf(duration, b, d=None, e=None):
    """Rainfall intensity from an IDF power law, b / (t + d)^e (TxDOT eq. 4-21). d defaults to 0 and e to 1 (the
    Talbot form when d is given). The units are those the coefficients were fitted in."""
    t = _positive(duration, "duration")
    dd = 0.0 if d is None else number_of(d, "d")
    ee = 1.0 if e is None else number_of(e, "e")
    if t + dd <= 0:
        raise GeoError("range", "The duration plus d must be above 0")
    return number_of(b, "b") / (t + dd) ** ee


def manning(n, area, perimeter, slope):
    """(velocity m/s, discharge m3/s) of uniform flow: v = (1/n) R^(2/3) S^(1/2), R = A / P, Q = v A."""
    nn = _positive(n, "roughness n")
    a = _positive(area, "area")
    p = _positive(perimeter, "wetted perimeter")
    s = _positive(slope, "slope", zero=True)
    v = (a / p) ** (2 / 3) * math.sqrt(s) / nn
    return v, v * a


_SHAPES = {"rectangle": "r", "rect": "r", "persegi": "r", "trapezoid": "t", "trap": "t", "trapesium": "t",
           "triangle": "v", "tri": "v", "segitiga": "v", "circle": "c", "pipe": "c", "lingkaran": "c", "pipa": "c"}


def section(shape, width, depth, side=None):
    """(area, wetted perimeter, hydraulic radius, top width) of flow at a depth in a channel section.
    rectangle and trapezoid: bottom width; triangle: width ignored; circle: width is the diameter. side: the side
    slope z, horizontal per 1 vertical (trapezoid, triangle)."""
    key = _SHAPES.get(str(shape).strip().lower()) if shape is not None else None
    if key is None:
        raise GeoError("shape", f"{shape!r} is not rectangle, trapezoid, triangle or circle")
    y = _positive(depth, "depth")
    if key == "c":
        dia = _positive(width, "diameter")
        if y > dia:
            raise GeoError("range", "The depth is more than the diameter")
        theta = 2 * math.acos(1 - 2 * y / dia)
        a = dia * dia / 8 * (theta - math.sin(theta))
        p = dia * theta / 2
        top = dia * math.sin(theta / 2)
        return a, p, a / p, top
    z = 0.0 if side is None else _positive(side, "side slope", zero=True)
    if key == "r":
        if side is not None and z != 0:
            raise GeoError("shape", "A rectangle has no side slope: use trapezoid")
        b = _positive(width, "width")
    elif key == "v":
        if z == 0:
            raise GeoError("shape", "A triangle needs a side slope above 0")
        b = 0.0
    else:
        b = _positive(width, "width", zero=True)
        if b == 0 and z == 0:
            raise GeoError("shape", "A trapezoid needs a width or a side slope")
    a = (b + z * y) * y
    p = b + 2 * y * math.sqrt(1 + z * z)
    return a, p, a / p, b + 2 * z * y
