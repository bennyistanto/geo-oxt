# Location Maps

Pick a country and an admin level, and get a map together with the table that drives it. The aim is study area
figures and thematic maps in Calc, Writer and Impress. Calc comes first.

- **Status:** version 2026.12 installs in LibreOffice 26.2 and works in Calc, for Zambia only. It makes location maps (an area,
  a point or a box) and thematic maps with map settings like a GIS
- **Try it:** [TESTING.md](TESTING.md) covers installing, using, testing and removing it
- **Versions:** the year and month of the release, `YYYY.MM`, tagged `vYYYY.MM` in git. A second release in the same month
  adds a number, as in `2026.12.1`. Versions 0.1.0 to 0.3.0 came before this scheme. LibreOffice installs 2026.12 over a 0.x
  version as an update, and refuses to put 0.x back over it (checked with `unopkg` and 0.4.0 on 26.2.4.1)
- **Merged in on 2026-12-04:** the former `pcode-matcher` and `map-inserter` projects

## Parts

| Part | What it does |
|---|---|
| **Boundary packs** | Simplified COD boundaries and names, prepared once per country and level, then downloaded by the extension |
| **Map and table** | Draws the units, creates the table, recolours when values change |
| **Name matching** | Links pasted place names to units, with review of weak matches |
| **Backdrop** | Puts OSM or satellite imagery behind the map, or inserts a plain basemap |

## First release

- Boundary packs for three countries, adm0 to adm3, from COD data on HDX
- Insert a map and its table in Calc, for a full country or one parent area
- Done in 0.2.0: symbology (single, unique, graduated), seven classification methods, ColorBrewer ramps, live legend
- Done in 0.3.0: labels with names, values or both, and dividing by another column (per km², per 100,000 people)
- Colour classes, legend, hatching for missing values, source and date line
- Done in 2026.12: location maps of an admin area, a coordinate or a bounding box, with grid, names, markers, a note,
  title, north arrow and scale bar. Thematic maps got a title of their own and a north arrow
- Location maps: a country inset, a draggable box, downloads of more countries

## Second release

- Insert into Writer and Impress as an embedded spreadsheet
- Name matching: from adm1 down, with a score, a review dialog, and memory of confirmed matches

## Later

- Backdrop, with the view set by admin area, typed box, centre and zoom, or dragging, then locked
- Reopen a locked map and change it
- Countries that COD does not cover

## Boundary packs

One gzipped GeoJSON file per level, for example `packs/zmb_adm2.geojson.gz`. Each unit has its code, name, parent codes and
names, area and centre. A `pack` entry holds the source, licence, dates and tolerance, for the credit line on the map.

```powershell
python extensions/location-maps/tools/fetch_cod.py zmb C:\TEMP\cod\zmb --levels 0 1 2 3
```

```powershell
python extensions/location-maps/tools/build_pack.py zmb C:\TEMP\cod\zmb extensions/location-maps/packs
```

Keep the source folder outside the repository. The build needs geopandas and shapely 2.1 or later. Reading a pack needs
only the standard library.

**Zambia at 500 m tolerance**

| Level | Units | Vertices | Pack size |
|---|---|---|---|
| adm0 | 1 | 2,512 | 16 kB |
| adm1 | 10 | 8,803 | 49 kB |
| adm2 | 116 | 24,877 | 128 kB |
| adm3 | 156 | 27,015 | 141 kB |

- Total 333 kB, from 21.8 MB fetched. No invalid shapes, gaps or overlaps.
- In a 160 mm wide map of the whole country, the largest border shift is 0.21 mm. A map of one province enlarges it.
- The largest change in a unit's area is 1.9%. At 1,000 m it is 9.5%, which is why 500 m was chosen. The area
  column keeps the official value.
- LibreOffice's Python reads each file in under 20 ms.

Only the finest level is simplified, then merged upwards, so borders coincide at every level. This relies on the
levels nesting exactly, which is true for Zambia. The tool checks that codes match, but not that source shapes nest, and no
other country has been tried.

## Map and table in Calc

![Zambia by district, with one province left empty](examples/zambia_adm2.png)

The example colours each district by its share of its province's area, calculated with formulas in the table. Western province is
left empty on purpose, to show hatching. Open [the spreadsheet](examples/zambia_adm2.ods) to see the result. With the extension installed,
editing a value recolours the map. Without it, the map is a fixed picture.

| File | Role |
|---|---|
| `src/pythonpath/locationmaps/core.py` | Packs, projection and where labels go. No LibreOffice needed |
| `src/pythonpath/locationmaps/style.py` | Symbology, classification methods, palettes and dividing. No LibreOffice needed |
| `src/pythonpath/locationmaps/palettes.json` | The 35 ColorBrewer ramps, built by `tools/build_palettes.py` |
| `src/pythonpath/locationmaps/calc.py` | Draws the table and map, keeps them linked, redraws with new settings |
| `src/pythonpath/locationmaps/settings.py` | The settings dialog of thematic maps |
| `src/pythonpath/locationmaps/place.py` | Location maps: reading coordinates, extent, clipping, grid. No LibreOffice needed |
| `src/pythonpath/locationmaps/locdialog.py` | The first question (what to map) and the location dialog |
| `src/pythonpath/locationmaps/catalogue.json` | Countries known to the extension, their levels and unit counts. Level names are left empty until checked |
| `src/component.py` | Commands, the insert dialog, the right-click entry, and reconnecting maps when a file opens |
| `src/Addons.xcu`, `src/Jobs.xcu`, `src/icons/` | Menu entries, toolbar buttons and their icons, and the job that runs on opening |
| `tools/build_oxt.py` | Builds `dist/location-maps-2026.12.oxt` (395 kB). `dist/` is not in git |
| `tests/test_core.py`, `tests/test_style.py`, `tests/test_place.py` | Tests without LibreOffice, run with pytest |
| `tests/calc_check.py` | Map and table check in a headless LibreOffice, without installing |
| `tests/oxt_check.py` | Installs the `.oxt` in a temporary profile and uses it with mouse and keyboard. Windows only |
| `tests/undo_crash.py` | Reproduces a LibreOffice bug that the extension works around |

