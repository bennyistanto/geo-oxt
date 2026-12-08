"""Reference evapotranspiration ET0 (FAO-56).

FAO Irrigation and Drainage Paper 56 (Allen, Pereira, Raes and Smith 1998), chapters 3 and 4:
https://www.fao.org/4/x0490e/x0490e07.htm and https://www.fao.org/4/x0490e/x0490e08.htm. Equation numbers are FAO-56's.
Daily steps only: the soil heat flux G is taken as 0 (eq. 42).
"""

import math

from geofunctions import meteo, sun
from geofunctions.coords import GeoError
from geofunctions.geodesy import number_of

SIGMA = 4.903e-9        # Stefan-Boltzmann, MJ K-4 m-2 day-1
ALBEDO = 0.23           # hypothetical grass reference crop (eq. 38)
DEFAULT_WIND = 2.0      # m s-1, FAO-56's temporary estimate when no wind data exist
MIN_WIND = 0.5          # FAO-56: u2 limited to about 0.5 m s-1 or more


def _missing(x):
    """An optional daily input left out or empty. Calc passes an empty cell as 0, and 0 is not a real daily value of
    humidity, wind or radiation, so 0 counts as missing too."""
    return x is None or (isinstance(x, str) and not x.strip()) or (isinstance(x, (int, float)) and x == 0)


def _temps(tmin, tmax):
    lo, hi = number_of(tmin, "Tmin"), number_of(tmax, "Tmax")
    if lo > hi:
        raise GeoError("order", f"Tmin {lo} is above Tmax {hi}")
    if lo < -60 or hi > 60:
        raise GeoError("range", "The temperatures are beyond -60 to 60 °C")
    return lo, hi


def ea_daily(tmin, tmax, rhmin=None, rhmax=None):
    """Actual vapour pressure, kPa, for a day: eq. 17 from RHmin and RHmax, eq. 18 from RHmax alone, eq. 48 (dew point
    taken as Tmin) without humidity. A daily mean RH given as both RHmin and RHmax gives eq. 19."""
    lo, hi = _temps(tmin, tmax)
    if _missing(rhmax):
        if not _missing(rhmin):
            raise GeoError("rh", "RHmin alone is not enough: give RHmax too, or the mean RH as both")
        return meteo.es(lo)
    r_max = meteo._rh(rhmax)
    if _missing(rhmin):
        return meteo.es(lo) * r_max / 100
    r_min = meteo._rh(rhmin)
    if r_min > r_max:
        raise GeoError("order", f"RHmin {r_min} is above RHmax {r_max}")
    return (meteo.es(lo) * r_max / 100 + meteo.es(hi) * r_min / 100) / 2


def et0(tmin, tmax, lat, z, date, rhmin=None, rhmax=None, u2=None, rs=None, krs=None, parts=False):
    """FAO Penman-Monteith reference evapotranspiration, mm day-1 (eq. 6), with G = 0.

    tmin, tmax: °C at 2 m. lat: degrees. z: metres above sea level. date: the day. rhmin, rhmax: %; u2: wind at 2 m,
    m s-1; rs: solar radiation, MJ m-2 day-1. Missing humidity, wind or radiation are estimated as FAO-56 chapter 3
    advises: ea from Tmin (eq. 48), u2 = 2 m s-1, Rs from the temperature range (eq. 50) with krs 0.16 (interior) or
    0.19 (coastal). With parts TRUE, a dict of the intermediate values instead.
    """
    lo, hi = _temps(tmin, tmax)
    t = (lo + hi) / 2
    p = meteo.pressure(z)
    gamma = meteo.psychro(p)
    delta = meteo.slope(t)
    e_s = (meteo.es(lo) + meteo.es(hi)) / 2                                     # eq. 12
    e_a = ea_daily(lo, hi, rhmin, rhmax)
    wind = DEFAULT_WIND if _missing(u2) else number_of(u2, "wind speed")
    if wind < 0:
        raise GeoError("range", "The wind speed cannot be negative")
    wind = max(wind, MIN_WIND)
    r_a = sun.ra(lat, date)
    r_so = sun.rso(lat, date, z)
    if _missing(rs):
        k = 0.16 if _missing(krs) else number_of(krs, "krs")
        if not 0.1 <= k <= 0.25:
            raise GeoError("range", "krs is 0.16 inland or 0.19 on the coast")
        r_s = min(k * math.sqrt(hi - lo) * r_a, r_so)                            # eq. 50, at most Rso
    else:
        r_s = number_of(rs, "solar radiation")
        if r_s < 0:
            raise GeoError("range", "The solar radiation cannot be negative")
    r_ns = (1 - ALBEDO) * r_s                                                   # eq. 38
    ratio = min(r_s / r_so, 1.0) if r_so > 0 else 0.0
    r_nl = (SIGMA * ((hi + 273.16) ** 4 + (lo + 273.16) ** 4) / 2
            * (0.34 - 0.14 * math.sqrt(e_a)) * (1.35 * ratio - 0.35))            # eq. 39
    r_n = r_ns - r_nl                                                           # eq. 40
    den = delta + gamma * (1 + 0.34 * wind)
    rad_term = 0.408 * r_n * delta / den
    aero_term = 900 / (t + 273) * wind * (e_s - e_a) * gamma / den
    if parts:
        return dict(tmean=t, p=p, gamma=gamma, delta=delta, es=e_s, ea=e_a, u2=wind, ra=r_a, rso=r_so, rs=r_s,
                    rns=r_ns, rnl=r_nl, rn=r_n, radiation=rad_term, aerodynamic=aero_term, et0=rad_term + aero_term)
    return rad_term + aero_term


def et0_hargreaves(tmin, tmax, lat, date):
    """Hargreaves reference evapotranspiration, mm day-1 (eq. 52), when only temperatures exist."""
    lo, hi = _temps(tmin, tmax)
    return 0.0023 * ((lo + hi) / 2 + 17.8) * math.sqrt(hi - lo) * 0.408 * sun.ra(lat, date)
