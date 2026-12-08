"""What LibreOffice loads: the Calc add-in that provides the GEO_, SUN_, CAL_, MET_, CLIM_ and HYD_ functions.

The maths is in the geofunctions package; this file only turns cell values into Python values and back, and gives
Calc the function names and help texts in its language.
"""
import math

import uno
import unohelper
from com.sun.star.lang import IllegalArgumentException, Locale, XLocalizable, XServiceInfo, XServiceName
from com.sun.star.sheet import XAddIn
from geooxt import XGeoFunctions

from geofunctions import climate, coords, dates, formats, geodesy, hydro, i18n, indices, magnetic, meteo, places, \
    stats, sun

SERVICE = "geooxt.GeoFunctions"
ADDIN = "com.sun.star.sheet.AddIn"

# programmatic name (the method in XGeoFunctions.idl) -> (name shown in Calc, translation key, argument keys)
FUNCTIONS = {
    "geoParse": ("GEO_PARSE", "parse", ("text", "which")),
    "geoCheck": ("GEO_CHECK", "check", ("lat", "lon")),
    "geoFormat": ("GEO_FORMAT", "format", ("value", "which", "style", "decimals", "letters")),
    "geoDist": ("GEO_DIST", "dist", ("lat1", "lon1", "lat2", "lon2", "method")),
    "geoBearing": ("GEO_BEARING", "bearing", ("lat1", "lon1", "lat2", "lon2", "arrival")),
    "geoDest": ("GEO_DEST", "dest", ("lat", "lon", "azimuth", "distance", "part")),
    "geoArea": ("GEO_AREA", "area", ("lats", "lons")),
    "geoLength": ("GEO_LENGTH", "length", ("lats", "lons", "cumulative")),
    "geoInPoly": ("GEO_IN_POLY", "inpoly", ("lat", "lon", "lats", "lons")),
    "geoCellArea": ("GEO_CELL_AREA", "cellarea", ("lat", "dlat", "dlon")),
    "geoDegLen": ("GEO_DEG_LEN", "deglen", ("lat", "axis")),
    "geoUtm": ("GEO_UTM", "utm", ("lat", "lon", "part", "zone")),
    "geoFromUtm": ("GEO_FROM_UTM", "fromutm", ("zone", "hemisphere", "easting", "northing", "part")),
    "geoWebmerc": ("GEO_WEBMERC", "webmerc", ("lat", "lon", "part")),
    "geoFromWebmerc": ("GEO_FROM_WEBMERC", "fromwebmerc", ("x", "y", "part")),
    "sunRise": ("SUN_RISE", "sunrise", ("lat", "lon", "date", "tz", "angle")),
    "sunSet": ("SUN_SET", "sunset", ("lat", "lon", "date", "tz", "angle")),
    "sunNoon": ("SUN_NOON", "sunnoon", ("lon", "date", "tz")),
    "sunElev": ("SUN_ELEV", "sunelev", ("lat", "lon", "datetime", "tz", "refraction")),
    "sunAzimuth": ("SUN_AZIMUTH", "sunazimuth", ("lat", "lon", "datetime", "tz")),
    "sunDaylength": ("SUN_DAYLENGTH", "daylength", ("lat", "date")),
    "sunRa": ("SUN_RA", "ra", ("lat", "date")),
    "sunRso": ("SUN_RSO", "rso", ("lat", "date", "elevation")),
    "sunRs": ("SUN_RS", "rs", ("lat", "date", "sunshine", "as", "bs")),
    "calDekad": ("CAL_DEKAD", "dekad", ("date", "of")),
    "metEs": ("MET_ES", "es", ("t",)),
    "metEa": ("MET_EA", "ea", ("t", "rh")),
    "metVpd": ("MET_VPD", "vpd", ("t", "rh")),
    "metDewpoint": ("MET_DEWPOINT", "dewpoint", ("t", "rh")),
    "metRh": ("MET_RH", "rh", ("t", "td")),
    "metPressure": ("MET_PRESSURE", "pressure", ("elevation",)),
    "metPsychro": ("MET_PSYCHRO", "psychro", ("pressure",)),
    "metWind2m": ("MET_WIND2M", "wind2m", ("speed", "height")),
    "metWindUv": ("MET_WIND_UV", "winduv", ("speed", "direction", "part")),
    "metWindSd": ("MET_WIND_SD", "windsd", ("u", "v", "part")),
    "metWindMean": ("MET_WIND_MEAN", "windmean", ("directions", "speeds", "part")),
    "climEt0": ("CLIM_ET0", "et0", ("tmin", "tmax", "lat", "elevation", "date", "rhmin", "rhmax", "u2", "rs", "krs")),
    "climEt0Hs": ("CLIM_ET0_HS", "et0hs", ("tmin", "tmax", "lat", "date")),
    "climSpi": ("CLIM_SPI", "spi", ("precip", "scale", "dates", "from", "to", "peryear")),
    "climSpiClass": ("CLIM_SPI_CLASS", "spiclass", ("index", "lang")),
    "climAnom": ("CLIM_ANOM", "anom", ("values", "dates", "from", "to", "how", "peryear")),
    "climSen": ("CLIM_SEN", "sen", ("values", "times", "part")),
    "climMk": ("CLIM_MK", "mk", ("values", "part")),
    "climEtccdi": ("CLIM_ETCCDI", "etccdi", ("precip", "index", "threshold")),
    "hydScs": ("HYD_SCS", "scs", ("rain", "cn", "ia")),
    "hydRational": ("HYD_RATIONAL", "rational", ("c", "intensity", "area")),
    "hydTc": ("HYD_TC", "tc", ("length", "slope", "method", "retardance")),
    "hydIdf": ("HYD_IDF", "idf", ("duration", "b", "d", "e")),
    "hydManning": ("HYD_MANNING", "manning", ("n", "area", "perimeter", "slope", "part")),
    "hydSection": ("HYD_SECTION", "section", ("shape", "width", "depth", "side", "part")),
    "hydPlotpos": ("HYD_PLOTPOS", "plotpos", ("values", "method", "part")),
    "hydGumbel": ("HYD_GUMBEL", "gumbel", ("values", "period", "method")),
    "hydLp3": ("HYD_LP3", "lp3", ("values", "period", "skew")),
    "hydNse": ("HYD_NSE", "nse", ("observed", "simulated")),
    "hydKge": ("HYD_KGE", "kge", ("observed", "simulated")),
    "hydPbias": ("HYD_PBIAS", "pbias", ("observed", "simulated")),
    "geoTm": ("GEO_TM", "tm", ("lat", "lon", "lon0", "k0", "easting0", "northing0", "lat0", "part")),
    "geoFromTm": ("GEO_FROM_TM", "fromtm", ("easting", "northing", "lon0", "k0", "easting0", "northing0", "lat0",
                                            "part")),
    "geoEcef": ("GEO_ECEF", "ecef", ("lat", "lon", "height", "part")),
    "geoFromEcef": ("GEO_FROM_ECEF", "fromecef", ("x", "y", "z", "part")),
    "geoAlong": ("GEO_ALONG", "along", ("lat1", "lon1", "lat2", "lon2", "fraction", "part")),
    "geoXtrack": ("GEO_XTRACK", "xtrack", ("lat", "lon", "lat1", "lon1", "lat2", "lon2", "segment")),
    "geoNearest": ("GEO_NEAREST", "nearest", ("lat", "lon", "lats", "lons", "part")),
    "geoCentroid": ("GEO_CENTROID", "centroid", ("lats", "lons", "weights", "part")),
    "geoInBbox": ("GEO_IN_BBOX", "inbbox", ("lat", "lon", "south", "west", "north", "east")),
    "geoTile": ("GEO_TILE", "tile", ("lat", "lon", "zoom", "part")),
    "geoFromTile": ("GEO_FROM_TILE", "fromtile", ("x", "y", "zoom", "part")),
    "geoGeohash": ("GEO_GEOHASH", "geohash", ("lat", "lon", "length")),
    "geoFromGeohash": ("GEO_FROM_GEOHASH", "fromgeohash", ("geohash", "part")),
    "geoWkt": ("GEO_WKT", "wkt", ("lats", "lons", "type", "decimals")),
    "geoGeojson": ("GEO_GEOJSON", "geojson", ("lats", "lons", "type", "decimals")),
    "geoMagdec": ("GEO_MAGDEC", "magdec", ("lat", "lon", "date", "height", "element")),
}

