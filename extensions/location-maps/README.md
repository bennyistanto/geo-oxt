# Location Maps

Pick a country and an admin level, and get a map together with the table that drives it. The aim is study area
figures and thematic maps in Calc, Writer and Impress. Location maps work in Calc and Writer; thematic maps in Calc.

- **Status:** version 2026.12 installs in LibreOffice 26.2 and works in Calc and Writer (see [Where it works](#where-it-works)), for the 306 countries and territories in [COUNTRIES.md](COUNTRIES.md). It makes location maps (an area,
  a point or a box) and thematic maps with map settings like a GIS
- **How to use it:** [HOWTO.md](HOWTO.md) covers installing, making and changing maps, downloads, limits and removing it (in Indonesian: [HOWTO.id.md](HOWTO.id.md))
- **Versions:** the year and month of the release, `YYYY.MM`, tagged `vYYYY.MM` in git. A second release in the same month
  adds a number, as in `2026.12.1`. Versions 0.1.0 to 0.3.0 came before this scheme. LibreOffice installs 2026.12 over a 0.x
  version as an update, and refuses to put 0.x back over it (checked with `unopkg` and 0.4.0 on 26.2.4.1)
- **Merged in on 2026-12-04:** the former `pcode-matcher` and `map-inserter` projects

## Where it works

| LibreOffice | Location maps | Thematic maps |
|---|---|---|
| Calc | Yes: on the current sheet, at the selected cell | Yes: a new sheet with the table and the map |
| Writer | Yes: in the text at the cursor, as a character, shrunk to fit the text width | No: a thematic map needs a table. Make it in Calc and copy it |
| Impress, Draw | Not yet (see below) | No |

In Writer the menu entries and buttons are the same as in Calc. The first window greys out "A thematic map" and says it
works in Calc only.

**Why not Impress and Draw yet.** The code can draw there, with undo and settings, but LibreOffice 26.2.4.1 crashes when
a Draw or Impress document is closed after a script has given text to its shapes. It does so without this extension too:
a script that adds one text box to a new drawing and closes it crashed in most runs, while the same script without the
text did not (checked on 2026-12-05 on Windows 11, in real windows and headless; crash dumps point at LibreOffice's own
window code). Reported as [tdf#174787](https://bugs.documentfoundation.org/show_bug.cgi?id=174787). A crash loses unsaved work, so the menus stay out of Impress and Draw until a LibreOffice release that does
not crash. Whether a map copied from Writer or Calc into a slide avoids the crash has not been tested.

## Languages

English and Bahasa Indonesia. The extension follows the language of LibreOffice's own menus, and uses English for any
text a language does not have. That covers the menus, the windows, the messages, and the texts drawn on the maps: legend,
credit line, grid letters (LU, LS, BT, BB in Indonesian) and table headings.

Each language is one Markdown file in [translations/](translations/), written for translators rather than programmers.
[translations/README.md](translations/README.md) explains how to add or improve one. `LOCATIONMAPS_LANGUAGE=id` shows a
translation without installing LibreOffice in that language.

Not translated yet: the everyday names of admin levels (Province, District) come from the boundary catalogue in English,
and numbers keep English separators (1,234.5).

## Parts

| Part | What it does |
|---|---|
| **Boundary packs** | Simplified FieldMaps boundaries and names, prepared once per country and level, then downloaded by the extension |
| **Map and table** | Draws the units, creates the table, recolours when values change |
| **Name matching** | Links pasted place names to units, with review of weak matches |
| **Backdrop** | Puts OSM or satellite imagery behind the map, or inserts a plain basemap |

## First release

- Done in 2026.12: boundary packs for 306 countries and territories, adm0 to adm3, from FieldMaps' edge-matched data,
  downloaded when first used
- Insert a map and its table in Calc, for a full country or one parent area
- Done in 0.2.0: symbology (single, unique, graduated), seven classification methods, ColorBrewer ramps, live legend
- Done in 0.3.0: labels with names, values or both, and dividing by another column (per km², per 100,000 people)
- Colour classes, legend, hatching for missing values, source and date line
- Done in 2026.12: location maps of an admin area, a coordinate or a bounding box, with grid, names, markers, a note,
  title, north arrow and scale bar. Thematic maps got a title of their own and a north arrow
- Location maps: a country inset, a draggable box

## Second release

- Thematic maps in Writer and Impress as an embedded spreadsheet
- Location maps in Impress and Draw, once LibreOffice no longer crashes there (see above)
- Name matching: from adm1 down, with a score, a review dialog, and memory of confirmed matches

## Later

- Backdrop, with the view set by admin area, typed box, centre and zoom, or dragging, then locked
- Reopen a locked map and change it
- Subnational levels for areas where FieldMaps has the outline only, and the areas left out for now ([COUNTRIES.md](COUNTRIES.md#left-out))

## Boundary packs

One gzipped GeoJSON file per level, for example `idn_adm2.geojson.gz`. Each unit has its code, name, parent codes and
names, area and centre. A `pack` entry holds the source, licence, dates and tolerance, for the credit line on the map.

**Where they come from.** Every pack is built from the
[FieldMaps edge-matched humanitarian boundaries](https://fieldmaps.io/data) (adm0 to adm3, updated 2025-07-29), which
take a country's UN COD where there is one and geoBoundaries elsewhere, and fit them to one world outline so neighbours
meet exactly. They are under the [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), and so are the packs made
from them; the extension's code stays under the MPL 2.0. Indonesia ships inside the extension. The other areas are
published as a GitHub Release, `packs-2026.12`, and downloaded by the extension when someone first picks them (see
[Downloads](#downloads)). [COUNTRIES.md](COUNTRIES.md) lists every area, its levels, download size and source, and the
ones left out with the reason.

**Building them.** Four tools, run in order. Keep the source folders outside the repository (the unzipped FieldMaps file
is 3.4 GB). Building needs geopandas and shapely 2.1 or later; reading a pack needs only the standard library.

| Tool | What it does |
|---|---|
| `tools/split_fieldmaps.py` | Splits FieldMaps' `adm3_polygons.gpkg` into one source folder per area, and lists each area's levels, codes and source |
| `tools/build_all.py` | Builds the packs of every area (with `build_pack.py`). Resumable, runs several at once |
| `tools/check_packs.py` | Measures the borders of packs that did not build as a clean coverage, and accepts the minor ones |
| `tools/build_catalogue.py` | Writes `catalogue.json` (sizes, checksums, level names from HDX's metadata for COD areas) and `COUNTRIES.md` |

One area by hand:

```powershell
python extensions/location-maps/tools/split_fieldmaps.py C:/TEMP/fieldmaps/adm3_polygons.gpkg C:/TEMP/fm_src C:/TEMP/fm_survey.json --only idn
```

```powershell
python extensions/location-maps/tools/build_pack.py idn C:/TEMP/fm_src/idn extensions/location-maps/packs
```

`survey_cod.py` and `fetch_cod.py` fetch COD-AB from HDX instead, as the first builds did. They are kept for comparison.

**The 2026.12 build** (measured on 2026-12-06 from `build_all.py`'s report, `check_packs.py` and the catalogue):

- FieldMaps' `adm3_polygons.gpkg` of 2025-07-29: 318 areas, 131,014 units at their finest level.
- 306 areas made it into the catalogue: 268 clean and 38 with borders that meet almost exactly (overlaps under
  0.01 km² and mismatched border under 0.5% of its length, at every level). Those 38 carry a note in the catalogue.
- Depth: 80 areas go to adm3, 99 to adm2, 35 to adm1, and 92 are an outline only. Subnational data comes from a UN COD
  for 152 areas and from geoBoundaries for 62.
- 12 left out, with the reason in [COUNTRIES.md](COUNTRIES.md#left-out). Eleven have borders that do not meet closely
  enough after simplifying: Canada, Ethiopia, Papua New Guinea, Venezuela, Spain, Tanzania, Sudan, Somalia, Jammu and
  Kashmir, the Madeira Islands and the Maldives. Antarctica surrounds the South Pole, which a pack in longitude and
  latitude cannot hold after simplifying.
- Levels that do not nest by code are dropped, not the area. Across all 318 areas, 489 of 502 levels below the country
  keep the source's own codes (COD P-codes, geoBoundaries IDs); the others use FieldMaps' IDs.
- 779 files, 91.6 MB in all. The median area is 87 kB; the largest are Norway (5.7 MB), Sweden (4.7 MB), Chile (4.4 MB)
  and Finland (3.5 MB), whose long coasts keep many vertices.
- The tolerance is set per area from its width, from 10 m (small islands such as Aruba) to 2,000 m (the USA); the median is 105 m. The median
  largest border shift in a whole-area map 160 mm wide is 0.3 mm. It is over 1 mm in 55 areas, nearly all small
  islands, where rocks smaller than the tolerance are dropped (checked for Jersey: 29 of 243 source parts dropped, the
  smallest 15 m²). Among areas with subnational levels the worst are Saint Lucia (3.2 mm) and Chile (3.1 mm), whose
  extent includes Easter Island.
- Shapes across the 180th meridian are cut there. Before that fix, simplifying made parts of Fiji and Russia wrap round
  the globe; a scan of every pack now finds none.

Only the finest level is simplified, then merged upwards, so borders coincide at every level. Source shapes that are not
valid are repaired first. A source whose borders nearly meet (under the limits above) is built anyway, and
`check_packs.py` judges the result. Levels below the deepest one that nests by code are left out rather than guessed at.

**Indonesia, as shipped (1,810 m tolerance)**

Measured on 2026-12-06 from the files in `packs/` and `build_all.py`'s report.

| Level | Units | Vertices | Pack size |
|---|---|---|---|
| adm0 | 1 | 62,785 | 310 kB |
| adm1 | 34 | 66,017 | 331 kB |
| adm2 | 522 | 85,049 | 439 kB |
| adm3 | 7,069 | 150,569 | 877 kB |

- Total 1.96 MB. Source: Badan Pusat Statistik (BPS) through the UN COD, edge-matched by FieldMaps.
- In a 160 mm wide map of the whole country, the largest border shift is 0.43 mm.
- Borders meet almost exactly: at adm3, 0.0024 km2 of overlap and 0.005% of the border length (`check_packs.py`).
- The tolerance comes from the country's width, about 5,100 km, so small units change most: the largest change in a unit's
  area is 0.3% at adm0, 6.9% at adm1, 43% at adm2 and 78% at adm3. A map of one kecamatan is drawn from shapes
  simplified for the whole country. The area column keeps the source's value.
- Python reads the largest file, adm3, in about 155 ms (miniforge's Python on the build machine; LibreOffice's Python
  was not timed).

## Downloads

A country that is not on the computer shows in the lists as "Name (download 0.4 MB)". Picking it and pressing Insert
asks first, naming the country and the size, and says the files are saved on this computer. Yes downloads every level of
that country and then inserts the map; No changes nothing. A Download... button does the same without inserting. For a
point or box map it offers the countries that overlap the extent.

- Files go to `locationmaps/packs` in the LibreOffice user profile, where the extension looks first.
- Each file is written as `.part`, checked against the SHA-256 in the catalogue, then renamed. A failed or wrong download
  leaves nothing behind and shows the reason.
- Only the pack files are requested, from the `base_url` in `catalogue.json`. No other data is sent.
- Checked on 2026-12-05 with a local web server standing in for GitHub, in the location and thematic windows
  (`tests/test_download.py` and a LibreOffice run). Downloading from the real GitHub Release has not been tested yet,
  since the release is not published.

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
| `src/pythonpath/locationmaps/catalogue.json` | The 306 areas: levels, unit counts, level names, extent, and each pack's size and checksum. Written by `tools/build_catalogue.py` |
| `src/pythonpath/locationmaps/download.py` | Which countries are missing, their size, and fetching and checking their packs. No LibreOffice needed |
| `src/pythonpath/locationmaps/i18n.py` | Texts in the language of LibreOffice, from `translations/` |
| `src/component.py` | Commands, the insert dialog, the right-click entry, and reconnecting maps when a file opens |
| `src/Addons.xcu`, `src/Jobs.xcu`, `src/icons/` | Menu entries, toolbar buttons and their icons, and the job that runs on opening |
| `tools/build_oxt.py` | Builds `dist/location-maps-2026.12.oxt` (2,096 kB, most of it the Indonesia packs). `dist/` is not in git |
| `tests/test_core.py`, `tests/test_style.py`, `tests/test_place.py` | Tests without LibreOffice, run with pytest |
| `tests/calc_check.py` | Map and table check in a headless LibreOffice, without installing |
| `tests/oxt_check.py` | Installs the `.oxt` in a temporary profile and uses it with mouse and keyboard. Windows only |
| `tests/undo_crash.py` | Reproduces a LibreOffice bug that the extension works around |

What the checks confirm, on Windows with LibreOffice 26.2.4:

- Zambia's 116 districts are drawn in about 2 to 3 seconds, as one group that moves together.
- Location maps of Indonesia, timed by a script in a headless LibreOffice on 2026-12-06: the whole country 7.8 s,
  DKI Jakarta 1.1 s, 25 km around Jakarta 3.3 s. Islets under 0.1 mm across in print are left out of the drawing
  (84% of the rings of the whole-country map), which took the whole country down from 19 s.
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

New maps start with five Quantile classes in Blues. [HOWTO.md](HOWTO.md#how-the-methods-work-here) explains each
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
where downloads go, then in the ones it ships with.

**A LibreOffice bug.** In 26.2.4.1, undo ends the program when one undo step names a shape and adds a named range on a new sheet.
Either one alone is fine. The extension names shapes without recording it for undo. The bug has not been reported yet.

**Test profiles must have updates off.** On 2026-12-05, a test run with a temporary profile made LibreOffice update its own
installation from 26.2.3.2 to 26.2.4.1. `tests/office.py` now switches updates off before every start.

## First steps

1. Done: build one boundary pack and measure it.
2. Done: draw it in Calc with its table.
3. Done: package it as an `.oxt`, add map settings (0.2.0), labels and dividing (0.3.0), location maps, translations and downloads of 306 countries and territories (2026.12).
4. Test the embedded map in Writer and Impress by hand: double-click, edit a value, click out.
5. Write to the CalcMap author about a licence and a shared pack format.

Before name matching:

1. Collect two or three real, shareable files with messy place names.
2. Measure match quality in plain Python, with `hdx-python-country` as the comparison. Design the dialog after that.

Before the backdrop:

1. Try GeoMap on a current LibreOffice, to learn from how it reopens maps.
2. Choose imagery sources whose terms allow maps in documents. The OpenStreetMap tile policy does not allow offline use
   (https://operations.osmfoundation.org/policies/tiles/), so tiles saved inside a document need a source that permits it.
