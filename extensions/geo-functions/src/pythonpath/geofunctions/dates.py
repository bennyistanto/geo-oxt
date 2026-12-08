"""Calc dates as Python dates, and ten-day periods (dekads).

Calc stores a date as days since 1899-12-30 (the default "null date" in Tools > Options > LibreOffice Calc >
Calculate), with the time of day as the fraction. An add-in cannot see that setting, so the default is assumed.
"""

import datetime as _dt
import math
import re

from geofunctions.coords import GeoError

EPOCH = _dt.date(1899, 12, 30)
_ISO = re.compile(r"\s*(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T](\d{1,2}):(\d{2})(?::(\d{2}(?:\.\d*)?))?)?\s*$")


def serial_of(value, name="date"):
    """A Calc date-time serial number (float) from a number or an ISO text such as 2026-12-08 or 2026-12-08 14:30."""
    if value is None or (isinstance(value, str) and not value.strip()):
        raise GeoError("empty", f"The {name} is empty")
    if isinstance(value, bool):
        raise GeoError("type", f"TRUE/FALSE is not a {name}")
    if isinstance(value, str):
        m = _ISO.match(value)
        if not m:
            raise GeoError("date", f"{value!r} is not a date: give a Calc date or yyyy-mm-dd")
        try:
            d = _dt.date(int(m[1]), int(m[2]), int(m[3]))
        except ValueError:
            raise GeoError("date", f"{value!r} is not a date") from None
        frac = (int(m[4] or 0) * 3600 + int(m[5] or 0) * 60 + float(m[6] or 0)) / 86400
        return (d - EPOCH).days + frac
    x = float(value)
    if not math.isfinite(x) or not 1 <= x < 2958466:  # 1899-12-31 .. 9999-12-31
        raise GeoError("date", f"{value!r} is not a date")
    return x


def date_of(value, name="date"):
    """(datetime.date, fraction of the day) from a Calc date or an ISO text."""
    x = serial_of(value, name)
    day = math.floor(x)
    return EPOCH + _dt.timedelta(days=day), x - day


def day_of_year(value):
    """1 to 365 (366 in leap years)."""
    return date_of(value)[0].timetuple().tm_yday


def dekad(value, of=None):
    """The ten-day period of a date: days 1-10, 11-20 and 21 to the end of the month. 1 to 36 in the year, or 1 to 3
    in the month when of is "month"."""
    d = date_of(value)[0]
    k = min((d.day - 1) // 10, 2) + 1
    which = "year" if of is None or (isinstance(of, str) and not of.strip()) else str(of).strip().lower()
    if which in ("year", "tahun", "y"):
        return 3 * (d.month - 1) + k
    if which in ("month", "bulan", "m"):
        return k
    raise GeoError("of", f"{of!r} is not year or month")