# The parts of a function that has several results, by the names a user may type (also 1, 2, ...)
_LATLON = {"lat": 0, "latitude": 0, "lintang": 0, "y": 0, "lon": 1, "lng": 1, "long": 1, "longitude": 1, "bujur": 1, "x": 1}
_XY = {"x": 0, "easting": 0, "e": 0, "y": 1, "northing": 1, "n": 1}
_UV = {"u": 0, "v": 1}
_SD = {"speed": 0, "kecepatan": 0, "direction": 1, "dir": 1, "arah": 1}
_MEAN = {"direction": 0, "dir": 0, "arah": 0, "speed": 1, "kecepatan": 1, "steadiness": 2, "kestabilan": 2}
_UTM = {"zone": 0, "zona": 0, "hemisphere": 1, "hemi": 1, "belahan": 1, "easting": 2, "e": 2, "x": 2,
        "northing": 3, "n": 3, "y": 3}
_SEN = {"slope": 0, "kemiringan": 0, "intercept": 1, "intersep": 1}
_MK = {"p": 0, "z": 1, "s": 2, "tau": 3}
_MANNING = {"velocity": 0, "v": 0, "kecepatan": 0, "discharge": 1, "q": 1, "debit": 1}
_SECTION = {"area": 0, "luas": 0, "a": 0, "perimeter": 1, "keliling": 1, "p": 1, "radius": 2, "jari": 2, "r": 2,
            "top": 3, "width": 3, "lebar": 3, "t": 3}
