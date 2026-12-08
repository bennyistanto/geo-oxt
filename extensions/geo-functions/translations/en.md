# Geo Functions: English

language: en
name: English

This is the source file. Every other language is a copy of it with the texts translated.

How this file works:

- A line starting with `## ` is the name of a text. Never change it.
- The lines under it, up to the next `## `, are the text. Translate those.
- Lines starting with `>` are notes for translators. They are not shown anywhere.
- One text can have several lines; they are joined with spaces.

# The extension

## extension.name
> The name in Tools > Extensions. You may keep the English name.
Geo Functions

## extension.description
> Shown in Tools > Extensions under the name.
Calc functions for places on the Earth. Read and write coordinates (GEO_PARSE, GEO_FORMAT, GEO_CHECK); distances,
directions and areas on the WGS84 ellipsoid (GEO_DIST, GEO_BEARING, GEO_DEST, GEO_AREA, GEO_LENGTH, GEO_IN_POLY); grid
cells (GEO_CELL_AREA, GEO_DEG_LEN); UTM, Web Mercator, any Transverse Mercator grid and Earth-centred coordinates
(GEO_UTM, GEO_FROM_UTM, GEO_WEBMERC, GEO_FROM_WEBMERC, GEO_TM, GEO_FROM_TM, GEO_ECEF, GEO_FROM_ECEF); tracks and sets
of points (GEO_ALONG, GEO_XTRACK, GEO_NEAREST, GEO_CENTROID, GEO_IN_BBOX); web map tiles, geohash, WKT and GeoJSON
(GEO_TILE, GEO_FROM_TILE, GEO_GEOHASH, GEO_FROM_GEOHASH, GEO_WKT, GEO_GEOJSON); magnetic declination by the World
Magnetic Model (GEO_MAGDEC); the sun (SUN_RISE, SUN_SET, SUN_NOON, SUN_ELEV, SUN_AZIMUTH, SUN_DAYLENGTH, SUN_RA,
SUN_RSO, SUN_RS); ten-day periods (CAL_DEKAD); humidity, pressure and wind (MET_ functions); reference
evapotranspiration by FAO-56 (CLIM_ET0, CLIM_ET0_HS); drought and climate indices (CLIM_SPI, CLIM_SPI_CLASS,
CLIM_ANOM, CLIM_ETCCDI); trends (CLIM_SEN, CLIM_MK); runoff and channels (HYD_SCS, HYD_RATIONAL, HYD_TC, HYD_IDF,
HYD_MANNING, HYD_SECTION); flood frequency (HYD_PLOTPOS, HYD_GUMBEL, HYD_LP3); and model scores (HYD_NSE, HYD_KGE,
HYD_PBIAS). Made for use anywhere in the world; the few methods tied to one region say so in their help.

# GEO_PARSE

## parse.description
> The function's help in Insert > Function.
Reads a coordinate written as text, such as 6°12'30"S, S 6 12 30 or 6,2083 LS, and returns decimal degrees. South and
west are negative.

## parse.text
> The name of the first argument. One word, no spaces.
text

## parse.text.description
The coordinate as text. A number is returned unchanged.

## parse.which
> The name of the second argument. One word, no spaces.
which

## parse.which.description
Optional. "lat" or "lon": which one to return when the text holds a pair, such as -6.2, 106.8. Without hemisphere
letters, a pair is read as latitude first.

# GEO_CHECK

## check.description
> Keep the results (ok, empty, ...) in English: formulas compare against them.
Checks a latitude and longitude. Returns ok, or the first problem found: empty, unreadable, zero, swapped, lat range,
lon 0-360, lon range or same.

## check.lat
> The name of the first argument. One word, no spaces.
lat

## check.lat.description
The latitude, as a number or text.

## check.lon
> The name of the second argument. One word, no spaces.
lon

## check.lon.description
The longitude, as a number or text.

# GEO_FORMAT

## format.description
Writes decimal degrees as text with a hemisphere letter, such as 6°12'30.0"S. GEO_PARSE reads it back.

## format.value
> One word, no spaces, for every argument name below.
value

## format.value.description
The coordinate in decimal degrees (south and west negative), or a text GEO_PARSE reads.

## format.which
which

## format.which.description
"lat" or "lon": which letters to use, N/S or E/W.

## format.style
style

## format.style.description
Optional. "dms" (degrees, minutes, seconds; the default), "dm" (degrees and decimal minutes) or "d" (decimal degrees).

## format.decimals
decimals

## format.decimals.description
Optional. Decimals on the last number: 1 for dms, 3 for dm and 5 for d when left out.

## format.letters
letters

## format.letters.description
Optional. "en" for N S E W (the default), "id" for LU LS BT BB.

# GEO_DIST

## dist.description
Distance in metres between two points, along the shortest path on the WGS84 ellipsoid (the GPS ellipsoid), accurate to
well under a millimetre.

## dist.lat1
lat1

## dist.lat1.description
Latitude of the first point, in decimal degrees or as text.

## dist.lon1
lon1

## dist.lon1.description
Longitude of the first point.

## dist.lat2
lat2

## dist.lat2.description
Latitude of the second point.

## dist.lon2
lon2

## dist.lon2.description
Longitude of the second point.

## dist.method
method

## dist.method.description
Optional. "ellipsoid" (the default) or "sphere": the haversine formula on a sphere of radius 6371008.8 m, which can
differ from the ellipsoid by up to about 0.6%.

# GEO_BEARING

## bearing.description
Direction of the shortest path from the first point to the second, in degrees clockwise from true north (0 to 360).

## bearing.lat1
lat1

## bearing.lat1.description
Latitude of the first point.

## bearing.lon1
lon1

## bearing.lon1.description
Longitude of the first point.

## bearing.lat2
lat2

## bearing.lat2.description
Latitude of the second point.

## bearing.lon2
lon2

## bearing.lon2.description
Longitude of the second point.

## bearing.arrival
arrival

## bearing.arrival.description
Optional. TRUE for the direction of travel on arrival at the second point; FALSE or left out for the direction at the
start. They differ because the shortest path curves on a map.

# GEO_DEST

## dest.description
The point reached by going a distance from a start point in a given direction, along the shortest path. Returns
latitude and longitude in two cells (enter it as an array formula), or one of them with part.

## dest.lat
lat

## dest.lat.description
Latitude of the start point.

## dest.lon
lon

## dest.lon.description
Longitude of the start point.

## dest.azimuth
azimuth

## dest.azimuth.description
Direction at the start, in degrees clockwise from true north.

