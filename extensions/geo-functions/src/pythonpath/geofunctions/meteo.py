"""Humidity, pressure and wind.

Humidity and pressure follow FAO Irrigation and Drainage Paper 56 (Allen et al. 1998), chapter 3
(https://www.fao.org/4/x0490e/x0490e07.htm), so that they match its evapotranspiration: saturation vapour pressure
e°(T) = 0.6108 exp(17.27 T / (T + 237.3)) kPa (eq. 11), and relative humidity RH = 100 ea / e°(T). Dew point is that
equation solved for T, so MET_DEWPOINT and MET_RH are exact inverses of each other.

Wind directions are where the wind blows from, degrees clockwise from true north, as reported in meteorology: a
north wind (0°) blows towards the south, so its v component is negative.
"""

import math

from geofunctions.coords import GeoError
from geofunctions.geodesy import number_of



def _temp(t, name="temperature"):
    x = number_of(t, name)
    if not -100 <= x <= 100:  # air temperatures; eq. 11 breaks down at -237.3
        raise GeoError("range", f"The {name} {x} °C is beyond -100 to 100")
    return x


def _rh(rh):
    x = number_of(rh, "relative humidity")
    if not 0 < x <= 100:
        raise GeoError("range", f"The relative humidity {x} % is not above 0 and at most 100")
    return x


def es(t):
    """Saturation vapour pressure e°(T), kPa, at t °C (FAO-56 eq. 11)."""
    x = _temp(t)
    return 0.6108 * math.exp(17.27 * x / (x + 237.3))


def slope(t):
    """Slope of the saturation vapour pressure curve, kPa °C-1, at t °C: the derivative of eq. 11 (FAO-56 eq. 13)."""
    x = _temp(t)
    return 4098 * es(x) / (x + 237.3) ** 2


def ea(t, rh):
    """Actual vapour pressure, kPa, from air temperature (°C) and relative humidity (%)."""
    return es(t) * _rh(rh) / 100


def vpd(t, rh):
    """Vapour pressure deficit e°(T) - ea, kPa."""
    return es(t) - ea(t, rh)


def dewpoint_of_ea(e):
    """Dew point, °C, at which e°(Td) = e kPa: FAO-56 eq. 11 solved for T."""
    if e <= 0:
        raise GeoError("range", "The vapour pressure must be above 0")
    g = math.log(e / 0.6108)
    return 237.3 * g / (17.27 - g)


def dewpoint(t, rh):
    """Dew point, °C, from air temperature (°C) and relative humidity (%)."""
    return dewpoint_of_ea(ea(t, rh))


def rh(t, td):
    """Relative humidity, %, from air temperature and dew point (°C). Above 100 when the dew point is above t."""
    return 100 * es(_temp(td, "dew point")) / es(t)


def pressure(z):
    """Atmospheric pressure, kPa, at z metres above sea level (FAO-56 eq. 7)."""
    h = number_of(z, "elevation")
    if not -500 <= h <= 9000:
        raise GeoError("range", f"The elevation {h} m is beyond -500 to 9000")
    return 101.3 * ((293 - 0.0065 * h) / 293) ** 5.26


def psychro(p):
    """Psychrometric constant, kPa °C-1, at pressure p kPa (FAO-56 eq. 8: 0.665e-3 P)."""
    x = number_of(p, "pressure")
    if x <= 0:
        raise GeoError("range", "The pressure must be above 0")
    return 0.665e-3 * x


def wind2m(speed, z):
    """Wind speed at 2 m from a speed measured z metres above the ground (FAO-56 eq. 47, a log profile over grass)."""
    u = number_of(speed, "wind speed")
    h = number_of(z, "height")
    if h <= 0.1:  # 67.8 z - 5.42 must stay above 1
        raise GeoError("range", "The height must be above 0.1 m")
    if u < 0:
        raise GeoError("range", "The wind speed cannot be negative")
    return u * 4.87 / math.log(67.8 * h - 5.42)


def wind_uv(speed, direction):
    """(u, v): the wind's eastward and northward components, from its speed and the direction it blows from."""
    s = number_of(speed, "wind speed")
    d = math.radians(number_of(direction, "wind direction"))
    if s < 0:
        raise GeoError("range", "The wind speed cannot be negative")
    return -s * math.sin(d), -s * math.cos(d)


def wind_sd(u, v):
    """(speed, direction it blows from in degrees, 0 to 360) from the eastward and northward components. Calm (0, 0)
    has direction 0."""
    x, y = number_of(u, "u"), number_of(v, "v")
    s = math.hypot(x, y)
    return s, (math.degrees(math.atan2(-x, -y)) % 360 if s else 0.0)


def wind_mean(directions, speeds=None):
    """(direction, speed, steadiness) of the vector mean of winds. directions and speeds are lists; None entries (empty
    cells) are skipped in pairs. Without speeds every wind counts as 1, and speed is the mean resultant length (0 to 1).
    Steadiness is the vector mean speed over the mean speed, 0 to 1."""
    if speeds is not None and len(speeds) != len(directions):
        raise GeoError("size", "The directions and speeds have different sizes")
    su = sv = total = 0.0
    n = 0
    for i, d in enumerate(directions):
        s = None if speeds is None else speeds[i]
        if d is None and (speeds is None or s is None):
            continue
        if d is None or (speeds is not None and s is None):
            raise GeoError("empty", f"Wind {i + 1} has only one of direction and speed")
        sp = 1.0 if speeds is None else number_of(s, "wind speed")
        if sp < 0:
            raise GeoError("range", "A wind speed is negative")
        u, v = wind_uv(sp, d)
        su, sv, total, n = su + u, sv + v, total + sp, n + 1
    if not n:
        raise GeoError("points", "No winds")
    speed, direction = wind_sd(su / n, sv / n)
    return direction, speed, (speed / (total / n) if total else 0.0)
