"""The sun: rise, set, noon and position (NOAA), and daily radiation and day length (FAO-56).

Rise, set, noon, elevation and azimuth follow the NOAA Solar Calculator, which is based on Meeus, Astronomical
Algorithms (https://gml.noaa.gov/grad/solcalc/calcdetails.html; NOAA states rise and set to within a minute between
72°S and 72°N, within 10 minutes beyond). Here the rise and set are refined by evaluating the sun at the event itself,
not at noon. Radiation and day length follow FAO Irrigation and Drainage Paper 56 (Allen et al. 1998), chapter 3:
https://www.fao.org/4/x0490e/x0490e07.htm. Equation numbers below are FAO-56's.
"""

import math

from geofunctions.coords import GeoError
from geofunctions.dates import date_of, day_of_year, serial_of
from geofunctions.geodesy import _truthy, lat_of, lon_of, number_of

GSC = 0.0820            # solar constant, MJ m-2 min-1 (FAO-56 eq. 21)
RISE_ANGLE = -0.833     # sun's centre at rise and set: 0.833° of refraction and the sun's radius (NOAA)


def _tz(tz):
    """Hours east of UTC (Jakarta 7, New York -5). Left out: 0, UTC."""
    if tz is None or (isinstance(tz, str) and not tz.strip()):
        return 0.0
    h = number_of(tz, "time zone")
    if not -14 <= h <= 14:
        raise GeoError("tz", f"The time zone {h} is not between -14 and 14 hours")
    return h


# NOAA / Meeus ---------------------------------------------------------------------------------------------------------

def _solar(jd):
    """(declination in degrees, equation of time in minutes) at Julian day jd (NOAA spreadsheet)."""
    jc = (jd - 2451545) / 36525
    l0 = (280.46646 + jc * (36000.76983 + jc * 0.0003032)) % 360
    m = 357.52911 + jc * (35999.05029 - 0.0001537 * jc)
    e = 0.016708634 - jc * (0.000042037 + 0.0000001267 * jc)
    mr = math.radians(m)
    c = (math.sin(mr) * (1.914602 - jc * (0.004817 + 0.000014 * jc)) + math.sin(2 * mr) * (0.019993 - 0.000101 * jc)
         + math.sin(3 * mr) * 0.000289)
    omega = math.radians(125.04 - 1934.136 * jc)
    app_long = l0 + c - 0.00569 - 0.00478 * math.sin(omega)
    obliq = 23 + (26 + (21.448 - jc * (46.815 + jc * (0.00059 - jc * 0.001813))) / 60) / 60 + 0.00256 * math.cos(omega)
    decl = math.degrees(math.asin(math.sin(math.radians(obliq)) * math.sin(math.radians(app_long))))
    y = math.tan(math.radians(obliq / 2)) ** 2
    l0r = math.radians(l0)
    eqt = 4 * math.degrees(y * math.sin(2 * l0r) - 2 * e * math.sin(mr) + 4 * e * y * math.sin(mr) * math.cos(2 * l0r)
                           - 0.5 * y * y * math.sin(4 * l0r) - 1.25 * e * e * math.sin(2 * mr))
    return decl, eqt


def _jd(serial_utc):
    return serial_utc + 2415018.5


def noon(lon, date, tz=None):
    """Solar noon as a Calc time of day (local time at tz hours east of UTC)."""
    x, h = lon_of(lon), _tz(tz)
    day = math.floor(serial_of(date))
    t = 0.5 - x / 360
    for _ in range(2):
        t = (720 - 4 * x - _solar(_jd(day + t))[1]) / 1440
    return (t + h / 24) % 1


def _event(lat, lon, date, tz, angle, rising):
    y, x, h = lat_of(lat), lon_of(lon), _tz(tz)
    a = RISE_ANGLE if angle is None or (isinstance(angle, str) and not angle.strip()) else number_of(angle, "angle")
    if not -20 <= a <= 20:
        raise GeoError("angle", "The angle must be between -20 and 20 degrees")
    day = math.floor(serial_of(date))
    t = 0.5 - h / 24  # local noon, in UTC days from the date's midnight UTC
    for _ in range(4):
        decl, eqt = _solar(_jd(day + t))
        p, d = math.radians(y), math.radians(decl)
        cos_h = (math.sin(math.radians(a)) - math.sin(p) * math.sin(d)) / (math.cos(p) * math.cos(d))
        if cos_h < -1:
            raise GeoError("polar", "The sun stays above that angle all day")
        if cos_h > 1:
            raise GeoError("polar", "The sun stays below that angle all day")
        ha = math.degrees(math.acos(cos_h))
        t = (720 - 4 * x - eqt + (-4 * ha if rising else 4 * ha)) / 1440
    return (t + h / 24) % 1


def sunrise(lat, lon, date, tz=None, angle=None):
    """Sunrise as a Calc time of day. angle: the sun's elevation at the event, -0.833 by default (the upper edge on
    the horizon, with refraction); -6, -12, -18 for civil, nautical, astronomical dawn."""
    return _event(lat, lon, date, tz, angle, True)