## dest.distance
distance

## dest.distance.description
Distance to go, in metres.

## dest.part
part

## dest.part.description
Optional. "lat" or "lon" for one of them; left out, both.

# GEO_AREA

## area.description
Area in square metres of the polygon through the points in order, on the WGS84 ellipsoid. The polygon closes by
itself. Divide by 10000 for hectares, by 1000000 for km².

## area.lats
lats

## area.lats.description
The latitudes of the corners, a range read row by row. Rows with both cells empty are skipped.

## area.lons
lons

## area.lons.description
The longitudes of the corners, a range of the same size.

# GEO_LENGTH

## length.description
Length in metres of the track through the points in order, along the shortest path between each point and the next.

## length.lats
lats

## length.lats.description
The latitudes of the points, a range read row by row. Rows with both cells empty are skipped.

## length.lons
lons

## length.lons.description
The longitudes of the points, a range of the same size.

## length.cumulative
cumulative

## length.cumulative.description
Optional. TRUE for the distance travelled up to each point, in a range the size of lats (enter it as an array
formula); FALSE or left out for the total.

# GEO_IN_POLY

## inpoly.description
1 (TRUE) when a point is inside a polygon, 0 (FALSE) when outside. The polygon's sides are straight lines on a latitude/longitude grid, and it must
not cross the 180° meridian. A point exactly on a side can go either way.

## inpoly.lat
lat

## inpoly.lat.description
Latitude of the point, or a range of them.

## inpoly.lon
lon

## inpoly.lon.description
Longitude of the point, or a range of them.

## inpoly.lats
lats

## inpoly.lats.description
The latitudes of the polygon's corners, in order.

## inpoly.lons
lons

## inpoly.lons.description
The longitudes of the polygon's corners, a range of the same size.

# GEO_CELL_AREA

## cellarea.description
Area in square metres of a grid cell bounded by two parallels and two meridians, exact on the WGS84 ellipsoid. For
weighting gridded data such as rainfall or temperature by area.

## cellarea.lat
lat

## cellarea.lat.description
Latitude of the cell's centre.

## cellarea.dlat
dlat

## cellarea.dlat.description
Height of the cell in degrees of latitude, such as 0.25.

## cellarea.dlon
dlon

## cellarea.dlon.description
Optional. Width of the cell in degrees of longitude; the same as dlat when left out.

# GEO_DEG_LEN

## deglen.description
Metres in one degree of latitude or longitude at a given latitude, on the WGS84 ellipsoid.

## deglen.lat
lat

## deglen.lat.description
The latitude.

## deglen.axis
axis

## deglen.axis.description
Optional. "lat" for a degree of latitude (north-south, the default) or "lon" for a degree of longitude (east-west).

# GEO_UTM

## utm.description
UTM coordinates of a point: zone, hemisphere (N or S), easting and northing in metres, on WGS84. Returns the four in a
row of cells (enter it as an array formula), or one of them with part. UTM covers latitudes 80°S to 84°N.

## utm.lat
lat

## utm.lat.description
Latitude of the point.

## utm.lon
lon

## utm.lon.description
Longitude of the point.

## utm.part
part

## utm.part.description
Optional. "zone", "hemisphere", "easting" or "northing"; left out, all four.

## utm.zone
zone

## utm.zone.description
Optional. A zone number from 1 to 60, to use instead of the point's own zone, such as for a site that crosses a zone
edge. Left out, the zone follows the standard, with the exceptions for Norway and Svalbard.

# GEO_FROM_UTM

## fromutm.description
Latitude and longitude of a UTM position on WGS84. Returns both in two cells (enter it as an array formula), or one of
them with part.

## fromutm.zone
zone

## fromutm.zone.description
The zone number, 1 to 60.

## fromutm.hemisphere
hemisphere

## fromutm.hemisphere.description
"N" or "S" (also north/south). Not an MGRS latitude band letter.

## fromutm.easting
easting

## fromutm.easting.description
Easting in metres.

## fromutm.northing
northing

## fromutm.northing.description
Northing in metres.

## fromutm.part
part

## fromutm.part.description
Optional. "lat" or "lon" for one of them; left out, both.

# GEO_WEBMERC

## webmerc.description
Web Mercator coordinates in metres (EPSG:3857), the projection of online maps and map tiles. Returns x and y in two
cells (enter it as an array formula), or one of them with part. Not for the poles.

## webmerc.lat
lat

## webmerc.lat.description
Latitude of the point.

## webmerc.lon
lon

## webmerc.lon.description
Longitude of the point.

## webmerc.part
part

## webmerc.part.description
Optional. "x" or "y" for one of them; left out, both.

# GEO_FROM_WEBMERC

## fromwebmerc.description
Latitude and longitude of a Web Mercator position (EPSG:3857). Returns both in two cells (enter it as an array
formula), or one of them with part.

## fromwebmerc.x
x

## fromwebmerc.x.description
x in metres, east of the 0° meridian.

## fromwebmerc.y
y

## fromwebmerc.y.description
y in metres, north of the equator.

## fromwebmerc.part
part

## fromwebmerc.part.description
Optional. "lat" or "lon" for one of them; left out, both.

# SUN_RISE

## sunrise.description
Time of sunrise on a date, as a time of day in the given time zone (NOAA Solar Calculator, after Meeus). An error when
the sun does not rise that day. Format the cell as a time (HH:MM) to read it.

## sunrise.lat
lat

## sunrise.lat.description
Latitude in decimal degrees (south negative), or as text.

## sunrise.lon
lon

## sunrise.lon.description
Longitude in decimal degrees (west negative), or as text.

## sunrise.date
date

## sunrise.date.description
The day, a Calc date (or a text yyyy-mm-dd).

## sunrise.tz
tz

## sunrise.tz.description
Optional. Time zone in hours east of UTC (Jakarta 7, London 0 or 1 in summer, New York -5). Left out: UTC.

## sunrise.angle
angle

## sunrise.angle.description
Optional. The sun's elevation at the event, degrees: -0.833 by default (the top of the sun on the horizon, with
refraction); -6 for civil twilight, -12 nautical, -18 astronomical.

# SUN_SET

## sunset.description
Time of sunset on a date, as a time of day in the given time zone (NOAA Solar Calculator, after Meeus). An error when
the sun does not set that day. Format the cell as a time (HH:MM) to read it.

## sunset.lat
lat

## sunset.lat.description
Latitude in decimal degrees (south negative), or as text.

## sunset.lon
lon

## sunset.lon.description
Longitude in decimal degrees (west negative), or as text.