What the checks confirm, on Windows with LibreOffice 26.2.4:

- Zambia's 116 districts are drawn in about 2 to 3 seconds, as one group that moves together.
- Typing a value updates the map in under 50 ms. Formulas work too.
- Empty cells and text are hatched as "no data". The column header is the map title.
- The link survives inserted rows, undo and redo, and works again after reopening an ODS or XLSX file.
- One undo removes a whole inserted map, and one undo reverts a change of settings.
- Maps made with 0.1.0 accept the new settings. Settings survive saving as ODS and XLSX.
- Divided values follow both columns. A divisor of 0 or an empty divisor counts as no data.
- A label shows only when it fits inside its unit, follows its value, and stays centred when the value changes.
- A location map puts a district, a point or a box in the middle of its frame at the chosen extent, cuts every area to the
  frame, and keeps its settings, markers and note through redraws and saving as ODS.
- Markers outside the map are left out, and area names keep clear of marker labels.

New maps start with five Quantile classes in Blues. [TESTING.md](TESTING.md#how-the-methods-work-here) explains each
method, including where ours may differ from ArcGIS.

**ColorBrewer.** The ramps come from the [ColorBrewer repository](https://github.com/axismaps/colorbrewer), commit 7d135fc,
under an Apache-style licence that is shipped as `src/LICENSE-ColorBrewer.txt`. Every ramp matches matplotlib's copy at its
largest size. This product includes color specifications and designs developed by Cynthia Brewer (http://colorbrewer.org/).

## Build and test

```powershell
python extensions/location-maps/tools/build_oxt.py
```

```powershell
& "C:\Program Files\LibreOffice\program\python.exe" -X utf8 -B extensions/location-maps/tests/oxt_check.py C:\TEMP\oxt_check
```

A macro can insert a map, and change its settings, without the dialogs:

```python
ctx.ServiceManager.createInstanceWithContext("geooxt.locationmaps.Insert", ctx).trigger("iso=zmb&level=2&area=ZM105&header=Cases")
ctx.ServiceManager.createInstanceWithContext("geooxt.locationmaps.Settings", ctx).trigger("method=natural&classes=7&palette=YlOrRd")
ctx.ServiceManager.createInstanceWithContext("geooxt.locationmaps.Settings", ctx).trigger("divide=Population&per=100000&labels=both")
ctx.ServiceManager.createInstanceWithContext("geooxt.locationmaps.Insert", ctx).trigger("show=point&lat=-15.4167&lon=28.2833&around=25&point_label=Lusaka")
ctx.ServiceManager.createInstanceWithContext("geooxt.locationmaps.Insert", ctx).trigger("show=admin&iso=zmb&level=2&code=ZM101001&around=3")
ctx.ServiceManager.createInstanceWithContext("geooxt.locationmaps.Insert", ctx).trigger("show=box&box=27.5,-16,29,-15&around=2")
ctx.ServiceManager.createInstanceWithContext("geooxt.locationmaps.Settings", ctx).trigger("markers=-12.97,28.64,Ndola|-17.85,25.85,Livingstone&marker_symbol=star")
```

Settings names are the keys of `DEFAULT` in `style.py` for thematic maps and of `LOCATION` in `place.py` for location maps.

**Boundaries on this computer.** The extension looks for packs first in `locationmaps/packs` in the LibreOffice user profile,
then in the ones it ships with. Nothing puts files there yet: it is where downloaded countries will go.

**A LibreOffice bug.** In 26.2.4.1, undo ends the program when one undo step names a shape and adds a named range on a new sheet.
Either one alone is fine. The extension names shapes without recording it for undo. The bug has not been reported yet.

**Test profiles must have updates off.** On 2026-12-05, a test run with a temporary profile made LibreOffice update its own
installation from 26.2.3.2 to 26.2.4.1. `tests/office.py` now switches updates off before every start.

## First steps

1. Done: build one boundary pack and measure it.
2. Done: draw it in Calc with its table.
3. Done: package it as an `.oxt`, add map settings (0.2.0), labels and dividing (0.3.0), location maps (2026.12). Next, downloads of more countries.
4. Test the embedded map in Writer and Impress by hand: double-click, edit a value, click out.
5. Write to the CalcMap author about a licence and a shared pack format.

Before name matching:

1. Collect two or three real, shareable files with messy place names.
2. Measure match quality in plain Python, with `hdx-python-country` as the comparison. Design the dialog after that.

Before the backdrop:

1. Try GeoMap on a current LibreOffice, to learn from how it reopens maps.
2. Choose imagery sources whose terms allow maps in documents. The OpenStreetMap tile policy does not allow offline use
   (https://operations.osmfoundation.org/policies/tiles/), so tiles saved inside a document need a source that permits it.