_PLOTPOS = {"p": 0, "probability": 0, "peluang": 0, "exceedance": 1, "pelampauan": 1, "period": 2, "kala": 2,
            "t": 2}
_XYZ = {"x": 0, "y": 1, "z": 2}
_LATLONH = {"lat": 0, "latitude": 0, "lintang": 0, "lon": 1, "lng": 1, "long": 1, "longitude": 1, "bujur": 1,
            "height": 2, "h": 2, "tinggi": 2}
_NEAR = {"position": 0, "index": 0, "posisi": 0, "distance": 1, "dist": 1, "jarak": 1}
CATEGORY = "Add-In"


def _grid(value):
    """Rows of cell values. Coordinates always come as rows (see the IDL); an optional argument may be one value."""
    return value if isinstance(value, tuple) else ((value,),)


def _cell(value):
    """A cell value as coords expects it: None for an empty cell, else the number or text."""
    if value is None or (isinstance(value, str) and value == ""):
        return None
    return value


class _Bad:
    """A cell whose result is an error. code "valid": outside the range of the method's source, shown as #NUM!."""

    def __init__(self, message, code=None):
        self.message = message
        self.code = code


def _safe(fn):
    """fn, returning _Bad instead of raising for input it cannot use."""
    def call(*args):
        try:
            return fn(*args)
        except (coords.GeoError, TypeError, ValueError, OverflowError, ZeroDivisionError) as e:
            return _Bad(str(e), getattr(e, "code", None))
    return call