## sunset.date
date

## sunset.date.description
The day, a Calc date (or a text yyyy-mm-dd).

## sunset.tz
tz

## sunset.tz.description
Optional. Time zone in hours east of UTC (Jakarta 7, London 0 or 1 in summer, New York -5). Left out: UTC.

## sunset.angle
angle

## sunset.angle.description
Optional. The sun's elevation at the event, degrees: -0.833 by default (the top of the sun on the horizon, with
refraction); -6 for civil twilight, -12 nautical, -18 astronomical.

# SUN_NOON

## sunnoon.description
Solar noon on a date: the time the sun is highest, in the given time zone (NOAA). Format the cell as a time (HH:MM) to
read it.

## sunnoon.lon
lon

## sunnoon.lon.description
Longitude in decimal degrees (west negative), or as text.

## sunnoon.date
date

## sunnoon.date.description
The day, a Calc date (or a text yyyy-mm-dd).

## sunnoon.tz
tz

## sunnoon.tz.description
Optional. Time zone in hours east of UTC (Jakarta 7, London 0 or 1 in summer, New York -5). Left out: UTC.

# SUN_ELEV

## sunelev.description
Elevation of the sun above the horizon, degrees, at a local date and time (NOAA). Negative below the horizon.

## sunelev.lat
lat

## sunelev.lat.description
Latitude in decimal degrees (south negative), or as text.

## sunelev.lon
lon

## sunelev.lon.description
Longitude in decimal degrees (west negative), or as text.

## sunelev.datetime
datetime

## sunelev.datetime.description
Local date and time, a Calc date with the time of day.

## sunelev.tz
tz

## sunelev.tz.description
Optional. Time zone in hours east of UTC (Jakarta 7, London 0 or 1 in summer, New York -5). Left out: UTC.

## sunelev.refraction
refraction

## sunelev.refraction.description
Optional. TRUE or left out: as seen, with atmospheric refraction; FALSE: geometric.

# SUN_AZIMUTH

## sunazimuth.description
Direction of the sun, degrees clockwise from true north, at a local date and time (NOAA).

## sunazimuth.lat
lat

## sunazimuth.lat.description
Latitude in decimal degrees (south negative), or as text.

## sunazimuth.lon
lon

## sunazimuth.lon.description
Longitude in decimal degrees (west negative), or as text.

## sunazimuth.datetime
datetime

## sunazimuth.datetime.description
Local date and time, a Calc date with the time of day.

## sunazimuth.tz
tz

## sunazimuth.tz.description
Optional. Time zone in hours east of UTC (Jakarta 7, London 0 or 1 in summer, New York -5). Left out: UTC.

# SUN_DAYLENGTH

## daylength.description
Daylight hours N of a day (FAO-56 eq. 34), from the sunset hour angle without refraction, as used for radiation and
ET0. Sunset minus sunrise is a few minutes longer.

## daylength.lat
lat

## daylength.lat.description
Latitude in decimal degrees (south negative), or as text.

## daylength.date
date

## daylength.date.description
The day, a Calc date (or a text yyyy-mm-dd).

# SUN_RA

## ra.description
Extraterrestrial radiation of a day, MJ m-2 day-1 (FAO-56 eq. 21): the sunlight at the top of the atmosphere. Multiply
by 0.408 for mm/day of evaporation.

## ra.lat
lat

## ra.lat.description
Latitude in decimal degrees (south negative), or as text.

## ra.date
date

## ra.date.description
The day, a Calc date (or a text yyyy-mm-dd).

# SUN_RSO

## rso.description
Clear-sky solar radiation of a day, MJ m-2 day-1 (FAO-56 eq. 37).

## rso.lat
lat

## rso.lat.description
Latitude in decimal degrees (south negative), or as text.

## rso.date
date

## rso.date.description
The day, a Calc date (or a text yyyy-mm-dd).

## rso.elevation
elevation

## rso.elevation.description
Optional. Height above sea level, m; 0 when left out.

# SUN_RS

## rs.description
Solar radiation of a day from its sunshine hours, MJ m-2 day-1 (Angstrom, FAO-56 eq. 35).

## rs.lat
lat

## rs.lat.description
Latitude in decimal degrees (south negative), or as text.

## rs.date
date

## rs.date.description
The day, a Calc date (or a text yyyy-mm-dd).

## rs.sunshine
sunshine

## rs.sunshine.description
Hours of bright sunshine that day, as from a Campbell-Stokes recorder.

## rs.as
as

## rs.as.description
Optional. Angstrom coefficient as, 0.25 when left out (no local calibration).

## rs.bs
bs

## rs.bs.description
Optional. Angstrom coefficient bs, 0.50 when left out.

# CAL_DEKAD

## dekad.description
Ten-day period (dekad) of a date: days 1-10, 11-20 and 21 to the end of the month. 1 to 36 in the year.

## dekad.date
date

## dekad.date.description
The day, a Calc date (or a text yyyy-mm-dd).

## dekad.of
of

## dekad.of.description
Optional. "year" (1 to 36, the default) or "month" (1 to 3).

# MET_ES

## es.description
Saturation vapour pressure e°(T), kPa (FAO-56 eq. 11). As the dew point, gives the actual vapour pressure.

## es.t
t

## es.t.description
Air temperature, °C.

# MET_EA

## ea.description
Actual vapour pressure, kPa, from air temperature and relative humidity (FAO-56 eq. 11).

## ea.t
t

## ea.t.description
Air temperature, °C.

## ea.rh
rh

## ea.rh.description
Relative humidity, % (above 0, at most 100).

# MET_VPD

## vpd.description
Vapour pressure deficit, kPa: saturation minus actual vapour pressure (FAO-56).

## vpd.t
t

## vpd.t.description
Air temperature, °C.

## vpd.rh
rh

## vpd.rh.description
Relative humidity, % (above 0, at most 100).

# MET_DEWPOINT

## dewpoint.description
Dew point, °C, from air temperature and relative humidity (FAO-56 eq. 11 solved for the temperature). MET_RH is its
exact inverse.

## dewpoint.t
t

## dewpoint.t.description
Air temperature, °C.

## dewpoint.rh
rh

## dewpoint.rh.description
Relative humidity, % (above 0, at most 100).

# MET_RH

## rh.description
Relative humidity, %, from air temperature and dew point (FAO-56 eq. 11).

## rh.t
t

## rh.t.description
Air temperature, °C.

## rh.td
td

## rh.td.description
Dew point, °C.

# MET_PRESSURE

