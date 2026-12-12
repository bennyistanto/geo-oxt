# Location Maps

<img src="assets/logo-256.png" alt="Location Maps logo: spreadsheet cells turning into coloured map regions" width="112" align="right">

Pick a country and an admin level, and get a map together with the table that drives it. The aim is study area
figures and thematic maps in Calc, Writer and Impress. Location maps work in Calc, Writer, Draw and Impress; thematic maps in Calc.

- **Status:** version 2026.12.1, for LibreOffice 26.2 or later, works in Calc and Writer, and in Draw and Impress with LibreOffice 26.8.3 or later; tested with 26.8.3.1, not again with 26.2 (see [Where it works](#where-it-works)), for the 318 countries and territories in [COUNTRIES.md](COUNTRIES.md). It makes location maps (an area,
  a point or a box) and thematic maps with map settings like a GIS
- **How to use it:** [HOWTO.md](HOWTO.md) covers installing, making and changing maps, downloads, limits and removing it (in Indonesian: [HOWTO.id.md](HOWTO.id.md))
- **Download:** `location-maps-2026.12.1.oxt` from the [LibreOffice Extensions site](https://extensions.libreoffice.org/en/extensions/show/99808) (2026.12 listed on 2026-12-07) or the [release](https://github.com/bennyistanto/geo-oxt/releases/tag/location-maps-2026.12.1)
- **Versions:** the year and month of the release, `YYYY.MM`. Each release has two git tags: `location-maps-YYYY.MM` for the
  `.oxt` and `packs-YYYY.MM` for the boundary packs. A second release in the same month adds a number, as in `2026.12.1`

## Where it works

| LibreOffice | Location maps | Thematic maps |
|---|---|---|
| Calc | Yes: on the current sheet, at the selected cell | Yes: a new sheet with the table and the map |
| Writer | Yes: in the text at the cursor, as a character, shrunk to fit the text width | No: a thematic map needs a table. Make it in Calc and copy it |
| Draw, Impress | Yes, with LibreOffice 26.8.3 or later: in the middle of the page or slide. New in 2026.12.1 | No |

In Writer, Draw and Impress the menu entries and buttons are the same as in Calc. The first window greys out "A thematic map" and says it
works in Calc only.

**Why Draw and Impress need 26.8.3.** LibreOffice 26.2.4.1 crashes when a Draw or Impress document is closed after a
script has given text to its shapes, with or without this extension (checked on 2026-12-05, Windows 11). Reported as
[tdf#174787](https://bugs.documentfoundation.org/show_bug.cgi?id=174787). 26.8.3.1 no longer crashes with the script in
that report (10 of 10 runs clean, 2026-12-11). Versions in between have not been tried. A crash loses unsaved work, so on
older versions the menu entries show a message instead of drawing.

The extension also had to change. Its own undo action (`Placed` in `calc.py`) held the map after the document was closed,
and that crashed 26.8.3.1 too: a sequence of insert, change, undo, redo, save, reopen, change and close crashed 4 of 6
runs in Draw and 4 of 6 in Impress. The action now lets go when the document closes, and the same sequence ran clean in 6
of 6 runs in each (2026-12-12).

## Languages

English and Bahasa Indonesia. The extension follows the language of LibreOffice's own menus, and uses English for any
text a language does not have. That covers the menus, the windows, the messages, and the texts drawn on the maps: legend,
credit line, grid letters (LU, LS, BT, BB in Indonesian) and table headings.

Each language is one Markdown file in [translations/](translations/), written for translators rather than programmers.
[translations/README.md](translations/README.md) explains how to add or improve one. `LOCATIONMAPS_LANGUAGE=id` shows a
translation without installing LibreOffice in that language.

Not translated yet: the everyday names of admin levels (Province, District) come from the boundary catalogue in English,
and numbers keep English separators (1,234.5).

## About the boundaries

The boundaries in Location Maps are simplified copies of their source data, made for maps in documents and
presentations, not for measuring or for legal use.

- **What simplifying does.** The source files hold millions of points along borders and coasts. To keep the files small
  and the maps quick to draw, points that change a shape very little are removed and coordinates are rounded.
  Within a country, neighbouring areas keep the same shared border, so no gaps or overlaps appear between them. Each
  country is simplified on its own, so where two countries meet their borders can show small gaps or overlaps.
- **What it means for a map.** Borders and coasts can sit away from their true position, most visibly on maps of small
  areas. Very small islands and rocks can be left out. Areas measured on the simplified shapes differ from the official
  ones; the area column of a thematic map's table keeps the value given by the source.
- **Not an official delimitation.** The boundaries and names shown, and the designations used, on maps made with this
  extension do not imply official endorsement or acceptance by its authors or by the data providers. For legal,
  cadastral or survey work, use the official source.

Each map's credit line names its source and says that it is simplified.

## Parts

| Part | What it does | Status |
|---|---|---|
| **Boundary packs** | Simplified boundaries and names, one file per country and level. Indonesia ships inside the extension; the other areas are downloaded when first used | In 2026.12 |
| **Thematic maps** | Draw the units, create the table, recolour when values change | In 2026.12, Calc only |
| **Location maps** | Show an admin area, a point or a box on its country, with markers and a note | Calc and Writer in 2026.12, Draw and Impress in 2026.12.1 |
| **Name matching** | Link pasted place names to units, with review of weak matches | Planned |
| **Backdrop** | Put OSM or satellite imagery behind the map, or insert a plain basemap | Planned |

## Roadmap

**In 2026.12, the first published release:**

- Boundary packs for 318 countries and territories, adm0 to adm3, from FieldMaps' edge-matched data (Indonesia from
  BIG, inside the extension), the others downloaded when first used
- A thematic map and its table in Calc, for a full country or one parent area
- Symbology (single, unique, graduated), seven classification methods, ColorBrewer ramps and a live legend
- Labels with names, values or both, and dividing by another column, per km² or per 100,000 people
- Hatching for missing values, a title, a north arrow, a scale bar and a credit line with the source
- Location maps of an admin area, a coordinate or a bounding box, with grid, names, markers, a note, title, north arrow
  and scale bar
- Thematic maps in a frame, with the rest of the country and the neighbouring countries around the units in plain
  colours (a "Show neighbours" setting, on by default). Neighbouring countries come from a world outline file inside the
  extension, so they show even when their own packs were never downloaded
- English and Bahasa Indonesia

**In 2026.12.1:**

- Location maps in Draw and Impress, with LibreOffice 26.8.3 or later
- LibreOffice can find newer versions from here on (see [Updates](#updates))
- Fixed: right-clicking a location map offers its settings, also after opening the file again
- Fixed: the settings of a copied location map change that copy, not the first one
- Fixed: in Writer, a map goes in while a map, shape or frame is selected
- Fixed: areas no longer slip 1-3 pixels apart on screen in Calc ([docs/calc-screen-drift.md](docs/calc-screen-drift.md))

**Next:**

- Location maps: a country inset, and a box that can be dragged
- Thematic maps in Writer and Impress as an embedded spreadsheet. Test that by hand first: double-click, edit a value,
  click out
- Name matching: from adm1 down, with a score, a review dialog, and memory of confirmed matches

**Later:**

- Backdrop, with the view set by admin area, typed box, centre and zoom, or dragging, then locked
- Reopen a locked map and change it
- Subnational levels for areas where FieldMaps has the outline only

## Boundary packs

One gzipped GeoJSON file per level, for example `idn_adm2.geojson.gz`. Each unit has its code, name, parent codes and
names, area and centre. A `pack` entry holds the source, licence, dates and tolerance, for the credit line on the map.

**Where they come from.** Every pack except Indonesia's is built from the
[FieldMaps edge-matched humanitarian boundaries](https://fieldmaps.io/data) (adm0 to adm3, updated 2025-07-29), which
take a country's boundaries from UNOCHA where there are some and geoBoundaries elsewhere, and fit them to one world outline so neighbours
meet exactly. They are under the [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), and so are the packs made
from them; the extension's code stays under the MPL 2.0. Indonesia comes from Badan Informasi Geospasial (BIG), for
non-commercial use only (see [Indonesia, as shipped](#indonesia-as-shipped-250-m-tolerance)), and ships inside the
extension. The other areas are
published as a GitHub Release, `packs-2026.12`, and downloaded by the extension when someone first picks them (see
[Downloads](#downloads)). [COUNTRIES.md](COUNTRIES.md) lists every area, its levels, download size and source.

**Building them.** Four tools, run in order, and a fifth for Indonesia. Keep the source folders outside the repository
(the unzipped FieldMaps file is 3.4 GB). Building needs geopandas and shapely 2.1 or later; shapely 2.2 also cleans
borders that do not meet exactly (without it, such an area is built as it is and `check_packs.py` judges it).
`prepare_big.py` also needs pyarrow. Reading a pack needs only the standard library.

| Tool | What it does |
|---|---|
| `tools/split_fieldmaps.py` | Splits FieldMaps' `adm3_polygons.gpkg` into one source folder per area, and lists each area's levels, codes and source |
| `tools/build_all.py` | Builds the packs of every area (with `build_pack.py`). Resumable, runs several at once |
| `tools/check_packs.py` | Measures the borders of packs that did not build as a clean coverage, and accepts the minor ones |
| `tools/build_catalogue.py` | Writes `catalogue.json` (sizes, checksums, level names from HDX's metadata for UNOCHA areas) and `COUNTRIES.md` |
| `tools/prepare_big.py` | Indonesia only: turns BIG's kecamatan into a source folder for `build_pack.py`, used instead of FieldMaps' |
| `tools/build_world.py` | The world outline file shipped in the extension (`world.geojson.gz`), from every area's FieldMaps adm0 pack |

One area by hand, Timor-Leste here:

```powershell
python extensions/location-maps/tools/split_fieldmaps.py C:/TEMP/fieldmaps/adm3_polygons.gpkg C:/TEMP/fm_src C:/TEMP/fm_survey.json --only tls
```

```powershell
python extensions/location-maps/tools/build_pack.py tls C:/TEMP/fm_src/tls C:/TEMP/packs
```

Indonesia, from BIG's kecamatan file (the cleaned GeoParquet with BPS codes, see the docstring of `prepare_big.py`):

```powershell
python extensions/location-maps/tools/prepare_big.py C:/TEMP/big/bataswilayah_kecamatan_20260601_clean.parquet C:/TEMP/big_src
```

```powershell
python extensions/location-maps/tools/build_pack.py idn C:/TEMP/big_src extensions/location-maps/packs --tolerance 250
```

`build_all.py` fetches UNOCHA's boundaries (COD-AB) from HDX with `fetch_cod.py` for any area whose source folder is
missing, so run `split_fieldmaps.py` first: it writes the same layout. `survey_cod.py` lists what HDX has.

**The 2026.12 build** (measured on 2026-12-06 from `build_all.py`'s report, `check_packs.py` and the catalogue):

- FieldMaps' `adm3_polygons.gpkg` of 2025-07-29: 318 areas, 131,014 units at their finest level.
- All 318 areas are in the catalogue, none left out: 307 clean and 11 with borders that meet almost exactly (overlaps
  under 0.01 km² and mismatched border under 0.5% of its length, at every level). Those 11 carry a note in the
  catalogue. Indonesia's packs come from BIG instead of FieldMaps (below).
- Depth: 87 areas go to adm3, 103 to adm2, 35 to adm1, and 93 are an outline only. Subnational data comes from UNOCHA
  for 158 areas, from geoBoundaries for 66, and from BIG for Indonesia.
- Borders that do not meet exactly in the source are cleaned before simplifying (needed in 5 of the 50 areas rebuilt
  last, among them Sudan and Serbia; the other 268 were built before cleaning existed and passed their checks). Antarctica, which surrounds the South Pole, is simplified in longitude and latitude.
- Levels that do not nest by code are dropped, not the area. Across FieldMaps' 318 areas, 489 of 502 levels below the
  country keep the source's own codes (UNOCHA's P-codes, geoBoundaries IDs); the others use FieldMaps' IDs.
- 820 files, 110.3 MB in all. The median area is 93 kB; the largest are Canada (9.1 MB), Indonesia (6.6 MB, see below),
  Norway (5.7 MB), Sweden (4.5 MB) and Chile (4.1 MB), whose long coasts keep many vertices.
- The tolerance is set per area from its width, from 10 m (small islands such as Aruba) to 2,000 m (the USA), except
  Indonesia (250 m); the median is 115 m. The median largest border shift in a whole-area map 160 mm wide is 0.3 mm.
  It is over 1 mm in 59 areas. The largest are on islands and rocks (Paracel Islands 12.7 mm, Liancourt Rocks, Jersey),
  where rocks smaller than the tolerance are dropped (checked for Jersey: 29 of 243 source parts dropped, the smallest
  15 m²). Among areas with subnational levels the worst are Tanzania (7.7 mm: a speck of a ward 59 km from the ward
  itself in the source, dropped), the Republic of Korea (3.7 mm: rocks of under 0.001 km², 13 km offshore) and Saint
  Lucia (3.2 mm).
- Shapes across the 180th meridian, as in Fiji and Russia, are cut there so simplifying cannot wrap them round the
  globe; a scan of every pack finds none that does.

Only the finest level is simplified, then merged upwards, so borders coincide at every level. Source shapes that are not
valid are repaired first. After rounding, borders are cleaned once more within 1 m; a unit that this would shrink below
half its area (an islet, or a sliver that simplifying left of a unit smaller than the tolerance) keeps its own shape,
cut out of its neighbours. `check_packs.py` judges the result. Levels below the deepest one that nests by code are left out rather than guessed at.

### Indonesia, as shipped (250 m tolerance)

Indonesia does not come from FieldMaps. Its packs are built from the kecamatan boundaries of Badan Informasi Geospasial
(BIG), the national mapping agency, release 2026-06-01, which may be used for non-commercial purposes only.
`tools/prepare_big.py` turns BIG's kecamatan into a source folder for `build_pack.py`: rows with the same BPS kecamatan
code become one unit, kab/kota, provinces and the country are merged from them so levels nest exactly, and kab/kota
names are written as "Kota Jakarta Selatan" for a city and "Sleman" for a regency. Codes are "ID" + the BPS code, matched to BIG's
Kemendagri codes through the BPS-Kemendagri relation table. The tolerance is 250 m at every level rather than the
1,810 m that Indonesia's width would give, so that a map of one kab/kota or kecamatan still looks right (compared at
1,000, 500, 250, 100 and 50 m on Jakarta).

Measured on 2026-12-06 from the files in `packs/` and `build_pack.py`'s report.

| Level | Units | Vertices | Pack size |
|---|---|---|---|
| adm0 | 1 | 165,120 | 827 kB |
| adm1 | 38 | 192,780 | 986 kB |
| adm2 | 514 | 302,526 | 1,534 kB |
| adm3 | 7,282 | 690,064 | 3,303 kB |

- Total 6.6 MB, against 1.96 MB for the FieldMaps packs it replaces.
- In a 160 mm wide map of the whole country, the largest border shift is 0.40 mm; 95% of border points move less than
  130 m.
- Borders meet almost exactly: at adm2, 0.001% of the border length does not match, with no overlap (`check_packs.py`).
- The largest change in a unit's area is 0.0% at adm0, 0.7% at adm1, 35% at adm2 and 44% at adm3, all on small
  islands (Kepulauan Seribu, Liukang Tupabbiring). 25 of the 7,282 kecamatan change by more than 5%. The area column
  keeps the area measured on BIG's shapes before simplifying.
- BIG has 147 areas with no kecamatan (TIPADM 999). Two that border a kecamatan are joined to the one they share the
  longest border with; the 145 that touch none (islets, 21.7 km² in all) are left out.
- Where Indonesia meets Malaysia, Papua New Guinea and Timor-Leste, whose packs come from FieldMaps, the two sources
  overlap by 98, 22 and 17 km² (FieldMaps' own Indonesia: 195, 21 and 26 km²).
- Python reads the largest file, adm3, in about 0.53 s, in miniforge's Python and in LibreOffice's.

### World outlines (3 km tolerance)

`src/pythonpath/locationmaps/world.geojson.gz` holds the outline of every area, so that thematic maps can show the
neighbouring countries and location maps can draw a neighbour whose packs were never downloaded. It is built by
`tools/build_world.py` from the FieldMaps adm0 packs only, so it is all under the ODbL 1.0; for Indonesia it takes
FieldMaps' own outline rather than BIG's. Measured on 2026-12-06 from the tool's report:

- 318 areas in 986 kB, 186,997 vertices.
- The adm0 packs hold 3,871,486 vertices, most of them on small islands. Islands under 2 km² are left out (an area's
  largest part is always kept), which leaves 1,190,257. Without that step, joining the countries ran for over 14
  minutes without finishing; with it, under 3 minutes.
- The countries are joined into one coverage (borders snapped together, gaps under 3 km filled), then simplified
  together at 3 km, so two neighbours share one border. Rounding to 0.001° (about 110 m) leaves small gaps and
  overlaps along some borders, far below what a map at this scale shows.
- Sizes measured at other tolerances: 1 km 1,944 kB, 2 km 1,311 kB, 5 km 681 kB.

```powershell
python extensions/location-maps/tools/build_world.py extensions/location-maps/dist/packs-2026.12 extensions/location-maps/src/pythonpath/locationmaps/world.geojson.gz --extra C:/TEMP/fm_idn/idn_adm0.geojson.gz
```

`--extra` gives FieldMaps' own Indonesia outline, an adm0 pack built from FieldMaps' file; without it Indonesia is left
out of the world file, as its pack in `packs-2026.12` is BIG's.

## Downloads

A country that is not on the computer shows in the lists as "Name (download 0.4 MB)". Picking it and pressing Insert
asks first, naming the country and the size, and says the files are saved on this computer. Yes downloads every level of
that country and then inserts the map; No changes nothing. A Download... button does the same without inserting. For a
point or box map it offers the countries that overlap the extent.

- Files go to `locationmaps/packs` in the LibreOffice user profile, where the extension looks first.
- Each file is written as `.part`, checked against the SHA-256 in the catalogue, then renamed. A failed or wrong download
  leaves nothing behind and shows the reason.
- Only the pack files are requested, from the `base_url` in `catalogue.json`. No other data is sent.
- Updates are separate: LibreOffice itself reads `update.xml` from GitHub (see [Updates](#updates)).
- Checked on 2026-12-05 with a local web server standing in for GitHub, in the location and thematic windows
  (`tests/test_download.py` and a LibreOffice run). On 2026-12-12, Tonga's four packs were
  downloaded from the published release inside LibreOffice 26.8.3.1, matched the catalogue, and were mapped. The release `packs-2026.12` was
  published on 2026-12-06 with all 820 packs.

## Updates

`src/description.xml` names an update address: [update.xml](update.xml) on the `main` branch. It holds the newest version, the
LibreOffice it needs and the address of the release's `.oxt`. `tools/build_oxt.py` writes it from `src/description.xml`, so it
must be pushed together with the release.

- LibreOffice reads it for Tools > Extensions > Check for Updates, and in its own regular update check if that is on
  ([updatecheck.cxx](https://github.com/LibreOffice/core/blob/master/extensions/source/update/check/updatecheck.cxx)). It sends
  its version and build, the operating system and the language
  ([updatefeed.cxx](https://github.com/LibreOffice/core/blob/master/extensions/source/update/feed/updatefeed.cxx)).
- Only `https` addresses are used; LibreOffice skips others without a message.
- Checked on 2026-12-12 with LibreOffice 26.8.3.1: a copy numbered 2025.12 or 2026.11 was offered 2026.12 from a file on GitHub,
  copies numbered 2026.12, 2026.12.1 and 2027.01 were not. With this file's content, set to 2026.12 and handed over by the test,
  LibreOffice's update window downloaded the published `.oxt` from GitHub and installed it.
- The LibreOffice default, the list of the Extensions site, was empty on 2026-12-12, so 2026.12 does not learn of updates.

## Map and table in Calc

![Indonesia by regency and city, with one province left empty](examples/screenshots/en/indonesia_adm2.png)

The example colours each of Indonesia's 514 regencies and cities by its share of its province's area, calculated with
formulas in the table. Kalimantan Timur is left empty on purpose, to show hatching. Open
[the spreadsheet](examples/boundary-dataset/indonesia_adm2.ods) to see the result. With the extension installed,
editing a value recolours the map. Without it, the map is a fixed picture.

A larger example, [an offline dashboard of dry and wet months in Bali](examples/showcase/bali-drywet/README.md), drives two maps
from dropdowns with plain formulas, no macros, next to a calendar heatmap and a chart.

| File | Role |
|---|---|
| `src/pythonpath/locationmaps/core.py` | Packs, projection and where labels go. No LibreOffice needed |
| `src/pythonpath/locationmaps/style.py` | Symbology, classification methods, palettes and dividing. No LibreOffice needed |
| `src/pythonpath/locationmaps/palettes.json` | The 35 ColorBrewer ramps, built by `tools/build_palettes.py` |
| `src/pythonpath/locationmaps/calc.py` | Draws the table and map, keeps them linked, redraws with new settings |
| `src/pythonpath/locationmaps/settings.py` | The settings dialog of thematic maps |
| `src/pythonpath/locationmaps/place.py` | Location maps: reading coordinates, extent, clipping, grid. No LibreOffice needed |
| `src/pythonpath/locationmaps/locdialog.py` | The first question (what to map) and the location dialog |
| `src/pythonpath/locationmaps/catalogue.json` | The 318 areas: levels, unit counts, level names, extent, and each pack's size and checksum. Written by `tools/build_catalogue.py` |
| `src/pythonpath/locationmaps/world.geojson.gz` | Every area's outline at 3 km, for neighbours. Written by `tools/build_world.py` |
| `src/pythonpath/locationmaps/download.py` | Which countries are missing, their size, and fetching and checking their packs. No LibreOffice needed |
| `src/pythonpath/locationmaps/i18n.py` | Texts in the language of LibreOffice, from `translations/` |
| `src/component.py` | Commands, the insert dialog, the right-click entry, and reconnecting maps when a file opens |
| `src/Addons.xcu`, `src/Jobs.xcu`, `src/icons/` | Menu entries, toolbar buttons and their icons, and the job that runs on opening |
| `tools/build_oxt.py` | Builds `dist/location-maps-2026.12.1.oxt` (7,810 kB, most of it the Indonesia packs and the world outlines). `dist/` is not in git |
| `tools/screenshots.py` | Makes the pictures in `examples/screenshots/en/` and `examples/screenshots/id/`, and the sample `examples/boundary-dataset/indonesia_adm2.ods`, with the built extension. Windows only |
| `tools/build_logo.py`, `assets/` | The logo (SVG, and PNG at 512, 256, 128 and 64 px), for the Extensions site and this README. Needs matplotlib and shapely |
| `tests/test_*.py` | Tests without LibreOffice, run with pytest: packs, styles, location maps, building packs, downloads, translations |
| `tests/calc_check.py` | Map and table check in a headless LibreOffice, without installing |
| `tests/oxt_check.py` | Installs the `.oxt` in a temporary profile and uses it with mouse and keyboard. Windows only |
| `tests/drawing_check.py` | The same in Draw, Impress and Writer: the Insert menu, the windows, undo, right-click, and closing without a crash. Windows only |
| `tests/undo_crash.py` | Reproduces a LibreOffice bug that the extension works around |

What the checks confirm, on Windows. Times were measured with LibreOffice 26.2.4; the checks also pass with 26.8.3.1
(2026-12-12):

- Indonesia's 514 regencies and cities are inserted as a thematic map, table and all, in 6.9 to 7.5 s with the frame and
  neighbours (four headless runs on 2026-12-06, through the macro interface; 6.5 to 6.8 s in three runs of
  `tools/screenshots.py`), 5.1 to 5.6 s without them (three runs). One province's regencies take about 2 s. The map is one
  group that moves together.
- A thematic map's frame shows the rest of the country and the neighbouring countries in plain colours that no "no
  data" choice uses, cut to the frame (checked on Indonesia, Kalimantan Barat, Nusa Tenggara Timur and Papua).
- Location maps of Indonesia, timed the same way (three runs each): the whole country 2.7 to 5.5 s, DKI Jakarta 1.0 to
  1.3 s, 25 km around Jakarta 2.9 to 3.3 s. Islets under 0.1 mm across in print, and vertices within 0.03 mm of the
  last one kept, are left out of the drawing; names, labels and the grid are drawn before the areas, which LibreOffice
  lays out faster.
- Typing a value updates the map in under 50 ms. Formulas work too.
- Empty cells and text are hatched as "no data". The column header is the map title.
- The link survives inserted rows, undo and redo, and works again after reopening an ODS or XLSX file.
- One undo removes a whole inserted map, and one undo reverts a change of settings.
- Settings survive saving as ODS and XLSX.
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
ctx.ServiceManager.createInstanceWithContext("geooxt.locationmaps.Insert", ctx).trigger("iso=idn&level=2&area=ID32&header=Cases")
ctx.ServiceManager.createInstanceWithContext("geooxt.locationmaps.Settings", ctx).trigger("method=natural&classes=7&palette=YlOrRd")
ctx.ServiceManager.createInstanceWithContext("geooxt.locationmaps.Settings", ctx).trigger("divide=Population&per=100000&labels=both")
ctx.ServiceManager.createInstanceWithContext("geooxt.locationmaps.Insert", ctx).trigger("show=point&lat=-6.2&lon=106.8167&around=25&point_label=Jakarta")
ctx.ServiceManager.createInstanceWithContext("geooxt.locationmaps.Insert", ctx).trigger("show=admin&iso=idn&level=2&code=ID3404&around=3")
ctx.ServiceManager.createInstanceWithContext("geooxt.locationmaps.Insert", ctx).trigger("show=box&box=114.4,-8.9,115.75,-8.05&around=2")
ctx.ServiceManager.createInstanceWithContext("geooxt.locationmaps.Settings", ctx).trigger("markers=-6.9175,107.6191,Bandung|-6.9667,110.4167,Semarang&marker_symbol=star")
```

Settings names are the keys of `DEFAULT` in `style.py` for thematic maps and of `LOCATION` in `place.py` for location maps.

**Boundaries on this computer.** The extension looks for packs first in `locationmaps/packs` in the LibreOffice user profile,
where downloads go, then in the ones it ships with.

**A LibreOffice bug.** In 26.2.4.1 and 26.8.3.1 (0 of 3 runs survived, 2026-12-12), undo ends the program when one undo step names a shape and adds a named range on a new sheet.
Either one alone is fine. The extension names shapes without recording it for undo. The bug has not been reported yet.

**Test profiles must have updates off.** On 2026-12-05, a test run with a temporary profile made LibreOffice update its own
installation from 26.2.3.2 to 26.2.4.1. `tests/office.py` switches updates off before every start.

## Next steps

1. Submit 2026.12.1 to the [Extensions site](https://extensions.libreoffice.org/en/extensions/show/99808).

Before name matching:

1. Collect two or three real, shareable files with messy place names.
2. Measure match quality in plain Python, with `hdx-python-country` as the comparison. Design the dialog after that.

Before the backdrop:

1. Try GeoMap on a current LibreOffice, to learn from how it reopens maps.
2. Choose imagery sources whose terms allow maps in documents. The OpenStreetMap tile policy does not allow offline use
   (https://operations.osmfoundation.org/policies/tiles/), so tiles saved inside a document need a source that permits it.
