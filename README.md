# Geo-related extension for LibreOffice

LibreOffice extensions for maps and geographic data, written in Python. They install like any other extension
(`.oxt`) and need nothing else on the computer. Location Maps uses the internet to download a country's
boundaries, only after asking, and to let LibreOffice check for a newer version.

## Extensions

| Extension | What it does | Status |
|---|---|---|
| [Location Maps](extensions/location-maps/) | Location maps of an admin area, a coordinate or a bounding box, and thematic maps coloured from a Calc table | Version 2026.12.1. Calc, Writer, Draw and Impress (thematic maps in Calc), 318 countries and territories, English and Bahasa Indonesia |
| [Geo Functions](extensions/geo-functions/) | Calc functions for places on the Earth: coordinates; distance, bearing and area on the WGS84 ellipsoid; UTM, Web Mercator and any Transverse Mercator grid; tracks, nearest points and centroids; web map tiles, geohash, WKT and GeoJSON; magnetic declination (WMM2025); sunrise, sun position and radiation; humidity, pressure and wind; FAO-56 evapotranspiration; SPI, ETCCDI indices and trend tests; runoff, channels, flood frequency and model scores | Version 2026.12. 72 functions in Calc, English and Bahasa Indonesia |

More extensions are planned (a GeoPackage attribute editor, vector import into Draw). They will appear here when there
is something to try.

## Location Maps

Choose **Insert > Location Map...** in Calc, Writer, Draw or Impress and answer one question: what would you like to map?

- **An admin area, a coordinate or a bounding box.** A location map with the place in red among its neighbours, a grid
  of degrees, area names, your own markers and note, a title, a north arrow and a scale bar. In all four programs. Coordinates can be typed as `-6.2`, `6.2 S`
  or `6°12'00"S` (`6.2 LS` in Indonesian).
- **A thematic map,** in Calc. A new sheet with a table of admin units and a map beside it. Type or paste values and the map
  recolours. Settings work like a GIS: single symbol, unique values or graduated classes, seven classification methods,
  ColorBrewer colour ramps, labels, and values divided by area or by a population column you add. The map sits in a
  frame with the rest of the country and the neighbouring countries around it.

| Location map | Thematic map |
|---|---|
| ![Sleman regency in Indonesia, shown in red among its neighbours](extensions/location-maps/examples/screenshots/en/location_admin.png) | ![Jawa Barat province of Indonesia with regency and city names and values](extensions/location-maps/examples/screenshots/en/labels.png) |