## pressure.description
Atmospheric pressure, kPa, at a height above sea level, for a standard atmosphere at 20 °C (FAO-56 eq. 7).

## pressure.elevation
elevation

## pressure.elevation.description
Height above sea level, m (-500 to 9000).

# MET_PSYCHRO

## psychro.description
Psychrometric constant, kPa °C-1, at an atmospheric pressure (FAO-56 eq. 8).

## psychro.pressure
pressure

## psychro.pressure.description
Atmospheric pressure, kPa (see MET_PRESSURE).

# MET_WIND2M

## wind2m.description
Wind speed at 2 m above the ground from a speed measured at another height, over short grass (FAO-56 eq. 47).

## wind2m.speed
speed

## wind2m.speed.description
Wind speed at the measuring height, any unit (the result is in the same unit).

## wind2m.height
height

## wind2m.height.description
Measuring height above the ground, m (e.g. 10).

# MET_WIND_UV

## winduv.description
Eastward (u) and northward (v) components of a wind, from its speed and the direction it blows from. Two cells (array
formula), or one with part.

## winduv.speed
speed

## winduv.speed.description
Wind speed, any unit.

## winduv.direction
direction

## winduv.direction.description
Direction the wind blows from, degrees clockwise from north (a north wind is 0).

## winduv.part
part

## winduv.part.description
Optional. "u" or "v" for one of them; left out, both.

# MET_WIND_SD

## windsd.description
Wind speed and the direction it blows from (degrees clockwise from north) from its u and v components. Two cells
(array formula), or one with part.

## windsd.u
u

## windsd.u.description
Eastward component.

## windsd.v
v

## windsd.v.description
Northward component.

## windsd.part
part

## windsd.part.description
Optional. "speed" or "direction" for one of them; left out, both.

# MET_WIND_MEAN

## windmean.description
Vector mean of winds: direction, speed and steadiness. An ordinary AVERAGE of 350° and 10° gives 180°; this gives 0°.

## windmean.directions
directions

## windmean.directions.description
Directions the winds blow from, degrees, a range.

## windmean.speeds
speeds

## windmean.speeds.description
Optional. Their speeds, a range of the same size. Left out, every wind counts the same and speed is the mean resultant
length (0 to 1).

## windmean.part
part

## windmean.part.description
Optional. "direction", "speed" or "steadiness" (vector mean speed over mean speed, 0 to 1); left out, all three in a
row.

# CLIM_ET0

## et0.description
Reference evapotranspiration ET0 of a day, mm/day, by FAO Penman-Monteith (FAO-56 eq. 6, soil heat flux 0). Missing
humidity, wind or radiation are estimated as FAO-56 advises; an empty cell counts as missing.

## et0.tmin
tmin

## et0.tmin.description
Minimum air temperature of the day at 2 m, °C.

## et0.tmax
tmax

## et0.tmax.description
Maximum air temperature of the day at 2 m, °C.

## et0.lat
lat

## et0.lat.description
Latitude in decimal degrees (south negative), or as text.

## et0.elevation
elevation

## et0.elevation.description
Height of the place above sea level, m.

## et0.date
date

## et0.date.description
The day, a Calc date (or a text yyyy-mm-dd).

## et0.rhmin
rhmin

## et0.rhmin.description
Optional. Minimum relative humidity of the day, %. With rhmax: FAO-56 eq. 17. For a daily mean RH, give it as both.

## et0.rhmax
rhmax

## et0.rhmax.description
Optional. Maximum relative humidity of the day, %. Alone: eq. 18. Both left out: the dew point is taken as Tmin (eq.
48).

## et0.u2
u2

## et0.u2.description
Optional. Mean wind speed at 2 m, m/s (MET_WIND2M converts from 10 m). Left out: 2 m/s. Below 0.5 counts as 0.5.

## et0.rs
rs

## et0.rs.description
Optional. Solar radiation, MJ m-2 day-1 (SUN_RS from sunshine hours). Left out: from the temperature range (eq. 50).

## et0.krs
krs

## et0.krs.description
Optional. Used only without rs: 0.16 inland (the default), 0.19 on the coast.

# CLIM_ET0_HS

## et0hs.description
Reference evapotranspiration of a day, mm/day, by Hargreaves (FAO-56 eq. 52), for when only temperatures exist. FAO-56
prefers CLIM_ET0 with missing data estimated.

## et0hs.tmin
tmin

## et0hs.tmin.description
Minimum air temperature of the day at 2 m, °C.

## et0hs.tmax
tmax

## et0hs.tmax.description
Maximum air temperature of the day at 2 m, °C.

## et0hs.lat
lat

## et0hs.lat.description
Latitude in decimal degrees (south negative), or as text.

## et0hs.date
date

## et0hs.date.description
The day, a Calc date (or a text yyyy-mm-dd).

# CLIM_SPI

## spi.description
Standardized Precipitation Index of each total in a series of monthly (or dekadal) precipitation: a gamma distribution
fitted per calendar month over the base period, with zero totals counted apart, turned into a standard normal value
(WMO-No. 1090). Kept within -3.09 and 3.09. Empty for the first scale - 1 values and where a total is missing; an
error where a month has fewer than 4 non-zero totals. A base period of at least 30 years is recommended, e.g.
1991-2020. Enter it over a column of the same size as the data.

## spi.precip
precip

## spi.precip.description
Precipitation totals, mm, one per month (or dekad), consecutive and oldest first. An empty cell is a missing month.

## spi.scale
scale

## spi.scale.description
How many months are added up: 1, 3, 6, 12, 24...

## spi.dates
dates

## spi.dates.description
Optional. The date of each value, a range of the same size: gives each value its month (or dekad) and year.

## spi.from
from

## spi.from.description
Optional. First year of the base (reference) period, e.g. 1991; at least 30 years are recommended. Needs dates.
Left out: from the start.

## spi.to
to

## spi.to.description
Optional. Last year of the base period, e.g. 2020. Left out: to the end.

## spi.peryear
per_year

## spi.peryear.description
Optional. 12 for months (the default) or 36 for dekads. Without dates the calendar is counted from the first value.

# CLIM_SPI_CLASS

## spiclass.description
The class of an SPI or SPEI value, after WMO-No. 1090: 2.0 and above extremely wet, 1.5 to 1.99 very wet, 1.0 to 1.49
moderately wet, -0.99 to 0.99 near normal, -1.0 to -1.49 moderately dry, -1.5 to -1.99 severely dry, -2.0 and below
extremely dry.

## spiclass.index
index

## spiclass.index.description
The SPI or SPEI value.

