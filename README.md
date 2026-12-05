# Geo-related extension for LibreOffice

LibreOffice extensions for maps and geographic data, written in Python. They install like any other extension
(`.oxt`), need nothing else on the computer, and do not use the internet.

## Extensions

| Extension | What it does | Status |
|---|---|---|
| [Location Maps](extensions/location-maps/) | Location maps of an admin area, a coordinate or a bounding box, and thematic maps coloured from a Calc table | Version 2026.12, for testing. Calc only, Zambia only |

More extensions are planned (geo functions for Calc, a GeoPackage attribute editor, vector import into Draw). They will
appear here when there is something to try.

## Location Maps

Choose **Insert > Location Map...** in Calc and answer one question: what would you like to map?

- **An admin area, a coordinate or a bounding box.** A location map with the place in red among its neighbours, a grid
  of degrees, area names, your own markers and note, a title, a north arrow and a scale bar. Coordinates can be typed as `-15.4167`, `15.4167 S`
  or `15°25'00"S`.
- **A thematic map.** A new sheet with a table of admin units and a map beside it. Type or paste values and the map
  recolours. Settings work like a GIS: single symbol, unique values or graduated classes, seven classification methods,
  ColorBrewer colour ramps, labels, and values divided by area or by a population column you add.

| Location map | Thematic map |
|---|---|
| ![Chibombo district in Zambia, shown in red among its neighbours](extensions/location-maps/examples/location_admin.png) | ![Northern province of Zambia with district names and values](extensions/location-maps/examples/labels.png) |

Maps are ordinary LibreOffice drawing shapes grouped together. They survive saving as ODS and XLSX, and keep following
their table when the file is opened again with the extension installed.

### Install

1. Build `location-maps-2026.12.oxt` (see below). There is no download yet.
2. In LibreOffice, choose **Tools > Extensions**, press **Add**, choose the file, and restart LibreOffice.

Tested with LibreOffice 26.2.4.1 on Windows 11. Older versions and other systems have not been tried.
[TESTING.md](extensions/location-maps/TESTING.md) is a guide to trying every part, with known limits.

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

Boundaries come from the Common Operational Datasets (COD-AB) on the
[Humanitarian Data Exchange](https://data.humdata.org/dataset/cod-ab-zmb), simplified for maps by
`tools/build_pack.py`. Zambia is the only country so far, at levels 0 to 3.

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

- Boundaries: Disaster Management and Mitigation Unit (DMMU) Zambia via OCHA HDX, CC BY-IGO, simplified.
- This product includes color specifications and designs developed by Cynthia Brewer (http://colorbrewer.org/).
  The ColorBrewer licence is in `extensions/location-maps/src/LICENSE-ColorBrewer.txt`.