Location maps in Draw and Impress are new in 2026.12.1. They need LibreOffice 26.8.3 or later, because 26.2.4.1 crashes when closing such documents ([details](extensions/location-maps/README.md#where-it-works)).

Maps are ordinary LibreOffice drawing shapes grouped together. They survive saving as ODS and XLSX, and keep following
their table when the file is opened again with the extension installed.

### Install

1. Download `location-maps-2026.12.1.oxt` from the [LibreOffice Extensions site](https://extensions.libreoffice.org/en/extensions/show/99808) or the [release](https://github.com/bennyistanto/geo-oxt/releases/tag/location-maps-2026.12.1), or build it (see below).
2. In LibreOffice, choose **Tools > Extensions**, press **Add**, choose the file, and restart LibreOffice.

Tested with LibreOffice 26.8.3.1 on Windows 11 (version 2026.12 with 26.2.4.1). Older versions and other systems have not been tried.
[HOWTO.md](extensions/location-maps/HOWTO.md) explains how to use every part, with known limits. In Bahasa Indonesia:
[HOWTO.id.md](extensions/location-maps/HOWTO.id.md).

### Build and test

```powershell
python extensions/location-maps/tools/build_oxt.py
```

This writes `extensions/location-maps/dist/location-maps-2026.12.1.oxt`. Tests without LibreOffice run with pytest:

```powershell
python -m pytest extensions/location-maps/tests
```

`tests/oxt_check.py` installs the built extension in a temporary LibreOffice profile and uses it with mouse and keyboard
on a hidden desktop (Windows only). [The extension's README](extensions/location-maps/README.md) has the details, the
file layout and a macro interface.

### Data

Boundaries come from the [FieldMaps edge-matched humanitarian boundaries](https://fieldmaps.io/data), which use each
country's boundaries from UNOCHA where there are some and geoBoundaries elsewhere, fitted so neighbours meet.
Indonesia is the exception: it comes from Badan Informasi Geospasial (BIG), the national mapping agency, release
2026-06-01, with BPS codes, and may be used for non-commercial purposes only.
They are simplified for maps by `tools/build_pack.py`, at levels 0 to 3: fine for documents and presentations,
not for measuring or legal use ([About the boundaries](extensions/location-maps/README.md#about-the-boundaries)). Indonesia ships with the extension. 317 more
countries and territories are downloaded the first time they are used, after the user agrees, from the GitHub Release
[`packs-2026.12`](https://github.com/bennyistanto/geo-oxt/releases/tag/packs-2026.12). The list and sizes are in
[COUNTRIES.md](extensions/location-maps/COUNTRIES.md).

## Geo Functions

72 functions for Calc, in Insert > Function under Add-In, with help in English and Bahasa Indonesia. They work on
cells and ranges like Calc's own functions, offline, anywhere in the world; the two methods tied to one region say so
in their help. They are tested against published worked examples and reference software (PROJ, NOAA's test values,
FAO-56, scipy and others), as [its README](extensions/geo-functions/README.md) lists.

Download `geo-functions-2026.12.oxt` from the
[release](https://github.com/bennyistanto/geo-oxt/releases/tag/geo-functions-2026.12) and add it in **Tools > Extensions**, as
for Location Maps. Tested with LibreOffice 26.8.3.1 on Windows 11. To build it:

```powershell
python extensions/geo-functions/tools/build_oxt.py
```

![Calc sheet: six cities with their parsed coordinates, distance and bearing from Jakarta, UTM zone, sunrise, magnetic declination and geohash](extensions/geo-functions/examples/screenshots/places.png)

## Versions

Each extension's version is the year and month of its release, as `YYYY.MM`. A release is tagged with the extension's
name, as in `location-maps-2026.12`, and Location Maps' boundary packs have their own release, `packs-2026.12`. A
second release in the same month adds a number: `2026.12.1`.

LibreOffice finds new versions of Location Maps (from 2026.12.1 on) through `extensions/location-maps/update.xml` on the
`main` branch. `build_oxt.py` writes it, so push it together with the release it points at.

## Repository layout

```
extensions/
  location-maps/
    src/          what goes into the .oxt: manifest, menus, Python code, icons
    translations/ the texts of the extension, one Markdown file per language
    packs/        Indonesia's simplified boundaries, one gzipped GeoJSON file per level (shipped in the .oxt)
    tools/        build the .oxt, the boundary packs, the world outlines, the icons, the logo and the colour ramps
    tests/        unit tests and checks in a real LibreOffice
    examples/     screenshots/en and screenshots/id (the guides' pictures), boundary-dataset/ (a sample
                  spreadsheet of Indonesia's regencies and cities), and
                  showcase/ (larger workbooks built on the extension, such as bali-drywet)
    assets/       the logo
  geo-functions/
    idl/          the functions Calc sees, compiled to src/GeoFunctions.rdb
    src/          what goes into the .oxt: manifest, the add-in, Python code
    translations/ help texts, one Markdown file per language
    tools/        build the .oxt, the logo and the screenshots
    examples/     screenshots/ (the README's pictures)
    assets/       the logo
    tests/        unit tests and a check in a real LibreOffice
```

## Author

Benny Istanto  
<https://benny.istan.to>

## Licence and credits

[Mozilla Public License 2.0](LICENSE).

- Boundaries of every area except Indonesia: FieldMaps, UNOCHA, geoBoundaries, U.S. Department of State,
  OpenStreetMap, under the [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The
  simplified boundary files in the release are derived from that data and are under the ODbL 1.0 too, not the MPL.
  Each map's credit line names the agency behind its country.
- Boundaries of Indonesia (`packs/idn_*`, shipped with the extension): Badan Informasi Geospasial (BIG), release
  2026-06-01, for non-commercial use only. They are not under the MPL or the ODbL. Codes are BPS (Statistics
  Indonesia) codes, matched to BIG's Kemendagri codes through the BPS-Kemendagri relation table.
- This product includes color specifications and designs developed by Cynthia Brewer (http://colorbrewer.org/).
  The ColorBrewer licence is in `extensions/location-maps/src/LICENSE-ColorBrewer.txt`.