## spiclass.lang
lang

## spiclass.lang.description
Optional. "en" for English names, "id" for Indonesian, or "number" for -3 to 3. Left out: the language of LibreOffice
(Indonesian or English).

# CLIM_ANOM

## anom.description
Anomaly of each value from the mean of its calendar month over the base period (or from the mean of the whole series,
without dates). Enter it over a range of the same size as the data.

## anom.values
values

## anom.values.description
The values, a column or row in time order, oldest first. Empty cells are skipped.

## anom.dates
dates

## anom.dates.description
Optional. The date of each value, a range of the same size: gives each value its month (or dekad) and year.

## anom.from
from

## anom.from.description
Optional. First year of the base (reference) period, e.g. 1991. Needs dates. Left out: from the start.

## anom.to
to

## anom.to.description
Optional. Last year of the base period, e.g. 2020. Left out: to the end.

## anom.how
how

## anom.how.description
Optional. "difference" (the default), "percent" of the mean, or "z": divided by the standard deviation.

## anom.peryear
per_year

## anom.peryear.description
Optional. With dates: 12 (months, the default) or 36 (dekads). Without dates: 1 (the default) or the number of values
in a year, counted from the first.

# CLIM_SEN

## sen.description
Theil-Sen trend: the median of the slopes between every pair of values, and the intercept median(y) - slope x
median(t). Not pulled by outliers. The slope is per unit of the times: give years for a trend per year.

## sen.values
values

## sen.values.description
The values, a column or row in time order, oldest first. Empty cells are skipped.

## sen.times
times

## sen.times.description
Optional. The time of each value (years, or Calc dates for a slope per day). Left out: 1, 2, 3...

## sen.part
part

## sen.part.description
Optional. "slope" or "intercept". Left out: all of them in a row.

# CLIM_MK

## mk.description
Mann-Kendall test for a monotonic trend, two-sided, with the normal approximation and the tie correction (Gilbert
1987). p below 0.05: a trend at the 5 % level. Assumes no serial correlation. For 10 values or fewer p is approximate
(Gilbert gives exact tables).

## mk.values
values

## mk.values.description
The values, a column or row in time order, oldest first. Empty cells are skipped.

## mk.part
part

