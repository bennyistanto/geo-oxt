# Geo-related extension for LibreOffice

LibreOffice extensions for maps and geographic data, written in Python. They install like any other extension
(`.oxt`), need nothing else on the computer, and do not use the internet.

## Extensions

| Extension | What it does | Status |
|---|---|---|
| [Location Maps](extensions/location-maps/) | Location maps of an admin area, a coordinate or a bounding box, and thematic maps coloured from a Calc table | Version 2026.12, for testing. Calc and Writer (thematic maps in Calc), 306 countries and territories, English and Bahasa Indonesia |

More extensions are planned (geo functions for Calc, a GeoPackage attribute editor, vector import into Draw). They will
appear here when there is something to try.

## Location Maps

Choose **Insert > Location Map...** in Calc or Writer and answer one question: what would you like to map?

- **An admin area, a coordinate or a bounding box.** A location map with the place in red among its neighbours, a grid
  of degrees, area names, your own markers and note, a title, a north arrow and a scale bar. In Calc and Writer. Coordinates can be typed as `-15.4167`, `15.4167 S`
  or `15°25'00"S`.
- **A thematic map,** in Calc. A new sheet with a table of admin units and a map beside it. Type or paste values and the map
  recolours. Settings work like a GIS: single symbol, unique values or graduated classes, seven classification methods,
  ColorBrewer colour ramps, labels, and values divided by area or by a population column you add.

| Location map | Thematic map |
|---|---|
| ![Chibombo district in Zambia, shown in red among its neighbours](extensions/location-maps/examples/location_admin.png) | ![Northern province of Zambia with district names and values](extensions/location-maps/examples/labels.png) |

Impress and Draw are not supported yet, because LibreOffice 26.2.4.1 crashes when closing them after a script has
added text ([tdf#174787](https://bugs.documentfoundation.org/show_bug.cgi?id=174787), [details](extensions/location-maps/README.md#where-it-works)).

Maps are ordinary LibreOffice drawing shapes grouped together. They survive saving as ODS and XLSX, and keep following
their table when the file is opened again with the extension installed.

### Install

1. Build `location-maps-2026.12.oxt` (see below). There is no download yet.
2. In LibreOffice, choose **Tools > Extensions**, press **Add**, choose the file, and restart LibreOffice.

Tested with LibreOffice 26.2.4.1 on Windows 11. Older versions and other systems have not been tried.
[HOWTO.md](extensions/location-maps/HOWTO.md) explains how to use every part, with known limits. In Bahasa Indonesia:
[HOWTO.id.md](extensions/location-maps/HOWTO.id.md).

### Build and test

```powershell
python extensions/location-maps/tools/build_oxt.py
```

This writes `extensions/location-maps/dist/location-maps-2026.12.oxt`. Tests without LibreOffice run with pytest:

```powershell
python -m pytest extensions/location-maps/tests
```

`tests/oxt_check.py` installs the built extension in a temporary LibreOffice profile and uses it with mouse and keyboard
on a hidden desktop (Windows only). [The extension's README](extensions/location-maps/README.md) has the details, the
file layout and a macro interface.

### Data

Boundaries come from the [FieldMaps edge-matched humanitarian boundaries](https://fieldmaps.io/data), which use each
country's UN Common Operational Dataset (COD) where there is one and geoBoundaries elsewhere, fitted so neighbours meet.
They are simplified for maps by `tools/build_pack.py`, at levels 0 to 3. Indonesia ships with the extension. 305 more
countries and territories are downloaded the first time they are used, after the user agrees, from a GitHub Release
(`packs-2026.12`, not published yet). The list, sizes and the 12 areas left out are in
[COUNTRIES.md](extensions/location-maps/COUNTRIES.md).

## Versions

Each extension's version is the year and month of its release, as `YYYY.MM`, with git tags such as `v2026.12`. A second
release in the same month adds a number: `2026.12.1`.

## Repository layout

```
extensions/
  location-maps/
    src/        what goes into the .oxt: manifest, menus, Python code, icons
    packs/      simplified boundaries, one gzipped GeoJSON file per country and level
    tools/      build the .oxt, the boundary packs, the icons and the colour ramps
    tests/      unit tests and checks in a real LibreOffice
    examples/   pictures and a sample spreadsheet
```

## Author

Benny Istanto  
<https://benny.istan.to>

## Licence and credits

[Mozilla Public License 2.0](LICENSE).

- Boundaries: FieldMaps, UN CODs, geoBoundaries, U.S. Department of State, OpenStreetMap, under the
  [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The simplified boundary files in
  `packs/` and the release are derived from that data and are under the ODbL 1.0 too, not the MPL. Each map's credit
  line names the agency behind its country. Indonesia: Badan Pusat Statistik (BPS - Statistics Indonesia).
- This product includes color specifications and designs developed by Cynthia Brewer (http://colorbrewer.org/).
  The ColorBrewer licence is in `extensions/location-maps/src/LICENSE-ColorBrewer.txt`.
