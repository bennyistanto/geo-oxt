# geo-functions

<img src="assets/logo-256.png" alt="Geo Functions logo: a spreadsheet grid wrapped round the globe, with a great-circle route in amber" width="112" align="right">

Calc functions for places on the Earth: read and write coordinates, distances, directions and areas on the WGS84
ellipsoid, grid-cell areas, UTM, Web Mercator and any Transverse Mercator grid, Earth-centred coordinates; points
along and across tracks, the nearest and the centre of a set of points, bounding boxes; web map tiles, geohash, WKT
and GeoJSON; magnetic declination by the World Magnetic Model; the sun's times, position and radiation; humidity, pressure and wind;
reference evapotranspiration by FAO-56; drought and climate indices and trends; runoff, channels, flood frequency
and model scores. Made for use anywhere in the world; the two functions that rest on one region's data say so in their
help and in the table at the end, and refuse input outside their source's range.

- **Version 2026.12.** All 72 functions below work in Calc (LibreOffice 26.8.3.1, Windows 11). Older versions and
  other systems have not been tried.
- Offline only. The one dependency, [GeographicLib](https://geographiclib.sourceforge.io/) 2.0 for Python
  (Charles Karney, MIT licence), is bundled in `src/pythonpath/geographiclib/` with its `LICENSE`. The World
  Magnetic Model's coefficient file `WMM.COF` is bundled unchanged; NOAA says "The WMM source code is in the public
  domain and not licensed or under copyright."

| Function | Returns |
|---|---|
| `GEO_PARSE(text; [which])` | Decimal degrees from a coordinate written as text |
| `GEO_FORMAT(value; which; [style]; [decimals]; [letters])` | Text such as `6°12'30.0"S` from decimal degrees |
| `GEO_CHECK(lat; lon)` | `ok`, or the first problem with a latitude and longitude |
| `GEO_DIST(lat1; lon1; lat2; lon2; [method])` | Metres between two points |
| `GEO_BEARING(lat1; lon1; lat2; lon2; [arrival])` | Degrees from true north, 0 to 360 |
| `GEO_DEST(lat; lon; azimuth; distance; [part])` | The point reached: latitude and longitude |
| `GEO_AREA(lats; lons)` | m² of a polygon |
| `GEO_LENGTH(lats; lons; [cumulative])` | Metres along a track, total or running |
| `GEO_IN_POLY(lat; lon; lats; lons)` | 1 inside a polygon, 0 outside |
| `GEO_CELL_AREA(lat; dlat; [dlon])` | m² of a latitude/longitude grid cell |
| `GEO_DEG_LEN(lat; [axis])` | Metres in one degree of latitude or longitude |
| `GEO_UTM(lat; lon; [part]; [zone])` | UTM zone, hemisphere, easting, northing |
| `GEO_FROM_UTM(zone; hemisphere; easting; northing; [part])` | Latitude and longitude |
| `GEO_WEBMERC(lat; lon; [part])` | Web Mercator x, y in metres (EPSG:3857) |
| `GEO_FROM_WEBMERC(x; y; [part])` | Latitude and longitude |
| `GEO_TM(lat; lon; lon0; [k0]; [easting0]; [northing0]; [lat0]; [part])` | Easting, northing on any Transverse Mercator grid |
| `GEO_FROM_TM(easting; northing; lon0; [k0]; [easting0]; [northing0]; [lat0]; [part])` | Latitude and longitude |
| `GEO_ECEF(lat; lon; [height]; [part])`, `GEO_FROM_ECEF(x; y; z; [part])` | Earth-centred X, Y, Z in metres, and back |
| `GEO_ALONG(lat1; lon1; lat2; lon2; [fraction]; [part])` | The point a fraction of the way along a geodesic |
| `GEO_XTRACK(lat; lon; lat1; lon1; lat2; lon2; [segment])` | Metres from a point to a line, + right, - left |
| `GEO_NEAREST(lat; lon; lats; lons; [part])` | Position of the nearest of a set of points, and its distance |
| `GEO_CENTROID(lats; lons; [weights]; [part])` | Centre of a set of points |
| `GEO_IN_BBOX(lat; lon; south; west; north; east)` | 1 inside a latitude/longitude box, 0 outside |
| `GEO_TILE(lat; lon; zoom; [part])`, `GEO_FROM_TILE(x; y; zoom; [part])` | Web map tile x, y, and its corner |
| `GEO_GEOHASH(lat; lon; [length])`, `GEO_FROM_GEOHASH(geohash; [part])` | Geohash of a point, and its centre |
| `GEO_WKT(lats; lons; [type]; [decimals])`, `GEO_GEOJSON(...)` | WKT or GeoJSON of a point, points, line or polygon |
| `GEO_MAGDEC(lat; lon; date; [height]; [element])` | Magnetic declination (WMM2025), another element of the field, the zone or the error |
| `SUN_RISE(lat; lon; date; [tz]; [angle])`, `SUN_SET(...)` | Time of sunrise, sunset or twilight |
| `SUN_NOON(lon; date; [tz])` | Time of solar noon |
| `SUN_ELEV(lat; lon; datetime; [tz]; [refraction])` | Sun's elevation, degrees |
| `SUN_AZIMUTH(lat; lon; datetime; [tz])` | Sun's direction, degrees from north |
| `SUN_DAYLENGTH(lat; date)` | Daylight hours N (FAO-56) |
| `SUN_RA(lat; date)`, `SUN_RSO(lat; date; [elevation])` | Extraterrestrial and clear-sky radiation, MJ m-2 day-1 |
| `SUN_RS(lat; date; sunshine; [as]; [bs])` | Solar radiation from sunshine hours (Angstrom) |
| `CAL_DEKAD(date; [of])` | Ten-day period, 1 to 36 (or 1 to 3 in the month) |
| `MET_ES(t)`, `MET_EA(t; rh)`, `MET_VPD(t; rh)` | Saturation and actual vapour pressure, deficit, kPa |
| `MET_DEWPOINT(t; rh)`, `MET_RH(t; td)` | Dew point °C, relative humidity % |
| `MET_PRESSURE(elevation)`, `MET_PSYCHRO(pressure)` | Air pressure kPa, psychrometric constant |
| `MET_WIND2M(speed; height)` | Wind at 2 m from another height |
| `MET_WIND_UV(speed; direction; [part])`, `MET_WIND_SD(u; v; [part])` | Wind components and back |
| `MET_WIND_MEAN(directions; [speeds]; [part])` | Vector mean direction, speed, steadiness |
| `CLIM_ET0(tmin; tmax; lat; elevation; date; [rhmin]; [rhmax]; [u2]; [rs]; [krs])` | FAO Penman-Monteith ET0, mm/day |
| `CLIM_ET0_HS(tmin; tmax; lat; date)` | Hargreaves ET0, mm/day |
| `CLIM_SPI(precip; scale; [dates]; [from]; [to]; [per_year])` | Standardized Precipitation Index of each month |
| `CLIM_SPI_CLASS(index; [lang])` | Class of an SPI or SPEI value: extremely wet to extremely dry |
| `CLIM_ANOM(values; [dates]; [from]; [to]; [how]; [per_year])` | Anomaly from the monthly mean of a base period |
| `CLIM_SEN(values; [times]; [part])` | Theil-Sen slope and intercept |
| `CLIM_MK(values; [part])` | Mann-Kendall trend test: p, Z, S, tau |
| `CLIM_ETCCDI(precip; index; [threshold])` | ETCCDI precipitation index of daily data: Rx1day, Rx5day, SDII, R10mm, CDD... |
| `HYD_SCS(rain; cn; [ia])` | Direct runoff, mm, by the curve number method (regional: USA) |
| `HYD_RATIONAL(c; intensity; area)` | Peak discharge, m³/s, by the rational method |
| `HYD_TC(length; slope; [method]; [retardance])` | Time of concentration, minutes, Kirpich or Kerby (regional: USA) |
| `HYD_IDF(duration; b; [d]; [e])` | Rainfall intensity from IDF coefficients |
| `HYD_MANNING(n; area; perimeter; slope; [part])` | Velocity and discharge of uniform flow |
| `HYD_SECTION(shape; width; depth; [side]; [part])` | Area, wetted perimeter, hydraulic radius, top width |
| `HYD_PLOTPOS(values; [method]; [part])` | Plotting positions: probability, exceedance, return period |
| `HYD_GUMBEL(values; period; [method])`, `HYD_LP3(values; period; [skew])` | Value of a return period, Gumbel or log-Pearson III |
| `HYD_NSE(observed; simulated)`, `HYD_KGE(...)`, `HYD_PBIAS(...)` | Nash-Sutcliffe, Kling-Gupta, percent bias |

Latitudes and longitudes can be numbers in decimal degrees (south and west negative) or any text `GEO_PARSE`
reads. Lengths are in metres and areas in m². Dates are Calc dates (or texts such as `2026-12-08`); Calc's default
date origin (1899-12-30) is assumed, since an add-in cannot read that setting.

Not planned for now: arbitrary EPSG transforms (they need pyproj and its database) and geocoding.

## Install

1. Download `geo-functions-2026.12.oxt` from the [release](https://github.com/bennyistanto/geo-oxt/releases/tag/geo-functions-2026.12), or build it (see Files).
2. In LibreOffice, choose **Tools > Extensions**, press **Add**, choose the file, and restart LibreOffice.
3. The functions are in **Insert > Function**, category Add-In. Type `=GEO_DIST(-6.2;106.8;-8.65;115.22)` in a
   cell to try one: 968,105 m, Jakarta to Denpasar.

## In pictures

Six places typed in different ways, read by `GEO_PARSE`, with distance and bearing from Jakarta, UTM zone, sunrise
on 21 December 2026, magnetic declination and geohash. The formula bar shows `GEO_DIST`:

![Calc sheet: six cities with their parsed coordinates, distance and bearing from Jakarta, UTM zone, sunrise, magnetic declination and geohash](examples/screenshots/places.png)

`CLIM_SPI` and `CLIM_SPI_CLASS` over 35 years of monthly rainfall (1991 to 2025), entered once as array formulas,
with 1991-2020 as the base period. The rainfall is synthetic, made for the picture with a dry spell from 2012 to
2014:

![Calc sheet: monthly rainfall with SPI-3 and its class, and a column chart of SPI-3 from 2008 to 2017](examples/screenshots/drought.png)

Insert > Function on a `GEO_MAGDEC` formula, with its arguments and help:

<img src="examples/screenshots/function_wizard.png" alt="The Function Wizard showing GEO_MAGDEC with its arguments lat, lon, date and height" width="440">

## GEO_PARSE(text; [which])

Reads one coordinate written as text and returns decimal degrees. A number is returned unchanged.

| Written as | Result |
|---|---|
| `6°12'30"S`, `6° 12' 30" S`, `S 6°12'30"` | -6.208333 |
| `6º12′30″S`, `6°12'30''S` (other degree, minute and second marks) | -6.208333 |
| `6:12:30 S`, `6 12 30 S`, `-6 12 30` | -6.208333 |
| `6 12.5 S`, `6°12.5'S` (degrees and decimal minutes) | -6.208333 |
| `6,2083 LS`, `6.2083S`, `S6.2083`, `6.2 selatan` | -6.2083 |
| `106°49' BT`, `106 49 E`, `106.8 Timur` | 106.816667, 106.816667, 106.8 |

- Hemispheres: N, S, E, W, the words North, South, East, West, and the Indonesian LU, LS, BT, BB
  (lintang utara/selatan, bujur timur/barat) and Utara, Selatan, Timur, Barat. Any letter case.
- A comma between digits is a decimal comma.
- Whole numbers separated by spaces are degrees, minutes and seconds: `6 12` is 6°12', not a pair.
- A cell holding a pair, such as `-6.2, 106.8`, needs `which`: "lat" or "lon" (also latitude, longitude,
  y, x, lintang, bujur). Hemisphere letters decide which is which; without letters the order is
  latitude, then longitude.
- Not read, so the user sees an error instead of a wrong number: minutes or seconds of 60 or more,
  decimals before the last number, a minus sign together with S or W, a latitude letter beyond 90 or a
  longitude letter beyond 180, and six whole numbers in a row (`6 12 30 106 49 0`: put `;` between them).

## GEO_CHECK(lat; lon)

Returns the first problem found, as a fixed English word so that formulas can test it
(`=IF(GEO_CHECK(A2;B2)="ok";...)`). Texts are read as by `GEO_PARSE`.

| Result | Meaning |
|---|---|
| `ok` | No problem found |
| `empty` | One of the two is missing |
| `unreadable` | Text that cannot be read, a pair in one cell, or a letter on the wrong axis (6 E as a latitude) |
| `zero` | One or both are exactly 0: a placeholder for "no position", or an empty cell (see below) |
| `swapped` | Latitude beyond 90 that fits as a longitude while the longitude fits as a latitude; or letters that say both are on the other axis |
| `lat range` | Latitude beyond -90 to 90 |
| `lon 0-360` | Longitude between 180 and 360: written 0 to 360, subtract 360 |
| `lon range` | Longitude beyond -180 to 180 |
| `same` | Latitude equals longitude, as when one column was pasted twice |

`GEO_CHECK` cannot see a pair that is swapped when both values are below 90. That needs a country to
test against, which is a possible later addition.

## GEO_FORMAT(value; which; [style]; [decimals]; [letters])

The reverse of `GEO_PARSE`: what it writes, `GEO_PARSE` reads back.

| Formula | Result |
|---|---|
| `GEO_FORMAT(-6.208333;"lat")` | `6°12'30.0"S` |
| `GEO_FORMAT(-6.208333;"lat";"dm")` | `6°12.500'S` |
| `GEO_FORMAT(-6.208333;"lat";"d";3)` | `6.208°S` |
| `GEO_FORMAT(106.8;"lon";"dm";2;"id")` | `106°48.00'BT` |

- `which` ("lat" or "lon") picks the letters. `style` is `dms` (the default), `dm` or `d`; `decimals` is on the last
  number (1, 3 and 5 by default); `letters` is `en` (N S E W) or `id` (LU LS BT BB).
- It rounds once, on the last number, so 59.99" never shows as 60.0": `-0.99999999` is `1°0'0.0"W`.

## Distances and directions

`GEO_DIST`, `GEO_BEARING`, `GEO_DEST`, `GEO_AREA` and `GEO_LENGTH` follow geodesics, the shortest paths on the WGS84
ellipsoid (the ellipsoid of GPS), with GeographicLib's algorithms (Karney 2013, *Algorithms for geodesics*,
[doi:10.1007/s00190-012-0578-z](https://doi.org/10.1007/s00190-012-0578-z)). They agree with PROJ 9.5.1 (through
pyproj 3.7.2) to 1 µm in distance and 1e-8° in direction over 300 random pairs, nearly antipodal ones included
(`tests/test_geodesy.py`).

- `GEO_DIST(...;"sphere")` uses the haversine formula on a sphere of radius 6371008.8 m (the mean radius
  (2a+b)/3) instead. Over 200000 random pairs it differs from the ellipsoid by at most 0.56%, the largest for short
  north-south lines near the equator. It is there to match other software, not for accuracy.
- `GEO_BEARING` gives the direction at the start; with `arrival` TRUE, the direction of travel on arrival. pyproj's
  `Geod.inv` returns the back azimuth at the second point instead, which is 180° away.
- `GEO_AREA` and `GEO_LENGTH` read the ranges row by row and skip rows where both cells are empty. The polygon
  closes by itself, can go either way round, and its area is always positive. Its sides are geodesics.
- `GEO_LENGTH(...;TRUE())` as an array formula over the size of `lats` gives the distance travelled up to each point.
- `GEO_IN_POLY` is different: its sides are straight on a latitude/longitude grid,
  and the polygon must not cross the 180° meridian. A point exactly on a side can go either way. It returns 1 or 0
  rather than TRUE or FALSE because Calc does not take a boolean result from an add-in (measured: a single cell read
  0 and an array read 1 for every cell); `IF` and filters treat 1 and 0 as TRUE and FALSE.

## Grid cells

- `GEO_CELL_AREA(lat; dlat; [dlon])` is the exact area of a cell bounded by two parallels and two meridians, from the
  ellipsoid's authalic formula, for weighting gridded data (rainfall, temperature) by area. It matches a numerical
  integral to 1e-10, and the whole ellipsoid (`GEO_CELL_AREA(0;180;360)`) is 510 065 621.7 km². A cell is not a
  geodesic polygon: its top and bottom follow parallels, so `GEO_AREA` of its corners differs slightly.
- `GEO_DEG_LEN(lat; [axis])` is the length of one degree from the ellipsoid's radii of curvature: 110 574.3 m of
  latitude and 111 319.5 m of longitude at the equator.

## UTM and Web Mercator

- `GEO_UTM` uses Krüger's series to sixth order (Karney 2011, *Transverse Mercator with an accuracy of a few
  nanometers*, [doi:10.1007/s00190-011-0445-3](https://doi.org/10.1007/s00190-011-0445-3)). Over 500 random points it
  agrees with PROJ's EPSG:326xx/327xx to 1 µm, and returns to the same point to 1e-10°. Forced 9° from the central
  meridian it is still within 1 mm.
- UTM covers 80°S to 84°N; beyond that the result is an error (the poles use UPS, not included). The zone follows the
  standard, with the exceptions for south-west Norway (32V) and Svalbard (31X to 37X). `zone` forces another.
- `GEO_FROM_UTM` takes the zone number and the hemisphere apart: N or S (also north/south, utara/selatan, LU/LS). A
  text such as `49S` is refused, because S is also an MGRS latitude band north of the equator.
- `GEO_WEBMERC` is the Web Mercator of online maps: a sphere of radius 6378137 m. It agrees with PROJ's EPSG:3857 to
  1 µm. It is for drawing, not measuring: its scale grows as 1/cos(latitude), twice true size at 60°.

## Other grids and Earth-centred coordinates

- `GEO_TM` is the same Krüger series as `GEO_UTM`, with every parameter given: central meridian, scale factor, false
  easting and northing, latitude of origin. With UTM's parameters it gives `GEO_UTM`'s easting and northing (checked
  in Calc). Over 2,000 points on four grids it agrees with PROJ's `tmerc` to 1.1e-8 m up to 60° from the central
  meridian, and returns to the same point to 5e-11° (`tools/measure_places.py`; `tests/test_places.py`
  checks 1e-6 m). Beyond 60° it is not computed.
- National grids such as TM-3 often sit on another datum. `GEO_TM` works on WGS84 only, like every function here:
  shift the coordinates to WGS84 first.
- `GEO_ECEF` and `GEO_FROM_ECEF` agree with PROJ (EPSG:4979 to EPSG:4978) to 1e-9 m over 2,000 points from -500 to
  9,000 m; the way back returns the height to 3e-9 m. `height` is above the ellipsoid, not above sea level.

## Tracks and sets of points

- `GEO_ALONG` uses GeographicLib's geodesic lines; it lands within 7e-9 m of pyproj's point over 2,000 pairs.
- `GEO_XTRACK` finds the foot of the perpendicular on the geodesic by iteration. Against the nearest of 20,001
  pyproj points along each segment it agrees within the sampling error. The sign follows the direction from point 1
  to point 2: positive to the right, negative to the left. With `segment` TRUE (the default) a point past an end is
  measured to that end.
- `GEO_CENTROID` averages Earth-centred positions, so points either side of 180° have their centre at 180°, not 0°.
  Points spread evenly round the Earth have no centre and give an error.
- `GEO_IN_BBOX` reads a box whose west edge is greater than its east edge as crossing 180°, as GeoJSON bounding boxes
  do ([RFC 7946 section 5.2](https://www.rfc-editor.org/rfc/rfc7946#section-5.2)).

## Tiles, geohash, WKT and GeoJSON

- `GEO_TILE` numbers tiles as the
  [OpenStreetMap wiki](https://wiki.openstreetmap.org/wiki/Slippy_map_tilenames) does, and gives its worked example
  (the Hachiko statue, zoom 18: x 232798, y 103246). Beyond 85.0511° north or south, where the tiles end, it gives
  #NUM!. `GEO_FROM_TILE` gives a tile's north-west corner; add 0.5 to x and y for the centre.
- `GEO_GEOHASH` and `GEO_FROM_GEOHASH` reproduce the examples of PostGIS
  [ST_GeoHash](https://postgis.net/docs/ST_GeoHash.html) and
  [ST_Box2dFromGeoHash](https://postgis.net/docs/ST_Box2dFromGeoHash.html). A geohash of digits only becomes a
  number in a cell; format the cell as text to keep a leading 0.
- `GEO_WKT` writes longitude before latitude, as x before y in OGC 06-103r4 (Simple Feature Access 1.2.1, section
  7.2). `GEO_GEOJSON` follows [RFC 7946](https://www.rfc-editor.org/rfc/rfc7946): longitude first (3.1.1), a
  polygon ring closed and counterclockwise (3.1.6), and 6 decimals by default, about 10 cm (11.2). Both close a
  polygon and turn it counterclockwise; the tests read every shape back with shapely.

## Magnetic declination

- `GEO_MAGDEC` evaluates the [World Magnetic Model](https://www.ncei.noaa.gov/products/world-magnetic-model)
  WMM2025 of NOAA NCEI and the British Geological Survey: degree 12, from `WMM.COF` as NOAA ships it in
  [WMM2025COF.zip](https://www.ncei.noaa.gov/products/world-magnetic-model/wmm-coefficients) (downloaded
  2026-12-08; `tests/test_magnetic.py` checks its sha256). Declination is positive east: true bearing = compass
  bearing + declination.
- NOAA gives the model's dates as 2025.0 to 2030.0, and says it expires on 31 December 2029. Dates outside give
  #NUM!. When WMM2030 is released, replacing `src/pythonpath/geofunctions/WMM.COF` with its file is enough: the epoch,
  the years and the coefficients are read from it.
- Against the 100 test values in the same zip (heights 0 to 98 km, 2025.0 to 2029.5), Y and the yearly changes
  agree to 1e-6 nT, the 6 decimals of the file, and Z to 3e-6 nT. X, and so H and F, differ by up to 7.2e-4 nT, a relative 3e-8 not
  explained here: the derivative of the Legendre functions agrees with finite differences to 1e-9, and NOAA's own X,
  Y, H and F agree with each other to 1e-6. The declinations agree to the 2 decimals the file gives.
- `element` gives the other parts of the field: inclination, H, X, Y, Z, F in nT, or `change`, the yearly change of
  the declination. A date can be a Calc date or a decimal year such as `2026.5`.
- The limits come from the
  [WMM2025 technical report](https://doi.org/10.25923/prbc-s316) (Chulliat et al. 2025):
  - Heights from 1 km below the WGS84 ellipsoid to at least 850 km above it (section 3). Outside, #NUM!.
  - Blackout zones around the magnetic poles, where H on the ellipsoid is below 2000 nT, and caution zones where it
    is below 6000 nT (section 1.8). The report says declination values there are inaccurate, and quotes NGA's
    warning of errors of up to 180°. In a blackout zone the declination and its change give #NUM!; the field itself
    (H, Z, F...) is still given. `element` `"zone"` returns `ok`, `caution` or `blackout`.
  - `"error"` is the report's declination uncertainty, sqrt(0.26² + (5417/H)²) degrees with H in nT (equation 43):
    0.29° where H is largest, and growing towards the poles.
  - The zone and the error use H on the ellipsoid below the point, as the report defines the zones.
- The model is the Earth's main field only. Local rocks, steel and magnetic storms are not in it.

## The sun

- `SUN_RISE`, `SUN_SET`, `SUN_NOON`, `SUN_ELEV` and `SUN_AZIMUTH` follow the NOAA Solar Calculator, which is based on
  Meeus, *Astronomical Algorithms* ([NOAA's notes](https://gml.noaa.gov/grad/solcalc/calcdetails.html): rise and set
  within a minute between 72°S and 72°N, within 10 minutes beyond). Rise and set are refined by evaluating the sun at
  the event itself rather than at noon. Against the US Naval Observatory's published times for six places from 34°S to
  70°N (rise, set, transit and civil twilight, 30 times), the largest difference is 0.55 minutes, within USNO's own
  rounding to the minute (`tests/test_weather.py`).
- Times are a time of day in the zone `tz` (hours east of UTC; left out, UTC). Format the cell as a time to read it.
  Daylight saving is not known to the function: give the summer offset in summer.
- `angle` is the sun's elevation at the event: -0.833 by default (the top edge on the horizon, with refraction), -6 for
  civil twilight, -12 nautical, -18 astronomical. When the sun does not reach that angle (midnight sun, polar night),
  the result is an error.
- `SUN_DAYLENGTH`, `SUN_RA`, `SUN_RSO` and `SUN_RS` are FAO-56's (Allen et al. 1998,
  [chapter 3](https://www.fao.org/4/x0490e/x0490e07.htm)), equations 34, 21, 37 and 35, for use with ET0. FAO's day
  length has no refraction, so it is a few minutes shorter than sunset minus sunrise.

## Calendar

- `CAL_DEKAD` numbers ten-day periods: days 1-10, 11-20 and 21 to the end of the month, 36 in a year. The last one is
  8 to 11 days long. In Indonesian these are *dasarian*.

## Humidity, pressure and wind

- Humidity follows FAO-56: e°(T) = 0.6108 exp(17.27 T / (T + 237.3)) kPa (eq. 11) and RH = 100 ea / e°(T).
  `MET_DEWPOINT` is eq. 11 solved for the temperature, so `MET_RH(t; MET_DEWPOINT(t; rh))` gives back rh exactly.
  Temperatures are limited to -100 to 100 °C. The formula is FAO-56's, over water, chosen so that these functions
  match `CLIM_ET0`.
- `MET_PRESSURE` is FAO-56 eq. 7 (a standard atmosphere at 20 °C), `MET_PSYCHRO` eq. 8, `MET_WIND2M` eq. 47 (a log
  profile over short grass).
- Wind direction is where the wind blows from, degrees clockwise from true north, as reported in meteorology: a north
  wind is 0° and its v component is negative. `MET_WIND_MEAN` averages the vectors: an `AVERAGE` of 350° and 10° gives
  180°, `MET_WIND_MEAN` gives 0°. Without speeds every wind counts as 1, and the speed is the mean resultant length
  (1 when all agree, near 0 when they cancel). Steadiness is the vector mean speed over the mean speed.

## Evapotranspiration

- `CLIM_ET0` is the FAO Penman-Monteith reference evapotranspiration for a day (FAO-56
  [chapter 4](https://www.fao.org/4/x0490e/x0490e08.htm), eq. 6), with the soil heat flux taken as 0 as FAO-56 does for
  days. It reproduces FAO-56's worked examples: example 18 (Uccle, 6 July) 3.88 mm/day, as printed; example 20 (Lyon,
  July, temperatures only) 4.56, with every printed intermediate value within its rounding.
- Missing data are estimated as FAO-56 chapter 3 advises: without humidity, the dew point is taken as Tmin (eq. 48);
  with RHmax alone, eq. 18; without wind, 2 m/s; without radiation, eq. 50 from the temperature range with krs 0.16
  inland or 0.19 on the coast. A daily mean RH given as both rhmin and rhmax gives eq. 19. Wind below 0.5 m/s counts as
  0.5, as FAO-56 advises.
- **An empty cell counts as missing** for rhmin, rhmax, u2 and rs: Calc passes it as 0, and 0 is not a real daily
  value of any of them. A real calm day (0 m/s) is therefore computed as 2 m/s; give 0.5 for it instead.
- `CLIM_ET0_HS` is Hargreaves (eq. 52). FAO-56 notes it tends to underpredict in strong wind (above 3 m/s) and
  overpredict in humid air, and prefers `CLIM_ET0` with estimated data. On example 20 it gives 5.0 mm/day, as printed.
- Daily only. Monthly ET0 needs the monthly soil heat flux (FAO-56 eqs. 43 and 44) and is not included.

## Drought and climate indices

- `CLIM_SPI` fits a gamma distribution to the totals of each calendar month (or dekad, with `per_year` 36) over the
  base period, counts zero totals apart, and turns each total into a standard normal value: the steps of WMO-No. 1090
  (2012) as given in Ontario MNRF's
  [SPI user guide](https://www.publicdocs.mnr.gov.on.ca/mirb/Standardized%20Precipitation%20Index%20-%20User%20Guide.pdf)
  (2016). The gamma shape is Thom's approximation. The choices follow
  [precip-index](https://github.com/bennyistanto/precip-index): at least 4 non-zero totals a month, SPI kept within
  -3.09 and 3.09. On 60 years of synthetic months, scales 1 to 24, it agrees with precip-index's `compute_spi_1d` to
  3e-13, with empty values in the same places (`tests/test_indices.py`, run when precip-index sits next to this
  repository).
- **Use a base period of at least 30 years**, such as 1991-2020, given with `from` and `to`. 1991-2020 is also
  precip-index's default calibration period. The guide asks for at least 20 to 30 years of monthly data, 50 to 60 being
  optimal. `CLIM_SPI` does not enforce a length: a shorter base still gives an index, fitted on fewer totals per month.
- Enter `CLIM_SPI` and `CLIM_ANOM` as array formulas over a range of the same size as the data. The months must be
  consecutive, oldest first; an empty cell is a missing month, and every window that holds it is left empty.
- `CLIM_SPI_CLASS` uses the seven classes of the guide's table 1 (2.0 and above extremely wet, -0.99 to 0.99 near
  normal, -2.0 and below extremely dry). The Indonesian class names are this extension's translation, not BMKG
  wording.
- `CLIM_ETCCDI` computes one index over the days given (one year, or one month for Rx1day and Rx5day), with the
  [ETCCDI definitions](https://etccdi.pacificclimate.org/list_27_indices.shtml): wet day 1 mm or more. Missing days
  are skipped and break a run; no rule on how many missing days make a year unusable is applied. The
  percentile indices (R95p, R99p) need a base-period percentile and are not included.

## Trends

- `CLIM_MK` is the Mann-Kendall test with the tie correction and the continuity correction, two-sided, by the normal
  approximation, as given by Gilbert (1987) in PNNL's
  [Visual Sample Plan help](https://vsp.pnnl.gov/help/vsample/Design_Trend_Mann_Kendall.htm). For 10 values or fewer
  Gilbert uses exact tables instead, so p is approximate there. There is no correction for serial correlation.
  Checked against `scipy.stats.kendalltau`: the same tau-b, and the same variance of S.
- `CLIM_SEN` is the median of all pairwise slopes, and the intercept median(y) - slope x median(t)
  ([VSP help](https://vsp.pnnl.gov/help/vsample/Nonparametric_Estimate_of_Trend.htm), after Conover). It equals
  `scipy.stats.theilslopes(method="separate")`: slope to 1e-12, intercept to 1e-9. Give years as the times for a
  slope per year.

## Runoff and channels

- `HYD_SCS` is the curve number method of the USDA NRCS
  [National Engineering Handbook](https://directives.nrcs.usda.gov/) part 630, chapter 10 (July 2004), in mm. It
  reproduces the chapter's examples 10-1, 10-2 and 10-4 within 0.005 inch (largest difference: 0.6542 against the
  printed 0.65). The `ia` ratio can be changed, but NRCS warns that curve numbers made with 0.2 do not hold for another
  ratio.
- `HYD_RATIONAL`, `HYD_IDF` and `HYD_TC` follow the TxDOT
  [Hydraulic Design Manual](https://www.txdot.gov/manuals/des/hyd/chapter-4--hydrology.html), chapter 4: Q = C i A /
  360 with i in mm/h and A in hectares (eq. 4-20), i = b / (t + d)^e (eq. 4-21), Kerby (eq. 4-14) and Kirpich
  (eq. 4-15) in SI. `HYD_TC` reproduces the manual's worked example: 24.6 and 32.0 minutes against "about 25" and
  "about 32". It returns #NUM! outside TxDOT's ranges (see Regional methods).
- `HYD_MANNING` is Manning's equation with z = 1 for metric units (TxDOT chapter 6, eqs. 6-2 and 6-3).
  `HYD_SECTION` gives the geometry of rectangle, trapezoid, triangle and partly full circle sections, to feed it.

## Flood frequency

- `HYD_PLOTPOS` gives (i - a) / (n + 1 - 2a) for rank i from the smallest, with a = 0 (Weibull), 0.375 (Blom), 0.4
  (Cunnane), 0.44 (Gringorten) or 0.5 (Hazen), as `scipy.stats.mstats.plotting_positions` does (equal to 1e-12).
- `HYD_GUMBEL` fits by moments (sample standard deviation) or by maximum likelihood; the latter matches
  `scipy.stats.gumbel_r.fit` to 1e-4 (relative).
- `HYD_LP3` fits log-Pearson type III by the moments of the base-10 logarithms, with the bias-corrected skew or a skew
  given. Its frequency factor matches `scipy.stats.pearson3` to 1e-9 for skews tested from -3 to 4 (1e-8 for skews
under 0.05 in size, 1e-6 under 0.001, where a Wilson-Hilferty approximation is used). It is not the US
  Bulletin 17C procedure (no expected moments algorithm, low-outlier test or skew weighting), whose text could not be
  read when this batch was built. **Leave `skew` out for the station skew**: an empty cell arrives as 0 and is used
  as a skew of 0.

## Model scores

- `HYD_NSE` and `HYD_PBIAS` follow [Moriasi et al. (2007)](https://swat.tamu.edu/media/1312/moriasimodeleval.pdf),
  eqs. 1 and 2: PBIAS is positive when the model underestimates. `HYD_KGE` is Gupta et al. (2009) as written in
  [Knoben et al. (2019)](https://hess.copernicus.org/articles/23/4323/2019/); a constant simulation at the observed
  mean scores 1 - sqrt(2), about -0.41, as Knoben et al. note. Pairs with an empty cell are skipped.

## Statistics without numpy

LibreOffice's Python has no numpy or scipy, so the incomplete gamma function, its inverse and the Pearson III
quantile are written out in `stats.py`. Against scipy the incomplete gamma agrees to 1e-11 (relative) for the shapes
tested from 0.05 to 400, and to 1e-9 at 40 000, where cancellation costs digits (`tests/test_stats.py`).

## Not included yet

Heat index (NWS, Rothfusz), wet-bulb temperature (Stull 2011) and the Magnus constants of Alduchov and Eskridge (1996)
are planned, but their primary sources could not be read when this batch was built. They wait until each formula,
its constants and its valid range can be checked against the source.

## Several results

`GEO_DEST`, `GEO_UTM`, `GEO_FROM_UTM`, `GEO_WEBMERC`, `GEO_FROM_WEBMERC`, `GEO_TM`, `GEO_FROM_TM`, `GEO_ECEF`,
`GEO_FROM_ECEF`, `GEO_ALONG`, `GEO_NEAREST`, `GEO_CENTROID`, `GEO_TILE`, `GEO_FROM_TILE`, `GEO_FROM_GEOHASH`,
`MET_WIND_UV`, `MET_WIND_SD`, `MET_WIND_MEAN`, `CLIM_SEN`, `CLIM_MK`, `HYD_MANNING`, `HYD_SECTION` and `HYD_PLOTPOS`
have more than one result.

- With `part` they return one of them: `GEO_UTM(A2;B2;"easting")`. Parts are named (`lat`/`lon`, `x`/`y`, `zone`,
  `hemisphere`, `easting`, `northing`, `height`, `position`, `distance`, `u`/`v`, `speed`, `direction`, `steadiness`, `slope`, `intercept`, `p`,
  `z`, `s`, `tau`, `velocity`, `discharge`, `area`, `perimeter`, `radius`, `top`, `exceedance`, `period`) or numbered
  from 1.
- Without `part`, enter the formula as an array formula (Ctrl+Shift+Enter) over a row: `GEO_UTM(A2;B2)` over 4 cells
  gives zone, hemisphere, easting and northing. Over a column of points, each point gets its row. As a normal formula
  only the first result shows.

## In Calc

- All functions are in Insert > Function under Add-In, with help in English and Bahasa Indonesia. Calc
  picks the help language from its own interface language, so the Indonesian help shows only when
  LibreOffice runs in Indonesian (its language pack installed).
- Arguments can be cells, texts or numbers typed in the formula, or results of other formulas.
- **An empty cell arrives as 0.** Calc passes a single empty cell to an add-in as 0, so `GEO_PARSE` gives 0
  and `GEO_CHECK` reports `zero`. Inside a range an empty cell stays empty and `GEO_CHECK` reports `empty`.
  The same holds for every function: `GEO_DIST(A2;B2;C2;D2)` with C2 empty measures to latitude 0. Check the data
  with `GEO_CHECK` first, or wrap the formula in `IF(COUNT(A2:D2)=4;...)`.
- An unreadable text gives Err:502 (invalid argument). A number outside the range a regional method's source
  gives returns #NUM! instead (see Regional methods).
- Ranges work as array formulas: `GEO_PARSE(A2:A100)` gives one value per cell, and a cell that cannot be
  read gives #NUM! in its own place only. Functions of several points take ranges of the same size, or a range and
  single values: `GEO_DIST(A2:A100;B2:B100;-6.2;106.8)` measures every point to one place.
- The names stored in spreadsheets are those of `idl/XGeoFunctions.idl` (`geooxt.XGeoFunctions`, `geoParse`,
  `geoDist`, ...). Renaming any of them breaks saved files.

## Regional methods

Every other function works anywhere. These two rest on one region's data; their help starts with "Regional method
(USA):", and they return #NUM! outside the range their source gives.

| Function | Where it comes from | What to check | #NUM! when |
|---|---|---|---|
| `HYD_SCS` | USDA NRCS curve numbers, tabulated for US soils and land covers | Curve numbers for local soils and covers; NRCS: a new Ia ratio needs new curve numbers | CN not above 0 and at most 100, negative rain |
| `HYD_TC` | Kirpich and Kerby equations as used by the Texas DOT for Texas watersheds (Kerby-Kirpich, Roussel et al. 2005) | Catchments of 0.65 to 390 km², which the function cannot check | Kirpich channel shorter than 1,244 m or longer than 80,467 m; main-channel slope above 0.02; Kerby overland flow beyond 1,200 ft (366 m); a retardance N not in TxDOT's table |

`HYD_TC` follows TxDOT's ranges for the Kerby-Kirpich method:
[main channels of 1 to 50 miles and slopes of 0.002 to 0.02](https://www.txdot.gov/manuals/des/hyd/chapter-4--hydrology/section-11--time-of-concentration.html).
The 1-mile minimum is for the whole main channel, divide to outlet; the Kirpich length is that channel less any
overland part (TxDOT's own example takes 500 ft off a 5,280 ft channel). The overland part is at most 1,200 ft, so a
Kirpich length under 1 mile - 1,200 ft = 1,244 m cannot belong to a long enough channel and gives #NUM!. Between
1,244 m and 1 mile the function cannot tell, and computes. Below a slope of 0.002 TxDOT says the adjusted slope
S + 0.0005 (Cleveland et al. 2012) should be used, so the function uses it; from 0.002 to 0.003 TxDOT leaves it to
judgement, so the slope is used as given. TxDOT says the retardance N should not be interpolated, so only its six
table values are accepted.

## Files

| Path | What it is |
|---|---|
| `idl/XGeoFunctions.idl` | The functions Calc sees. Compiled to `src/GeoFunctions.rdb` |
| `src/component.py` | The add-in: turns cells into Python values and back, gives Calc names and help |
| `src/pythonpath/geofunctions/coords.py` | Parse, format and check coordinates |
| `src/pythonpath/geofunctions/geodesy.py` | Geodesics, areas, grid cells, UTM and Web Mercator |
| `src/pythonpath/geofunctions/places.py` | Any Transverse Mercator grid, ECEF, along and across tracks, nearest, centroid, boxes |
| `src/pythonpath/geofunctions/formats.py` | Web map tiles, geohash, WKT, GeoJSON |
| `src/pythonpath/geofunctions/dates.py`, `sun.py` | Calc dates, dekads; sun times, position and FAO-56 radiation |
| `src/pythonpath/geofunctions/meteo.py`, `climate.py` | Humidity, pressure, wind; FAO-56 ET0 |
| `src/pythonpath/geofunctions/indices.py` | SPI, SPI classes, anomalies, ETCCDI precipitation indices |
| `src/pythonpath/geofunctions/stats.py` | Gamma and normal functions, Mann-Kendall, Theil-Sen, plotting positions, Gumbel, LP3, NSE, KGE, PBIAS |
| `src/pythonpath/geofunctions/hydro.py` | Curve number, rational method, time of concentration, IDF, Manning, sections |
| `src/pythonpath/geofunctions/magnetic.py`, `WMM.COF` | The World Magnetic Model and NOAA's WMM2025 coefficients |
| `tests/data/WMM2025_TestValues.txt` | NOAA's test values for WMM2025, unchanged from the same zip |
| `src/pythonpath/geographiclib/` | GeographicLib 2.0, bundled unchanged with its MIT licence |
| `src/pythonpath/geofunctions/i18n.py`, `translations/` | Help texts in English and Bahasa Indonesia, same format as Location Maps |
| `tools/build_logo.py`, `assets/` | The logo (SVG, and PNG at 512, 256, 128 and 64 px), for the Extensions site and this README. Needs matplotlib and shapely |
| `tools/screenshots.py`, `tools/hidden_desktop.py`, `examples/screenshots/` | Makes the pictures above with the built extension in a real LibreOffice on an invisible desktop. Windows only; English only (no Indonesian language pack here) |
| `tools/build_oxt.py` | Compiles the IDL when it changed (needs the LibreOffice SDK) and writes `dist/geo-functions-VERSION.oxt` |
| `tools/measure_places.py` | Measures `GEO_TM`, `GEO_ECEF` and `GEO_ALONG` against PROJ: the figures quoted above |
| `tests/test_*.py` | Tests without LibreOffice: `python -m pytest tests` from this folder, 339 pass. The geodesy tests need pyproj; the batch C tests numpy and scipy; batch D shapely |
| `tests/calc_check.py` | Installs the built oxt into a private, headless LibreOffice and checks 181 formulas, array formulas and the function list |

Build and check:

```
python tools/build_oxt.py
"C:/Program Files/LibreOffice/program/python.exe" tests/calc_check.py
```

## Next steps

1. Heat index, wet-bulb and the Magnus option once their sources are checked (see Not included yet).
2. `GEO_MGRS` needs the NGA specification read first. Replace `WMM.COF` when WMM2030 is released; WMM2025 expires on 31 December 2029.
3. Bulletin 17C for `HYD_LP3`, SCS lag and NRCS travel times for `HYD_TC`, and SPEI, once their sources can be read.