## mk.part.description
Optional. "p" (two-sided p-value), "z" (with continuity correction), "s" (the S statistic) or "tau" (Kendall's tau-b).
Left out: all four in a row.

# CLIM_ETCCDI

## etccdi.description
An ETCCDI precipitation index over the daily totals given, usually one year (or one month for Rx1day and Rx5day). A
wet day has 1 mm or more. Empty cells are missing days: skipped, and they break a run.

## etccdi.precip
precip

## etccdi.precip.description
Daily precipitation, mm, consecutive days, oldest first.

## etccdi.index
index

## etccdi.index.description
"rx1day", "rx5day" (largest 1-day, 5-day total), "sdii" (mean on wet days), "r10mm", "r20mm", "rnnmm" (days with at
least 10, 20 or nn mm), "cdd", "cwd" (longest dry or wet run) or "prcptot" (total on wet days).

## etccdi.threshold
threshold

## etccdi.threshold.description
Optional. For rnnmm: nn, mm. For the others it replaces the 1 mm wet day, which is no longer the ETCCDI definition.

# HYD_SCS

## scs.description
Regional method (USA): curve numbers are tabulated by the USDA NRCS for US soils and land covers; check them against
local data. Direct runoff of a storm, mm, by the curve number method (NEH 630 chapter 10): S = 25400/CN - 254, Ia =
0.2 S, Q = (P - Ia)^2 / (P - Ia + S), and 0 when P is at most Ia.

## scs.rain
rain

## scs.rain.description
Storm rainfall P, mm.

## scs.cn
cn

## scs.cn.description
Curve number, above 0 and at most 100.

## scs.ia
ia

## scs.ia.description
Optional. Initial abstraction ratio Ia/S, 0.2 when left out. NRCS: curve numbers made with 0.2 do not hold for another
ratio.

# HYD_RATIONAL

## rational.description
Peak discharge, m3/s, by the rational method: Q = C i A / 360 (TxDOT eq. 4-20). For small catchments without storage;
TxDOT limits it to about 80 ha. Take i for a duration equal to the time of concentration.

## rational.c
c

## rational.c.description
Runoff coefficient C, 0 to 1.

## rational.intensity
intensity

## rational.intensity.description
Rainfall intensity i, mm/h.

## rational.area
area

## rational.area.description
Catchment area A, ha (1 km2 is 100 ha).

# HYD_TC

## tc.description
Regional method (USA): empirical equations used by the Texas Department of Transportation for Texas watersheds; check
them against local data. Time of concentration, minutes: Kirpich for channel flow, 0.0195 L^0.770 S^-0.385, or Kerby
for overland flow, 1.44 (L N)^0.467 S^-0.235 (TxDOT eqs. 4-14, 4-15). Within TxDOT's Kerby-Kirpich ranges only, else
#NUM!: main channels of 1 to 50 miles, main-channel slopes up to 0.02, overland flow up to 1,200 ft (366 m). A slope
below 0.002 is taken as slope + 0.0005, as TxDOT says it should be. TxDOT also gives catchments of 0.65 to 390 km2,
which this function cannot check.

## tc.length
length

## tc.length.description
Flow length L, m. For kirpich, the main channel less any overland part: 1,244 m (1 mile less 1,200 ft) to 80,467 m (50
miles). For kerby, at most 366 m.

## tc.slope
slope

## tc.slope.description
Slope, m/m (dimensionless; 1 % is 0.01). For kirpich, the main-channel slope from divide to outlet, at most 0.02.
Below 0.002, 0.0005 is added; from 0.002 to 0.003 TxDOT leaves the adjustment to judgement, so add it yourself if
wanted.

## tc.method
method

## tc.method.description
Optional. "kirpich" (channel flow, the default) or "kerby" (overland flow).

## tc.retardance
retardance

## tc.retardance.description
For kerby: retardance N, exactly one of 0.02 pavement; 0.10 smooth, bare, packed soil; 0.20 poor grass, cultivated row
crops or moderately rough packed surfaces; 0.40 pasture, average grass; 0.60 deciduous forest; 0.80 dense grass,
coniferous forest or deciduous forest with deep litter (TxDOT table 4-5: do not interpolate).

# HYD_IDF

## idf.description
Rainfall intensity from an intensity-duration-frequency power law, b / (t + d)^e (TxDOT eq. 4-21); with e = 1 the
Talbot form. The units are those the coefficients were fitted in.

## idf.duration
duration

## idf.duration.description
Duration t, usually minutes. A range gives a range.

## idf.b
b

## idf.b.description
Coefficient b.

## idf.d
d

## idf.d.description
Optional. Coefficient d, 0 when left out.

## idf.e
e

## idf.e.description
Optional. Exponent e, 1 when left out.

# HYD_MANNING

## manning.description
Uniform flow by Manning's equation in SI units: velocity v = (1/n) R^(2/3) S^(1/2) with R = area / perimeter, and
discharge Q = v A. HYD_SECTION gives the area and perimeter of a section.

## manning.n
n

## manning.n.description
Manning's roughness n of the channel lining.

## manning.area
area

## manning.area.description
Flow area A, m2.

## manning.perimeter
perimeter

## manning.perimeter.description
Wetted perimeter, m.

## manning.slope
slope

## manning.slope.description
Slope, m/m (dimensionless; 1 % is 0.01).

## manning.part
part

## manning.part.description
Optional. "velocity" or "discharge" (m/s, m3/s). Left out: all of them in a row.

# HYD_SECTION

## section.description
Geometry of flow at a depth in a channel section: area, wetted perimeter, hydraulic radius and top width, m.

## section.shape
shape

## section.shape.description
"rectangle", "trapezoid", "triangle" or "circle" (a pipe).

## section.width
width

## section.width.description
Bottom width, m; the diameter for a circle; ignored for a triangle.

## section.depth
depth

## section.depth.description
Flow depth, m (at most the diameter for a circle).

## section.side
side

## section.side.description
Optional. Side slope z, horizontal per 1 vertical, for a trapezoid or triangle.

## section.part
part

## section.part.description
Optional. "area", "perimeter", "radius" or "top". Left out: all of them in a row.

# HYD_PLOTPOS

## plotpos.description
Plotting position of each value: rank i from the smallest of n, (i - a) / (n + 1 - 2a). Gives the non-exceedance
probability, the exceedance probability, and the return period 1 / exceedance. Equal values take successive ranks.
Enter it over a range of the same size as the data.

## plotpos.values
values

## plotpos.values.description
The values, a column or row in time order, oldest first. Empty cells are skipped.

## plotpos.method
method

## plotpos.method.description
Optional. "weibull" (a = 0, the default), "blom" (0.375), "cunnane" (0.4), "gringorten" (0.44) or "hazen" (0.5).

## plotpos.part
part

## plotpos.part.description
Optional. "p", "exceedance" or "period". Left out: all of them in a row.

# HYD_GUMBEL

## gumbel.description
The value with a given return period from a Gumbel (extreme value type I) distribution fitted to annual maxima.

## gumbel.values
values

## gumbel.values.description
Annual maxima (one per year), e.g. peak flows or maximum daily rainfall. Empty cells are skipped.

## gumbel.period
period

## gumbel.period.description
Return period in years, above 1 (e.g. 2, 10, 50, 100). A range gives a range.

## gumbel.method
method

## gumbel.method.description
Optional. "moments" (the default: mean and sample standard deviation) or "mle" (maximum likelihood).

# HYD_LP3

## lp3.description
The value with a given return period from a log-Pearson type III distribution fitted by the moments of the base-10
logarithms. Not the full US Bulletin 17C procedure: no expected moments, low-outlier test or skew weighting.

## lp3.values
values

## lp3.values.description
Annual maxima (one per year), e.g. peak flows or maximum daily rainfall. Empty cells are skipped.

## lp3.period
period

## lp3.period.description
Return period in years, above 1 (e.g. 2, 10, 50, 100). A range gives a range.

## lp3.skew
skew

## lp3.skew.description
Optional. Skew of the logarithms to use instead of the station skew, e.g. a regional one. Leave it out for the station
skew: an empty cell counts as 0.

# HYD_NSE

## nse.description
Nash-Sutcliffe efficiency of a simulation: 1 - sum((sim - obs)^2) / sum((obs - mean)^2). 1 is perfect; 0 is no better
than the observed mean.

## nse.observed
observed

## nse.observed.description
The observed values.

## nse.simulated
simulated

## nse.simulated.description
The simulated values, a range of the same size. A pair with an empty cell is skipped.

# HYD_KGE

## kge.description
Kling-Gupta efficiency of a simulation (Gupta et al. 2009): 1 - sqrt((r - 1)^2 + (sd ratio - 1)^2 + (mean ratio -
1)^2). 1 is perfect; the observed mean as a model scores 1 - sqrt(2), about -0.41.

## kge.observed
observed

## kge.observed.description
The observed values.

## kge.simulated
simulated

## kge.simulated.description
The simulated values, a range of the same size. A pair with an empty cell is skipped.

# HYD_PBIAS

## pbias.description
Percent bias of a simulation, 100 sum(obs - sim) / sum(obs) (Moriasi et al. 2007). Positive when the model
underestimates, negative when it overestimates.

## pbias.observed
observed

## pbias.observed.description
The observed values.

## pbias.simulated
simulated

## pbias.simulated.description
The simulated values, a range of the same size. A pair with an empty cell is skipped.

# GEO_TM

## tm.description
Easting and northing of a point, metres, on any Transverse Mercator grid of the WGS84 ellipsoid: give its central
meridian, scale factor, false easting and northing and latitude of origin. Krüger series to the 6th order (Karney
2011), the method of UTM. Not computed more than 60° from the central meridian. For a national grid on another datum,
shift the coordinates to WGS84 first. A column of points gives one row each (enter it as an array formula).

## tm.lat
lat

## tm.lat.description
Latitude of the point, degrees (south negative), or a range.

## tm.lon
lon

## tm.lon.description
Longitude of the point, degrees (west negative), or a range of the same size.

## tm.lon0
lon0

## tm.lon0.description
Central meridian of the grid, degrees.

## tm.k0
k0

## tm.k0.description
Optional. Scale factor on the central meridian, e.g. 0.9996 for UTM or 0.9999 for many national grids. Left out: 1.

## tm.easting0
easting0

## tm.easting0.description
Optional. False easting, metres, added to every easting (500000 in UTM). Left out: 0.

## tm.northing0
northing0

## tm.northing0.description
Optional. False northing, metres (10000000 south of the equator in UTM). Left out: 0.

## tm.lat0
lat0

## tm.lat0.description
Optional. Latitude of origin, where the northing is the false northing. Left out: the equator.

## tm.part
part

## tm.part.description
Optional. "easting" or "northing" for one of them. Left out: all of them in a row.

# GEO_FROM_TM

## fromtm.description
Latitude and longitude, WGS84, of an easting and northing on a Transverse Mercator grid: the reverse of GEO_TM, with
the same grid arguments. A column of points gives one row each (enter it as an array formula).

## fromtm.easting
easting

## fromtm.easting.description
Easting, metres, or a range.

## fromtm.northing
northing

## fromtm.northing.description
Northing, metres, or a range of the same size.

## fromtm.lon0
lon0

## fromtm.lon0.description
Central meridian of the grid, degrees.

## fromtm.k0
k0

## fromtm.k0.description
Optional. Scale factor on the central meridian, e.g. 0.9996 for UTM or 0.9999 for many national grids. Left out: 1.

## fromtm.easting0
easting0

## fromtm.easting0.description
Optional. False easting, metres, added to every easting (500000 in UTM). Left out: 0.

## fromtm.northing0
northing0

## fromtm.northing0.description
Optional. False northing, metres (10000000 south of the equator in UTM). Left out: 0.

## fromtm.lat0
lat0

## fromtm.lat0.description
Optional. Latitude of origin, where the northing is the false northing. Left out: the equator.

## fromtm.part
part

## fromtm.part.description
Optional. "lat" or "lon" for one of them. Left out: all of them in a row.

# GEO_ECEF

## ecef.description
Earth-centred, Earth-fixed X, Y and Z of a point, metres, on WGS84: Z towards the north pole, X towards longitude 0 on
the equator, Y towards 90°E. A column of points gives one row each (enter it as an array formula).

## ecef.lat
lat

## ecef.lat.description
Latitude of the point, degrees (south negative), or a range.

## ecef.lon
lon

## ecef.lon.description
Longitude of the point, degrees (west negative), or a range of the same size.

## ecef.height
height

## ecef.height.description
Optional. Height above the ellipsoid, metres (not above sea level). Left out: 0.

## ecef.part
part

## ecef.part.description
Optional. "x", "y" or "z" for one of them. Left out: all of them in a row.

# GEO_FROM_ECEF

## fromecef.description
Latitude, longitude and height above the WGS84 ellipsoid of Earth-centred X, Y, Z in metres: the reverse of GEO_ECEF.
A column of points gives one row each (enter it as an array formula).

## fromecef.x
x

## fromecef.x.description
X, metres, or a range.

## fromecef.y
y

## fromecef.y.description
Y, metres, or a range of the same size.

## fromecef.z
z

## fromecef.z.description
Z, metres, or a range of the same size.

## fromecef.part
part

## fromecef.part.description
Optional. "lat", "lon" or "height" for one of them. Left out: all of them in a row.

# GEO_ALONG

## along.description
The point a fraction of the way along the shortest path (geodesic) from point 1 to point 2, on WGS84. 0.5 is the
midpoint. A column of points gives one row each (enter it as an array formula).

## along.lat1
lat1

## along.lat1.description
Latitude of point 1, where the line starts.

## along.lon1
lon1

## along.lon1.description
Longitude of point 1.

## along.lat2
lat2

## along.lat2.description
Latitude of point 2, where the line ends.

## along.lon2
lon2

## along.lon2.description
Longitude of point 2.

## along.fraction
fraction

## along.fraction.description
Optional. How far along, 0 at point 1 and 1 at point 2; below 0 or above 1 goes on past the ends. Left out: 0.5. An
empty cell counts as 0.

## along.part
part

## along.part.description
Optional. "lat" or "lon" for one of them. Left out: all of them in a row.

# GEO_XTRACK

## xtrack.description
Distance in metres from a point to the shortest path (geodesic) from point 1 to point 2, on WGS84: positive when the
point is to the right going from 1 to 2, negative to the left. For distance off a road, river or flight track.

## xtrack.lat
lat

## xtrack.lat.description
Latitude of the point, degrees (south negative), or a range.

## xtrack.lon
lon

## xtrack.lon.description
Longitude of the point, degrees (west negative), or a range of the same size.

## xtrack.lat1
lat1

## xtrack.lat1.description
Latitude of point 1, where the line starts.

## xtrack.lon1
lon1

## xtrack.lon1.description
Longitude of point 1.

## xtrack.lat2
lat2

## xtrack.lat2.description
Latitude of point 2, where the line ends.

## xtrack.lon2
lon2

## xtrack.lon2.description
Longitude of point 2.

## xtrack.segment
segment

## xtrack.segment.description
Optional. TRUE (the default): only the part between the two points counts, so past an end the distance is to that end.
FALSE: the geodesic goes on past both. An empty cell counts as FALSE.

# GEO_NEAREST

## nearest.description
The nearest of a set of points to a point, on WGS84: its position in the set (1 for the first, empty rows not counted)
and the distance to it in metres. The first wins a tie. Use INDEX with the position to get its name. A column of
points gives one row each (enter it as an array formula).

## nearest.lat
lat

## nearest.lat.description
Latitude of the point, degrees (south negative), or a range.

## nearest.lon
lon

## nearest.lon.description
Longitude of the point, degrees (west negative), or a range of the same size.

## nearest.lats
lats

## nearest.lats.description
Latitudes of the points, a column or row. Rows where both cells are empty are skipped.

## nearest.lons
lons

## nearest.lons.description
Longitudes of the points, a range of the same size.

## nearest.part
part

## nearest.part.description
Optional. "position" or "distance" for one of them. Left out: all of them in a row.

# GEO_CENTROID

## centroid.description
The centre of a set of points: the mean of their Earth-centred positions, weighted if weights are given, taken back to
the surface. Works across the 180° meridian and near the poles. The centre of points, not the centroid of the area of
a polygon.

## centroid.lats
lats

## centroid.lats.description
Latitudes of the points, a column or row. Rows where both cells are empty are skipped.

## centroid.lons
lons

## centroid.lons.description
Longitudes of the points, a range of the same size.

## centroid.weights
weights

## centroid.weights.description
Optional. A weight for each point (0 or more), e.g. its population; a range of the same size. Left out: equal.

## centroid.part
part

## centroid.part.description
Optional. "lat" or "lon" for one of them. Left out: all of them in a row.

# GEO_IN_BBOX

## inbbox.description
1 (TRUE) when the point is inside a latitude-longitude box, edges included, else 0. A box whose west edge is greater
than its east edge crosses the 180° meridian (RFC 7946 section 5.2), e.g. west 175, east -178.

## inbbox.lat
lat

## inbbox.lat.description
Latitude of the point, degrees (south negative), or a range.

## inbbox.lon
lon

## inbbox.lon.description
Longitude of the point, degrees (west negative), or a range of the same size.

## inbbox.south
south

## inbbox.south.description
South edge, latitude.

## inbbox.west
west

## inbbox.west.description
West edge, longitude.

## inbbox.north
north

## inbbox.north.description
North edge, latitude.

## inbbox.east
east

## inbbox.east.description
East edge, longitude.

# GEO_TILE

## tile.description
x and y of the web map tile holding a point at a zoom level, as OpenStreetMap and most online maps number them (the
OpenStreetMap wiki, Slippy map tilenames). #NUM! beyond 85.0511° north or south, where the tiles end. A column of
points gives one row each (enter it as an array formula).

## tile.lat
lat

## tile.lat.description
Latitude of the point, degrees (south negative), or a range.

## tile.lon
lon

## tile.lon.description
Longitude of the point, degrees (west negative), or a range of the same size.

## tile.zoom
zoom

## tile.zoom.description
Zoom level, a whole number from 0 (the whole world in one tile) to 30.

## tile.part
part

## tile.part.description
Optional. "x" or "y" for one of them. Left out: all of them in a row.

# GEO_FROM_TILE

## fromtile.description
Latitude and longitude of the north-west corner of a web map tile. Give x + 0.5 and y + 0.5 for its centre, x + 1 and
y + 1 for its south-east corner. A column of points gives one row each (enter it as an array formula).

## fromtile.x
x

## fromtile.x.description
Tile x, counted from 180°W.

## fromtile.y
y

## fromtile.y.description
Tile y, counted from the north.

## fromtile.zoom
zoom

## fromtile.zoom.description
Zoom level, 0 to 30.

## fromtile.part
part

## fromtile.part.description
Optional. "lat" or "lon" for one of them. Left out: all of them in a row.

# GEO_GEOHASH

## geohash.description
The geohash of a point: a short text whose cell holds the point, as PostGIS ST_GeoHash makes it. Each letter narrows
the cell; points close together share a beginning.

## geohash.lat
lat

## geohash.lat.description
Latitude of the point, degrees (south negative), or a range.

## geohash.lon
lon

## geohash.lon.description
Longitude of the point, degrees (west negative), or a range of the same size.

## geohash.length
length

## geohash.length.description
Optional. Letters, 1 to 20. Left out: 12. 6 letters give a cell about 1.2 km by 0.6 km at the equator, 9 about 4.8 m
by 4.8 m.

# GEO_FROM_GEOHASH

## fromgeohash.description
Latitude and longitude of the centre of the cell of a geohash. A column of points gives one row each (enter it as an
array formula).

## fromgeohash.geohash
geohash

## fromgeohash.geohash.description
The geohash, letters 0-9 and b-z without i, l and o; capitals are read too. Format a geohash of digits only as text,
or a leading 0 is lost.

## fromgeohash.part
part

## fromgeohash.part.description
Optional. "lat" or "lon" for one of them. Left out: all of them in a row.

# GEO_WKT

## wkt.description
Well-known text (OGC Simple Features) of a point, several points, a line or a polygon from ranges of latitude and
longitude: longitude first, as the standard orders x and y. For QGIS, PostGIS and most GIS software.

## wkt.lats
lats

## wkt.lats.description
Latitudes of the points, a column or row. Rows where both cells are empty are skipped.

## wkt.lons
lons

## wkt.lons.description
Longitudes of the points, a range of the same size.

## wkt.type
type

## wkt.type.description
Optional. "point" (one pair of cells), "multipoint", "linestring" (or "line") or "polygon". Left out: a point for one
pair, a linestring for more. A polygon is closed for you and turned counterclockwise.

## wkt.decimals
decimals

## wkt.decimals.description
Optional. Decimals kept, 0 to 15. Left out: 6, about 10 cm (RFC 7946 section 11.2). Trailing zeros are dropped.

# GEO_GEOJSON

## geojson.description
A GeoJSON geometry (RFC 7946) of a point, several points, a line or a polygon from ranges of latitude and longitude:
longitude first, as RFC 7946 requires.

## geojson.lats
lats

## geojson.lats.description
Latitudes of the points, a column or row. Rows where both cells are empty are skipped.

## geojson.lons
lons

## geojson.lons.description
Longitudes of the points, a range of the same size.

## geojson.type
type

## geojson.type.description
Optional. "point" (one pair of cells), "multipoint", "linestring" (or "line") or "polygon". Left out: a point for one
pair, a linestring for more. A polygon is closed for you and turned counterclockwise.

## geojson.decimals
decimals

## geojson.decimals.description
Optional. Decimals kept, 0 to 15. Left out: 6, about 10 cm (RFC 7946 section 11.2). Trailing zeros are dropped.

# GEO_MAGDEC

## magdec.description
Magnetic declination at a point on a date: the angle from true north to where a compass points, in degrees, positive
east, negative west. Add it to a compass bearing to get a true bearing. From the World Magnetic Model WMM2025 (NOAA
and the British Geological Survey), for dates from 2025.0 to 2030.0 and heights from 1 km below the ellipsoid to 850
km above it; outside them #NUM!. Also #NUM! in the blackout zones around the magnetic poles, where the horizontal
field on the ellipsoid is below 2000 nT and the WMM2025 report gives declination errors of up to 180 degrees. Element
"zone" shows them and "error" gives the model's declination uncertainty. The model gives the Earth's main field only:
local rocks, steel and magnetic storms can move a compass further.

## magdec.lat
lat

## magdec.lat.description
Latitude of the point, degrees (south negative), or a range.

## magdec.lon
lon

## magdec.lon.description
Longitude of the point, degrees (west negative), or a range of the same size.

## magdec.date
date

## magdec.date.description
The date: a Calc date (or a text such as 2026-12-08), or a decimal year such as 2026.5.

## magdec.height
height

## magdec.height.description
Optional. Height above the WGS84 ellipsoid, metres, from -1000 to 850000. Left out: 0.

## magdec.element
element

## magdec.element.description
Optional. "declination" (the default); "inclination" (dip, degrees, positive down); "h", "x" (north), "y" (east), "z"
(down) or "f" (total), the field in nT; "change", the yearly change of the declination in degrees per year; "zone",
"ok", "caution" (H below 6000 nT) or "blackout" (H below 2000 nT); "error", the declination uncertainty in degrees,
sqrt(0.26^2 + (5417/H)^2) (WMM2025 report, equation 43). The zone and the error go by H on the ellipsoid.