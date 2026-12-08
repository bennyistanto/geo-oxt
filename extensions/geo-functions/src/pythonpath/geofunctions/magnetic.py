"""The Earth's magnetic field from the World Magnetic Model (WMM2025, NOAA NCEI and the British Geological Survey).

WMM.COF beside this file is NOAA's coefficient file, unchanged, from WMM2025COF.zip
(https://www.ncei.noaa.gov/products/world-magnetic-model/wmm-coefficients, downloaded 2026-12-08). NOAA: "The WMM
source code is in the public domain and not licensed or under copyright." When WMM2030 comes out, replace WMM.COF
with its file: the epoch, the valid years and the coefficients are all read from it.

The field is the spherical harmonic sum of degree 12, Schmidt semi-normalized, at the geocentric position of the
point, rotated back to the geodetic north-east-down frame. It reproduces the 100 test values NOAA ships in the same
zip (tests/test_magnetic.py).

Limits from the WMM2025 technical report (Chulliat et al. 2025, https://doi.org/10.25923/prbc-s316):
- heights from 1 km below the WGS84 ellipsoid to at least 850 km above it (section 3, p. 46);
- blackout zones where the horizontal intensity H on the ellipsoid is below 2000 nT, caution zones below 6000 nT
  (section 1.8, p. 24): "Within a Blackout Zone, WMM declination values are inaccurate";
- the declination error, degrees, sqrt(0.26^2 + (5417 / H)^2) with H in nT (equation 43, p. 63).
"""

import math
from pathlib import Path

from geofunctions import dates
from geofunctions.coords import GeoError
from geofunctions.geodesy import A, E2, lat_of, lon_of, number_of

RADIUS = 6371200.0  # the model's reference radius, metres (report section 1.2)
HEIGHT_MIN, HEIGHT_MAX = -1000.0, 850000.0  # metres above the ellipsoid (report section 3)
BLACKOUT_H, CAUTION_H = 2000.0, 6000.0  # nT, horizontal intensity on the ellipsoid (report section 1.8)
COF = Path(__file__).with_name("WMM.COF")
_model = None


def model():
    """(epoch, name, nmax, {(n, m): (g, h, gdot, hdot)}) read once from WMM.COF."""
    global _model
    if _model is None:
        lines = COF.read_text(encoding="ascii").splitlines()
        head = lines[0].split()
        epoch, name = float(head[0]), head[1]
        coefs = {}
        for line in lines[1:]:
            if line.startswith("9999"):
                break
            n, m, g, h, gd, hd = line.split()
            coefs[int(n), int(m)] = (float(g), float(h), float(gd), float(hd))
        _model = epoch, name, max(n for n, _ in coefs), coefs
    return _model


def valid_years():
    """(first, end) of the decimal years the model is for: its epoch and five years on, end excluded."""
    epoch = model()[0]
    return epoch, epoch + 5.0


def decimal_year(value):
    """A decimal year from a number below 3000 (2026.5), or from a Calc date or ISO text: the year plus the days
    gone since 1 January (with the time of day) over the days in that year."""
    if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value < 3000:
        return float(value)
    day, fraction = dates.date_of(value)
    start = day.replace(month=1, day=1)
    length = (start.replace(year=start.year + 1) - start).days
    return day.year + ((day - start).days + fraction) / length


def _legendre(nmax, x, c):
    """Schmidt semi-normalized P[n][m](x) and dP[n][m]/dphi, x = sin(phi), c = cos(phi) (not 0), without the
    Condon-Shortley phase."""
    p = [[0.0] * (nmax + 1) for _ in range(nmax + 2)]
    p[0][0] = 1.0
    for n in range(1, nmax + 1):
        p[n][n] = (2 * n - 1) * c * p[n - 1][n - 1]
        for m in range(n):
            p[n][m] = ((2 * n - 1) * x * p[n - 1][m] - ((n + m - 1) * p[n - 2][m] if n >= 2 else 0.0)) / (n - m)
    dp = [[0.0] * (nmax + 1) for _ in range(nmax + 1)]
    for n in range(1, nmax + 1):
        for m in range(n + 1):
            # (x^2 - 1) dP/dx = n x P(n, m) - (n + m) P(n-1, m); dP/dphi = cos(phi) dP/dx
            dp[n][m] = -(n * x * p[n][m] - (n + m) * (p[n - 1][m] if m <= n - 1 else 0.0)) / c
    for n in range(1, nmax + 1):
        for m in range(1, n + 1):
            s = math.sqrt(2 * math.factorial(n - m) / math.factorial(n + m))
            p[n][m] *= s
            dp[n][m] *= s
    return p, dp