def _opt(value):
    """An option: None when left out or when its cell is empty (Calc passes an empty cell to an any argument as 0)."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if isinstance(value, float) and value == 0:
        return None
    return value


def _flat(value):
    """The cells of a range in reading order, as coords expects them (None for empty)."""
    return [_cell(x) for row in _grid(value) for x in row]


def _part(part, names, n):
    """The index of the part asked for (by name, or 1 to n), or None for all of them."""
    if part is None or (isinstance(part, str) and not part.strip()):
        return None
    if isinstance(part, str):
        key = part.strip().lower()
        if key in names:
            return names[key]
        try:
            part = float(key)
        except ValueError:
            raise IllegalArgumentException(f"{part!r} is not one of: {', '.join(sorted(names))}", None, 0) from None
    if part != int(part) or not 1 <= part <= n:
        raise IllegalArgumentException(f"The part must be 1 to {n}", None, 0)
    return int(part) - 1


def _elementwise(fn, *values, parts=None, part=None):
    """fn on each cell of ranges of the same size. A single cell gives a single result, raising on error;
    a range gives a range, with an error only in the cells that failed.

    With parts ({name: index}), fn returns several values. One of them is kept when part names it; otherwise a single
    cell gives a row of all of them, and a column of cells a block with one column per part."""
    grids = [_grid(v) for v in values]
    shapes = {(len(g), len(g[0]) if g else 0) for g in grids if len(g) != 1 or len(g[0]) != 1}
    if len(shapes) > 1:
        raise IllegalArgumentException("The ranges have different sizes", None, 0)
    rows, cols = shapes.pop() if shapes else (1, 1)
    pick = None
    if parts is not None:
        n = max(parts.values()) + 1
        pick = _part(part, parts, n)
        if pick is None and cols != 1:
            raise IllegalArgumentException("Give a part, or a single column of cells", None, 0)

    def at(g, r, c):
        return _cell(g[0][0] if len(g) == 1 and len(g[0]) == 1 else g[r][c])  # one cell goes with every cell of a range

    out = [[fn(*(at(g, r, c) for g in grids)) for c in range(cols)] for r in range(rows)]
    if parts is not None:
        if pick is not None:
            out = [[x if isinstance(x, _Bad) else x[pick] for x in row] for row in out]
        else:
            if rows == 1 and isinstance(out[0][0], _Bad):
                raise IllegalArgumentException(out[0][0].message, None, 0)
            out = [list(row[0]) if not isinstance(row[0], _Bad) else [row[0]] * n for row in out]
            return _block(out)
    if rows == cols == 1:
        if isinstance(out[0][0], _Bad):
            if out[0][0].code == "valid":
                return math.nan  # #NUM!: a valid number outside the method's range
            raise IllegalArgumentException(out[0][0].message, None, 0)
        return out[0][0]
    return _block(out)


def _block(out):
    """Rows of results as Calc takes them. Calc shows NaN as an error in that cell, and None as empty.
    A bare tuple would reach Calc as sequence<any>, which it rejects."""
    def one(x):
        return math.nan if isinstance(x, _Bad) else "" if x is None else x
    return uno.Any("[][]any", tuple(tuple(one(x) for x in row) for row in out))


def _whole(fn, *args):
    """fn on whole ranges (a polygon, a track): one error for the formula when it fails."""
    try:
        return fn(*args)
    except (coords.GeoError, TypeError, ValueError, OverflowError, ZeroDivisionError) as e:
        raise IllegalArgumentException(str(e), None, 0) from None


def _shape(value):
    g = _grid(value)
    return len(g), len(g[0]) if g else 0


def _like(value, results, names=None, part=None):
    """Results of a whole range (one per cell, in reading order) laid out in the shape of that range. With names,
    each result has several parts: part keeps one, else a column of cells gives a block with one column per part."""
    rows, cols = _shape(value)
    if names is not None:
        n = max(names.values()) + 1
        pick = _part(part, names, n)
        if pick is None:
            if cols != 1:
                raise IllegalArgumentException("Give a part, or a single column of cells", None, 0)
            return _block([list(r) if r is not None else [None] * n for r in results])
        results = [None if r is None else r[pick] for r in results]
    return _block([results[r * cols:(r + 1) * cols] for r in range(rows)])


def _row(result, names, part):
    """One of several results, or all of them in a row."""
    pick = _part(part, names, len(result))
    return result[pick] if pick is not None else _block([list(result)])


def _range_or_none(value):
    """An optional range argument: its cells, or None when left out."""
    return None if _opt(value) is None else _flat(value)


class GeoFunctions(unohelper.Base, XGeoFunctions, XAddIn, XServiceName, XServiceInfo, XLocalizable):
    def __init__(self, ctx, *args):
        self.ctx = ctx
        self.locale = Locale("en", "US", "")

    # The functions ---------------------------------------------------------------------------------------------------

    def geoParse(self, text, which):
        return _elementwise(_safe(lambda t, w: coords.parse(t if t is not None else "", w)), text, which)

    def geoCheck(self, lat, lon):
        return _elementwise(coords.check, lat, lon)

    def geoFormat(self, value, which, style, decimals, letters):
        fn = _safe(lambda v, w, s, d, l: coords.format_coord(v, w, s, d, l))
        return _elementwise(fn, value, which, _opt(style), decimals, _opt(letters))

    def geoDist(self, lat1, lon1, lat2, lon2, method):
        return _elementwise(_safe(geodesy.distance), lat1, lon1, lat2, lon2, _opt(method))

    def geoBearing(self, lat1, lon1, lat2, lon2, arrival):
        return _elementwise(_safe(geodesy.bearing), lat1, lon1, lat2, lon2, arrival)

    def geoDest(self, lat, lon, azimuth, distance, part):
        return _elementwise(_safe(geodesy.destination), lat, lon, azimuth, distance, parts=_LATLON, part=_opt(part))

    def geoArea(self, lats, lons):
        return _whole(geodesy.area, _flat(lats), _flat(lons))

    def geoLength(self, lats, lons, cumulative):
        if not geodesy._truthy(cumulative):
            return _whole(geodesy.length, _flat(lats), _flat(lons))
        run = iter(_whole(geodesy.length, _flat(lats), _flat(lons), True))
        return _block([[next(run) for _ in row] for row in _grid(lats)])

    def geoInPoly(self, lat, lon, lats, lons):
        pts = _whole(geodesy.ring, _flat(lats), _flat(lons))
        # 1/0, not True/False: Calc does not take a boolean as an add-in result (a cell read 0, an array 1)
        return _elementwise(_safe(lambda y, x: 1.0 if geodesy.in_polygon(y, x, pts) else 0.0), lat, lon)

    def geoCellArea(self, lat, dlat, dlon):
        return _elementwise(_safe(geodesy.cell_area), lat, dlat, _opt(dlon))

    def geoDegLen(self, lat, axis):
        return _elementwise(_safe(geodesy.degree_length), lat, _opt(axis))

    def geoUtm(self, lat, lon, part, zone):
        return _elementwise(_safe(geodesy.utm), lat, lon, _opt(zone), parts=_UTM, part=_opt(part))

    def geoFromUtm(self, zone, hemisphere, easting, northing, part):
        return _elementwise(_safe(geodesy.from_utm), zone, hemisphere, easting, northing, parts=_LATLON, part=_opt(part))

    def geoWebmerc(self, lat, lon, part):
        return _elementwise(_safe(geodesy.webmerc), lat, lon, parts=_XY, part=_opt(part))

    def geoFromWebmerc(self, x, y, part):
        return _elementwise(_safe(geodesy.from_webmerc), x, y, parts=_LATLON, part=_opt(part))

    # Batch B: sun, calendar, weather, evapotranspiration ------------------------------------------------------------

    def sunRise(self, lat, lon, date, tz, angle):
        return _elementwise(_safe(sun.sunrise), lat, lon, date, tz, angle)

    def sunSet(self, lat, lon, date, tz, angle):
        return _elementwise(_safe(sun.sunset), lat, lon, date, tz, angle)

    def sunNoon(self, lon, date, tz):
        return _elementwise(_safe(sun.noon), lon, date, tz)

    def sunElev(self, lat, lon, datetime, tz, refraction):
        return _elementwise(_safe(sun.elevation), lat, lon, datetime, tz, refraction)

    def sunAzimuth(self, lat, lon, datetime, tz):
        return _elementwise(_safe(sun.azimuth), lat, lon, datetime, tz)

    def sunDaylength(self, lat, date):
        return _elementwise(_safe(sun.daylength), lat, date)

    def sunRa(self, lat, date):
        return _elementwise(_safe(sun.ra), lat, date)

    def sunRso(self, lat, date, elevation):
        return _elementwise(_safe(sun.rso), lat, date, elevation)

    def sunRs(self, lat, date, sunshine, coefA, coefB):
        return _elementwise(_safe(sun.rs), lat, date, sunshine, _opt(coefA), _opt(coefB))

    def calDekad(self, date, of):
        return _elementwise(_safe(dates.dekad), date, _opt(of))

    def metEs(self, t):
        return _elementwise(_safe(meteo.es), t)

    def metEa(self, t, rh):
        return _elementwise(_safe(meteo.ea), t, rh)

    def metVpd(self, t, rh):
        return _elementwise(_safe(meteo.vpd), t, rh)

    def metDewpoint(self, t, rh):
        return _elementwise(_safe(meteo.dewpoint), t, rh)

    def metRh(self, t, td):
        return _elementwise(_safe(meteo.rh), t, td)

    def metPressure(self, elevation):
        return _elementwise(_safe(meteo.pressure), elevation)

    def metPsychro(self, pressure):
        return _elementwise(_safe(meteo.psychro), pressure)

    def metWind2m(self, speed, height):
        return _elementwise(_safe(meteo.wind2m), speed, height)

    def metWindUv(self, speed, direction, part):
        return _elementwise(_safe(meteo.wind_uv), speed, direction, parts=_UV, part=_opt(part))

    def metWindSd(self, u, v, part):
        return _elementwise(_safe(meteo.wind_sd), u, v, parts=_SD, part=_opt(part))

    def metWindMean(self, directions, speeds, part):
        pick = _part(_opt(part), _MEAN, 3)
        dirs = _flat(directions)
        result = _whole(meteo.wind_mean, dirs, None if _opt(speeds) is None else _flat(speeds))
        return result[pick] if pick is not None else _block([list(result)])

    def climEt0(self, tmin, tmax, lat, elevation, date, rhmin, rhmax, u2, rs, krs):
        return _elementwise(_safe(climate.et0), tmin, tmax, lat, elevation, date, rhmin, rhmax, u2, rs, krs)

    def climEt0Hs(self, tmin, tmax, lat, date):
        return _elementwise(_safe(climate.et0_hargreaves), tmin, tmax, lat, date)

    # Batch C: climate indices, trends, hydrology, frequency analysis, model scores -------------------------------

    def climSpi(self, precip, scale, dates, baseFrom, baseTo, perYear):
        out = _whole(indices.spi, _flat(precip), scale, _range_or_none(dates), _opt(baseFrom), _opt(baseTo),
                     _opt(perYear))
        return _like(precip, out)

    def climSpiClass(self, index, lang):
        default = "id" if (self.locale.Language or "").lower() == "id" else "en"
        lang = _opt(lang) or default
        return _elementwise(_safe(lambda x: indices.spi_class(x, lang)), index)

    def climAnom(self, values, dates, baseFrom, baseTo, how, perYear):
        out = _whole(indices.anomaly, _flat(values), _range_or_none(dates), _opt(baseFrom), _opt(baseTo), _opt(how),
                     _opt(perYear))
        return _like(values, out)

    def climSen(self, values, times, part):
        return _row(_whole(stats.sen_slope, _flat(values), _range_or_none(times)), _SEN, _opt(part))

    def climMk(self, values, part):
        return _row(_whole(stats.mann_kendall, _flat(values)), _MK, _opt(part))

    def climEtccdi(self, precip, index, threshold):
        return _whole(indices.etccdi, _flat(precip), index, _opt(threshold))

    def hydScs(self, rain, cn, ia):
        return _elementwise(_safe(hydro.scs_runoff), rain, cn, _opt(ia))

    def hydRational(self, c, intensity, area):
        return _elementwise(_safe(hydro.rational), c, intensity, area)

    def hydTc(self, length, slope, method, retardance):
        return _elementwise(_safe(hydro.tc), length, slope, _opt(method), _opt(retardance))

    def hydIdf(self, duration, b, d, e):
        return _elementwise(_safe(hydro.idf), duration, b, _opt(d), _opt(e))

    def hydManning(self, n, area, perimeter, slope, part):
        return _elementwise(_safe(hydro.manning), n, area, perimeter, slope, parts=_MANNING, part=_opt(part))

    def hydSection(self, shape, width, depth, side, part):
        return _elementwise(_safe(hydro.section), shape, width, depth, _opt(side), parts=_SECTION, part=_opt(part))

    def hydPlotpos(self, values, method, part):
        return _like(values, _whole(stats.plotting_positions, _flat(values), _opt(method)), _PLOTPOS, _opt(part))

    def hydGumbel(self, values, period, method):
        fit = _whole(stats.gumbel_params, _flat(values), _opt(method))
        return _elementwise(_safe(lambda t: stats.gumbel_at(fit, t)), period)

    def hydLp3(self, values, period, skew):
        fit = _whole(stats.lp3_params, _flat(values), None if skew is None or skew == "" else skew)
        return _elementwise(_safe(lambda t: stats.lp3_at(fit, t)), period)

    def hydNse(self, observed, simulated):
        return _whole(stats.nse, _flat(observed), _flat(simulated))

    def hydKge(self, observed, simulated):
        return _whole(stats.kge, _flat(observed), _flat(simulated))

    def hydPbias(self, observed, simulated):
        return _whole(stats.pbias, _flat(observed), _flat(simulated))

    # Batch D: map grids, Earth-centred coordinates, tracks, sets of points, tiles, geohash, WKT and GeoJSON ----------

    def geoTm(self, lat, lon, lon0, k0, easting0, northing0, lat0, part):
        return _elementwise(_safe(places.tm), lat, lon, lon0, _opt(k0), _opt(easting0), _opt(northing0), _opt(lat0),
                            parts=_XY, part=_opt(part))

    def geoFromTm(self, easting, northing, lon0, k0, easting0, northing0, lat0, part):
        return _elementwise(_safe(places.from_tm), easting, northing, lon0, _opt(k0), _opt(easting0), _opt(northing0),
                            _opt(lat0), parts=_LATLON, part=_opt(part))

    def geoEcef(self, lat, lon, height, part):
        return _elementwise(_safe(places.ecef), lat, lon, _opt(height), parts=_XYZ, part=_opt(part))

    def geoFromEcef(self, x, y, z, part):
        return _elementwise(_safe(places.from_ecef), x, y, z, parts=_LATLONH, part=_opt(part))

    def geoAlong(self, lat1, lon1, lat2, lon2, fraction, part):
        # fraction passed as given: 0 (the start point) is a real fraction, so only a left-out argument means 0.5
        return _elementwise(_safe(places.along), lat1, lon1, lat2, lon2, fraction, parts=_LATLON, part=_opt(part))

    def geoXtrack(self, lat, lon, lat1, lon1, lat2, lon2, segment):
        # segment passed as given: FALSE (0) must stay FALSE; left out it is TRUE
        return _elementwise(_safe(places.cross_track), lat, lon, lat1, lon1, lat2, lon2, segment)

    def geoNearest(self, lat, lon, lats, lons, part):
        pts = _whole(places.points, _flat(lats), _flat(lons))
        return _elementwise(_safe(lambda y, x: places.nearest(y, x, pts)), lat, lon, parts=_NEAR, part=_opt(part))

    def geoCentroid(self, lats, lons, weights, part):
        fit = _whole(places.centroid, _flat(lats), _flat(lons), _range_or_none(weights))
        return _row(fit, _LATLON, _opt(part))

    def geoInBbox(self, lat, lon, south, west, north, east):
        return _elementwise(_safe(lambda *a: 1.0 if places.in_bbox(*a) else 0.0), lat, lon, south, west, north, east)

    def geoTile(self, lat, lon, zoom, part):
        return _elementwise(_safe(formats.tile), lat, lon, zoom, parts=_XY, part=_opt(part))

    def geoFromTile(self, x, y, zoom, part):
        return _elementwise(_safe(formats.from_tile), x, y, zoom, parts=_LATLON, part=_opt(part))

    def geoGeohash(self, lat, lon, length):
        return _elementwise(_safe(formats.geohash), lat, lon, _opt(length))

    def geoFromGeohash(self, geohash, part):
        return _elementwise(_safe(formats.from_geohash), geohash, parts=_LATLON, part=_opt(part))

    def geoWkt(self, lats, lons, kind, decimals):
        return _whole(formats.wkt, _flat(lats), _flat(lons), _opt(kind), _cell(decimals))

    def geoGeojson(self, lats, lons, kind, decimals):
        return _whole(formats.geojson, _flat(lats), _flat(lons), _opt(kind), _cell(decimals))

    # The World Magnetic Model -----------------------------------------------------------------------------------------

    def geoMagdec(self, lat, lon, date, height, element):
        return _elementwise(_safe(magnetic.element), lat, lon, date, _opt(height), _opt(element))

    # XAddIn: names and help in Calc's language -------------------------------------------------------------------------

    def _text(self, key):
        return i18n.text(i18n.choose(self.locale.Language, self.locale.Country), key)

    def getProgrammaticFuntionName(self, display):  # sic: the UNO method is spelled this way
        return next((p for p, (d, _, _) in FUNCTIONS.items() if d.upper() == display.upper()), "")

    def getDisplayFunctionName(self, name):
        return FUNCTIONS[name][0] if name in FUNCTIONS else ""

    def getFunctionDescription(self, name):
        return self._text(f"{FUNCTIONS[name][1]}.description") if name in FUNCTIONS else ""

    def getDisplayArgumentName(self, name, i):
        if name not in FUNCTIONS or not 0 <= i < len(FUNCTIONS[name][2]):
            return ""
        return self._text(f"{FUNCTIONS[name][1]}.{FUNCTIONS[name][2][i]}")

    def getArgumentDescription(self, name, i):
        if name not in FUNCTIONS or not 0 <= i < len(FUNCTIONS[name][2]):
            return ""
        return self._text(f"{FUNCTIONS[name][1]}.{FUNCTIONS[name][2][i]}.description")

    def getProgrammaticCategoryName(self, name):
        return CATEGORY

    def getDisplayCategoryName(self, name):
        return CATEGORY

    # XLocalizable ----------------------------------------------------------------------------------------------------

    def setLocale(self, locale):
        self.locale = locale

    def getLocale(self):
        return self.locale

    # XServiceName, XServiceInfo --------------------------------------------------------------------------------------

    def getServiceName(self):
        return SERVICE

    def getImplementationName(self):
        return SERVICE

    def supportsService(self, name):
        return name in (SERVICE, ADDIN)

    def getSupportedServiceNames(self):
        return (SERVICE, ADDIN)


g_ImplementationHelper = unohelper.ImplementationHelper()
g_ImplementationHelper.addImplementation(GeoFunctions, SERVICE, (SERVICE, ADDIN))