def sunset(lat, lon, date, tz=None, angle=None):
    """Sunset as a Calc time of day; angle as for sunrise."""
    return _event(lat, lon, date, tz, angle, False)


def _position(lat, lon, when, tz):
    """(zenith in degrees, hour angle in degrees, declination in degrees) at a local Calc date-time."""
    y, x, h = lat_of(lat), lon_of(lon), _tz(tz)
    s = serial_of(when, "date and time")
    decl, eqt = _solar(_jd(s - h / 24))
    tst = ((s % 1) * 1440 + eqt + 4 * x - 60 * h) % 1440
    ha = tst / 4 - 180
    p, d = math.radians(y), math.radians(decl)
    cz = math.sin(p) * math.sin(d) + math.cos(p) * math.cos(d) * math.cos(math.radians(ha))
    return math.degrees(math.acos(max(-1.0, min(1.0, cz)))), ha, decl


def _refraction(e):
    """Atmospheric refraction in degrees at geometric elevation e (NOAA's approximation)."""
    if e > 85:
        return 0.0
    t = math.tan(math.radians(e))
    if e > 5:
        r = 58.1 / t - 0.07 / t ** 3 + 0.000086 / t ** 5
    elif e > -0.575:
        r = 1735 + e * (-518.2 + e * (103.4 + e * (-12.79 + e * 0.711)))
    else:
        r = -20.774 / t
    return r / 3600


def elevation(lat, lon, when, tz=None, refraction=None):
    """Elevation of the sun's centre above the horizon, degrees, at a local date and time. With refraction (the
    default) as seen; with refraction FALSE, geometric."""
    zen, _, _ = _position(lat, lon, when, tz)
    e = 90 - zen
    use = True if refraction is None or (isinstance(refraction, str) and not refraction.strip()) else _truthy(refraction)
    return e + _refraction(e) if use else e


def azimuth(lat, lon, when, tz=None):
    """Direction of the sun, degrees clockwise from true north, at a local date and time."""
    y = lat_of(lat)
    zen, ha, decl = _position(lat, lon, when, tz)
    p, d, z = math.radians(y), math.radians(decl), math.radians(zen)
    if math.sin(z) == 0 or math.cos(p) == 0:
        raise GeoError("zenith", "The sun is straight overhead, or the point is a pole: no direction")
    c = max(-1.0, min(1.0, (math.sin(p) * math.cos(z) - math.sin(d)) / (math.cos(p) * math.sin(z))))
    a = math.degrees(math.acos(c))
    return (a + 180) % 360 if ha > 0 else (540 - a) % 360


# FAO-56 ---------------------------------------------------------------------------------------------------------------

def fao_sun(lat, date):
    """(latitude in radians, J, dr, declination, sunset hour angle) of FAO-56 eqs. 22-25."""
    phi = math.radians(lat_of(lat))
    j = day_of_year(date)
    dr = 1 + 0.033 * math.cos(2 * math.pi * j / 365)                       # eq. 23
    decl = 0.409 * math.sin(2 * math.pi * j / 365 - 1.39)                  # eq. 24
    ws = math.acos(max(-1.0, min(1.0, -math.tan(phi) * math.tan(decl))))   # eq. 25 (eqs. 26-27 at the poles)
    return phi, j, dr, decl, ws


def ra(lat, date):
    """Extraterrestrial radiation, MJ m-2 day-1 (FAO-56 eq. 21)."""
    phi, _, dr, decl, ws = fao_sun(lat, date)
    return (24 * 60 / math.pi * GSC * dr
            * (ws * math.sin(phi) * math.sin(decl) + math.cos(phi) * math.cos(decl) * math.sin(ws)))


def daylength(lat, date):
    """Daylight hours N (FAO-56 eq. 34): from the sunset hour angle, without refraction."""
    return 24 / math.pi * fao_sun(lat, date)[4]


def rso(lat, date, z=None):
    """Clear-sky solar radiation, MJ m-2 day-1 (FAO-56 eq. 37), at z metres above sea level (0 when left out)."""
    h = 0.0 if z is None or (isinstance(z, str) and not z.strip()) else number_of(z, "elevation")
    return (0.75 + 2e-5 * h) * ra(lat, date)


def rs(lat, date, sunshine, a=None, b=None):
    """Solar radiation from sunshine hours, MJ m-2 day-1 (Angstrom, FAO-56 eq. 35), with as = 0.25 and bs = 0.50
    unless calibrated values are given."""
    n = number_of(sunshine, "sunshine hours")
    big_n = daylength(lat, date)
    if n < 0 or n > big_n + 1e-9:
        raise GeoError("sunshine", f"Sunshine hours {n} are beyond 0 to the day length {big_n:.2f}")
    a_s = 0.25 if a is None or (isinstance(a, str) and not a.strip()) else number_of(a, "as")
    b_s = 0.50 if b is None or (isinstance(b, str) and not b.strip()) else number_of(b, "bs")
    return (a_s + b_s * (n / big_n if big_n else 0.0)) * ra(lat, date)