def field(lat, lon, when, height=None):
    """(X, Y, Z, Xdot, Ydot, Zdot) in nT and nT/year: the field north, east and down at a point (height in metres
    above the WGS84 ellipsoid) on a date, and its yearly change."""
    phi = lat_of(lat)
    lam = math.radians(lon_of(lon))
    h = 0.0 if height is None else number_of(height, "height")
    if not HEIGHT_MIN <= h <= HEIGHT_MAX:
        raise GeoError("valid", "The model is for heights from 1 km below the ellipsoid to 850 km above it")
    t = decimal_year(when)
    first, end = valid_years()
    if not first <= t < end:
        raise GeoError("valid", f"{model()[1]} is for {first:g} to {end:g} (the date is {t:.2f})")
    phi = math.radians(phi)
    # geodetic to geocentric spherical
    rc = A / math.sqrt(1 - E2 * math.sin(phi) ** 2)
    p = (rc + h) * math.cos(phi)
    z = (rc * (1 - E2) + h) * math.sin(phi)
    r = math.hypot(p, z)
    phic = math.atan2(z, p)
    edge = math.pi / 2 - 1e-9  # at a pole the east component is a limit: taken 1e-9 rad (6 mm) away
    phic = max(-edge, min(edge, phic))
    epoch, _, nmax, coefs = model()
    dt = t - epoch
    leg, dleg = _legendre(nmax, math.sin(phic), math.cos(phic))
    xs = ys = zs = xd = yd = zd = 0.0
    for n in range(1, nmax + 1):
        ar = (RADIUS / r) ** (n + 2)
        for m in range(n + 1):
            g0, h0, gd, hd = coefs[n, m]
            g, hh = g0 + dt * gd, h0 + dt * hd
            cm, sm = math.cos(m * lam), math.sin(m * lam)
            xs -= ar * (g * cm + hh * sm) * dleg[n][m]
            ys += ar * m * (g * sm - hh * cm) * leg[n][m]
            zs -= (n + 1) * ar * (g * cm + hh * sm) * leg[n][m]
            xd -= ar * (gd * cm + hd * sm) * dleg[n][m]
            yd += ar * m * (gd * sm - hd * cm) * leg[n][m]
            zd -= (n + 1) * ar * (gd * cm + hd * sm) * leg[n][m]
    ys /= math.cos(phic)
    yd /= math.cos(phic)
    psi = phic - phi  # rotate from geocentric back to geodetic
    cp, sp = math.cos(psi), math.sin(psi)
    return (xs * cp - zs * sp, ys, xs * sp + zs * cp, xd * cp - zd * sp, yd, xd * sp + zd * cp)


ELEMENTS = {"declination": "d", "d": "d", "deklinasi": "d", "inclination": "i", "i": "i", "dip": "i",
            "inklinasi": "i", "h": "h", "horizontal": "h", "x": "x", "north": "x", "utara": "x", "y": "y",
            "east": "y", "timur": "y", "z": "z", "down": "z", "bawah": "z", "f": "f", "total": "f", "intensity": "f",
            "change": "ddot", "ddot": "ddot", "perubahan": "ddot", "zone": "zone", "zona": "zone",
            "error": "error", "uncertainty": "error", "galat": "error"}


def zone(h_surface):
    """"blackout", "caution" or "ok" from the horizontal intensity on the ellipsoid, nT."""
    return "blackout" if h_surface < BLACKOUT_H else "caution" if h_surface < CAUTION_H else "ok"


def declination_error(h_surface):
    """The model's declination uncertainty, degrees, from H on the ellipsoid (report equation 43)."""
    return math.sqrt(0.26 ** 2 + (5417.0 / h_surface) ** 2)


def element(lat, lon, when, height=None, which=None):
    """One element of the field: declination (default) or inclination in degrees, H, X, Y, Z or F in nT, the yearly
    change of the declination in degrees per year, the zone ("ok", "caution", "blackout") or the declination error
    in degrees. The declination and its change are refused in a blackout zone. The zone and the error go by H on the
    ellipsoid below the point, as the report defines them."""
    key = "d" if which is None else ELEMENTS.get(str(which).strip().lower())
    if key is None:
        raise GeoError("element", f"{which!r} is not one of: declination, inclination, h, x, y, z, f, change, zone, "
                       "error")
    x, y, z, xd, yd, _ = field(lat, lon, when, height)
    hh = math.hypot(x, y)
    if key in ("d", "ddot", "zone", "error"):
        surface = hh if height is None or number_of(height, "height") == 0 else math.hypot(*field(lat, lon, when)[:2])
        if key == "zone":
            return zone(surface)
        if key == "error":
            return declination_error(surface)
        if surface < BLACKOUT_H:
            raise GeoError("valid", "In the blackout zone around a magnetic pole (H below 2000 nT): the declination "
                           "is unreliable, with errors of up to 180 degrees")
    if key == "d":
        return math.degrees(math.atan2(y, x))
    if key == "i":
        return math.degrees(math.atan2(z, hh))
    if key == "ddot":
        return math.degrees((x * yd - y * xd) / (hh * hh))
    return {"h": hh, "x": x, "y": y, "z": z, "f": math.sqrt(hh * hh + z * z)}[key]
