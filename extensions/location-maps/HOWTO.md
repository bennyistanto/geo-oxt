# How to use Location Maps

English | [Bahasa Indonesia](HOWTO.id.md)

Location Maps puts maps of countries and their admin areas into LibreOffice Calc, Writer, Draw and Impress: location maps that show
where a place is, and thematic maps coloured from a table. This guide covers installing it, making and changing maps,
downloading countries, what it cannot do yet, and removing it. Version 2026.12.1.

Tested with LibreOffice 26.8.3.1 on Windows (version 2026.12 with 26.2.4.1). Version 26.2 or later is required, because nothing older has been tried.
Draw and Impress need LibreOffice 26.8.3 or later, and were tested with 26.8.3.1. They are new in version
2026.12.1.

**Countries.** Indonesia comes with the extension. Every other country is downloaded the first time you choose it,
after you agree (see [Download a country](#download-a-country)). [COUNTRIES.md](COUNTRIES.md) lists them all.

## Install or update

1. Save your work in LibreOffice.
2. Open Calc, then **Tools > Extensions**, and press **Add**.
3. Choose `location-maps-2026.12.1.oxt`, downloaded from the [LibreOffice Extensions site](https://extensions.libreoffice.org/en/extensions/show/99808) or the
   [release](https://github.com/bennyistanto/geo-oxt/releases/tag/location-maps-2026.12.1). To build it from the repository
   instead, run `python extensions/location-maps/tools/build_oxt.py`; it is written to `extensions/location-maps/dist/`.
4. If an older version is installed, LibreOffice asks whether to replace it. Say yes.
5. Restart LibreOffice when it asks.

From version 2026.12.1 on, **Tools > Extensions > Check for Updates** finds newer versions and installs them. Version
2026.12 cannot do this, so update it once by hand with the steps above.

It adds two buttons next to **Insert Chart** on the standard toolbar, and two entries in the **Insert** menu, in Calc,
Writer, Draw and Impress. It uses the internet for two things:

- **Boundaries:** it downloads a country's boundaries, and only after asking.
- **Updates:** LibreOffice reads a small file on GitHub to see whether there is a newer version. It does so when you press
  Check for Updates, and also with its own regular update check if that is on (Tools > Options > LibreOffice > Online Update).
  LibreOffice sends its version, your operating system and its language with the request, and nothing about your maps.

| In | Location maps | Thematic maps |
|---|---|---|
| Calc | On the current sheet, at the selected cell | On a new sheet with their table |
| Writer | In the text at the cursor, like a large character, shrunk to fit the text width | Not available: they need a table |
| Draw, Impress (LibreOffice 26.8.3 or later) | In the middle of the current page or slide, shrunk to fit inside its margins | Not available: they need a table |

## Insert a map

Choose **Insert > Location Map...**, or the map button next to Insert Chart. It first asks what you would like to map:

![What would you like to map?](examples/screenshots/en/chooser.png)

The pictures in this guide were made by `tools/screenshots.py`, in LibreOffice with a dark theme.

### A location map: an admin area, a coordinate or a box

Shows where something is: the place in red, its neighbours, a grid of degrees, a title, a north arrow and a scale bar.
In Calc it is drawn on the current sheet, at the selected cell. In Writer it goes in the text where the cursor is, and
moves with the text. In Draw and Impress it goes in the middle of the page or slide. It has no table and does not change by itself.

![A location map of Sleman in a Writer page, between two lines of text](examples/screenshots/en/location_writer.png)

![The same map on an Impress slide](examples/screenshots/en/location_impress.png)

| Show | You give | The map shows |
|---|---|---|
| An admin area | Country, then one list per level, each holding the units inside the one chosen above it. The last one chosen is the area | The area in red among its neighbours at the same level |
| A coordinate | Latitude and longitude, as `-6.2`, `6.2 S` or `6°12'00"S`, and a label if you like | A red point in the middle, with its label |
| A bounding box | West, south, east and north edges in degrees | The box in red |

**Map extent** sets how much is around it: for an area or a box, 1 to 5 times its size; for a point, 2 to 1,000 km across.
The title starts as the area's name with the areas above it, and stays yours once you type in it.

**Markers** add your own places to any location map, one per line: latitude, longitude, then a label if you want one.

```
-6.9175, 107.6191, Bandung
-6.9667, 110.4167, Semarang
6 12 S; 106 49 E; Jakarta, the capital
```

Use semicolons between the parts when your numbers have decimal commas. Choose a symbol (circle, square, triangle,
diamond, star, or text only) and a colour for all of them. Labels sit beside their symbol, on a light background, and
area names make room for them. Markers outside the map are left out. **Note** is your own text under the map, for
example a source or a disclaimer. Markers and the note are kept with the map, so they survive every change of settings.

![Markers at Bandar Lampung, Bandung and Semarang around Jakarta, with a note](examples/screenshots/en/location_markers.png)

![The location dialog](examples/screenshots/en/location_dialog.png)

To zoom in or out, or change anything else later, open the settings in the same three ways as for a thematic map
(below). The same dialog comes back, and **OK** redraws the map in its place and at its size.

| Regency, 3 times its size | Point, 25 km across | Box, twice its size |
|---|---|---|
| ![Sleman](examples/screenshots/en/location_admin.png) | ![Jakarta](examples/screenshots/en/location_point.png) | ![Bali](examples/screenshots/en/location_box.png) |

Context lines follow the width of the map: provinces above 400 km, districts from 100 to 400 km, the third level below
100 km. Outside the countries on this computer the map is grey. Under a point or box map, a note names the countries
there that can be downloaded, and **Download...** fetches them.

### A thematic map from a table

1. Choose the country, the level, the area and the name of the data column. **Area** becomes available from adm2.

   ![The insert dialog](examples/screenshots/en/dialog.png)

2. Press **Insert**. A new sheet appears, with the table on the left and the map on the right.
3. Type or paste values in the last column. The map and legend follow.

## Download a country

Countries that are not on your computer yet show in the country lists with their size, for example
"Kenya (download 0.3 MB)".

1. Choose the country and press **Insert**, or press **Download...**.
2. A question names the country, the size, and the folder the files are saved in. **Yes** downloads them; **No** changes
   nothing.
3. After **Insert**, the map is made as soon as the download is done.

Each file is checked before it is kept, so a broken download leaves nothing behind. Downloaded countries stay on your
computer and work offline from then on. To remove them, delete that folder; the download question shows where it is.

## Change how it looks

Open the settings in any of three ways:

- right-click the map and choose **Location Map Settings...**
- the button with the gear, next to Insert Chart
- **Insert > Location Map Settings...** while the sheet with the map is in front

Choose from the top down. Choices that do not apply are greyed out. The legend on the right shows the classes and how
many units fall in each, and changes as you choose. **Apply** redraws the map and keeps the dialog open.

| Choice | Options |
|---|---|
| Symbology | **Single symbol**: every unit in one colour, no legend. **Unique values**: one colour per value, for text such as phases or sectors. **Graduated**: classes of numbers |
| Data column | Any column of the table, or one you add to its right. It needs a header |
| Divide by, Per | For Graduated. Divides each value by another column, for example **Area (km²)** for a density, or a population column you add for a rate per 100,000 |
| Fill colour | For Single symbol. Six colours, or any colour through **Other colour...** |
| Colour scheme | Sequential (low to high), Diverging (below and above a middle value) or Qualitative (no order). Graduated offers the first two |
| Method | Natural breaks (Jenks), Quantile, Equal interval, Manual, Head/tail breaks, Geometric interval, Arithmetic progression |
| Classes | 3 to 9, or 3 to 11 for Diverging. Set by the data for Unique values and Head/tail breaks |
| Limits | For Manual, for example `10; 50; 100`. The other methods fill this in, as a start for Manual |
| Middle value | For Diverging. Classes are mirrored around it |
| Hues, Colour ramp | ColorBrewer ramps, filtered by single or multiple hues and colour-blind safety |
| Invert colour ramp | Swaps the order of the colours |
| Units without data, Background | Hatched, grey or white. White, light grey or none |
| Labels, Label size | None, names, values, or names and values, from 5 to 10 pt |
| Hide labels that do not fit | On by default. Off shows every label, even across borders |
| Title | Empty follows the column header. Anything typed here stays |
| Scale bar, North arrow | Scale bar on, north arrow off by default. North is up in every map |
| Show neighbours | On by default: the map sits in a frame, with the rest of the country in light beige, other countries in a darker beige with their borders as wide as the map's outline but grey, and the sea in pale blue. None of these is a "no data" colour. Off draws the units alone, without a frame |

![The settings dialog](examples/screenshots/en/settings.png)

### How the methods work here

- **Natural breaks** finds the exact optimum (Fisher-Jenks), not an approximation.
- **Quantile** and **natural breaks** never split equal values, so there can be fewer classes than asked. The dialog says so.
- **Head/tail breaks** follows [Jiang (2013)](https://arxiv.org/pdf/1209.2801): split at the mean, then again among the
  values above it, while they are less than 40% of the group. Meant for data with a few very large values.
- **Geometric interval**: class widths grow by a constant factor, chosen so the classes hold numbers of units that are as
  even as possible. This follows the description in the
  [ArcGIS documentation](https://pro.arcgis.com/en/pro-app/3.5/help/mapping/layer-properties/data-classification-methods.htm),
  but it is our own implementation, so its limits can differ from ArcGIS.
- **Arithmetic progression**: class widths grow by a constant amount: w, 2w, 3w and so on. We did not find a standard
  reference for this method, so this is the plain textbook meaning.
- Limits are rounded to the shortest number that keeps every unit in the same class. With Equal interval and
  Arithmetic progression, rounding can move a unit that sits right on a limit.

## Densities and rates

Coloured raw counts mislead: a large district with many people gets a dark colour for being large. Divide by something:

- **Per km²:** choose **Divide by: Area (km²)**. The area is the one the boundary data gives for each unit.
- **Per 100,000 people:** add a column with a header such as `Population` and its numbers, then choose it under
  **Divide by**. **Per** switches to 100,000 by itself for a header that contains "pop". No population figures come with
  the extension.

The title becomes, for example, *Cases per 100,000 Population*. An empty divisor or 0 counts as no data. When the values
look like counts (whole numbers above 10, none below 0) and nothing divides them, the dialog suggests dividing.

## Labels

Choose **Labels** in the settings. Names come from the **Name** column, so you can shorten them there. Values are the ones
the map shows, divided if you divide. Each label goes where its unit has the most room across, and shows only when it fits
inside, half a letter clear of the border. Labels are white on dark colours.

On the map of Jawa Barat below, with 27 units at admin level 2, names and values fit at 7 pt in 14 of them. Small cities,
such as Kota Bogor and Kota Bandung, have no label.

![Jawa Barat with names and values](examples/screenshots/en/labels.png)

The values in this picture are each regency's and city's share of its province's area, calculated from the table's area
column.

## Map another column

1. Type a header in the first empty column to the right of the table, for example `Cases 2024`.
2. Fill in its values.
3. Open the settings and choose it under **Data column**.

Several columns can be mapped one after the other. Each map shows one column. For two maps of the same area side by side,
insert a second map.

## Things to try

A checklist for trying every part, and for testers.


| Try | You should see |
|---|---|
| Each symbology, scheme and method on the same data | The legend in the dialog changes before you press OK |
| Text such as `3 Crisis` with Unique values | One colour per text. `n/a`, `-` and empty cells are "no data" |
| Manual limits with a typing mistake | OK and Apply are greyed out, with a message |
| Ctrl+Z after changing settings, then Ctrl+Y | The previous look comes back, and the map still follows the table |
| Make the map smaller, then change settings | It keeps its new size and place |
| Save as ODS or XLSX, reopen, change a value | The map still follows, with its settings |
| Add a `Population` column, then Divide by it | The title says per 100,000, and changing a population recolours |
| Labels: names and values, then type a new value | The label changes and stays in the middle of its unit |
| A larger label size | Fewer labels, none crossing a border |
| A coordinate in degrees and minutes, such as `6 12 S` | The point in the middle of the map |
| A box with west larger than east | OK is greyed out, with a message |
| A location map, made smaller, then a larger extent | It keeps its new size and place |
| Markers, then a larger or smaller extent | The markers stay on their places |
| A marker line with a typing mistake | OK is greyed out, and the message names the line |
| Any program: copy a location map, then change the copy's settings | Only the copy changes |
| Writer: type a line, insert a location map, type on | The map sits in the text and moves with it |
| Writer: right-click the map, or select it and use Insert > Location Map Settings | The settings open, and OK redraws it in place |
| Writer, Draw, Impress: Insert > Location Map | "A thematic map" is greyed out and says it needs Calc |
| Draw or Impress: insert a location map, undo, redo | The map goes away and comes back, one step each |
| An admin area in a country marked "(download ... MB)", then Insert | A question names the country, the size and the folder. No downloads nothing; Yes downloads, then inserts the map |
| The same in the thematic map window | The same question, then a new sheet with the table and map |
| Download... with no internet connection | A message says the boundaries could not be downloaded, with the reason. No half-written file is left behind |
| A point or box map over a border | The note names the neighbours not on this computer; Download... offers them |
| LibreOffice in Indonesian, or `LOCATIONMAPS_LANGUAGE=id` (see [translations/README.md](translations/README.md)) | Windows, legend, credit and grid letters in Indonesian; `6 12 LS` and `106.8 BT` are understood |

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

## Known limits

- 318 countries and territories ([COUNTRIES.md](COUNTRIES.md)). 93 of them, mostly small islands and territories,
  have the outline only, because FieldMaps has no admin areas below the country for them.
- Boundaries are simplified for a map of the whole country, so on a map of one small area borders are coarse.
  Indonesia is simplified less (250 m) so that a kab/kota or kecamatan still looks right; even so, the area of a
  kecamatan on a small island can change by up to 44%. Rocks and islets smaller than the simplification can be dropped.
- Downloads come from the GitHub Release `packs-2026.12`, so they need a connection to github.com. If a download
  fails, a message says why, and no broken file is kept.
- Downloaded countries stay on the computer. To remove them, delete `locationmaps/packs` in the LibreOffice user profile.
- Languages: English and Bahasa Indonesia. Names of admin levels (Province, District) and number separators stay English.
  The texts on a map are in the language in use when it was last drawn.
- In Draw and Impress, the menu entries only show a message on LibreOffice older than 26.8.3. LibreOffice 26.2.4.1 crashes
  when a Draw or Impress document is closed after a script has given text to its shapes, with or without this extension
  ([tdf#174787](https://bugs.documentfoundation.org/show_bug.cgi?id=174787)). 26.8.3.1 does not.
- In the automated checks, closing a Writer document after a long sequence (insert, settings, undo, redo, save, open
  again, with a dozen windows open) crashed LibreOffice in 2 of 3 runs, at the same place as the Draw crash. Inserting a
  map and closing the document was clean in 9 of 9 runs. Please note it if it happens to you.
- In Writer, a map wider than the text area is shrunk to fit when inserted. Change its anchor or wrap as for any picture:
  settings keep them.
- The red box of a location map cannot be dragged yet. Change its edges in the settings.
- Text and shapes drawn by hand on top of a location map (Insert > Text Box, Insert > Shape) are not part of it: they do
  not move with it, and do not follow a new extent. Use markers and the note for anything tied to a place.
- Location maps have no background imagery, such as OpenStreetMap.
- Keep codes in the first column. Sorting only part of the table separates values from their codes, as in any spreadsheet.
- More than 12 different values with Unique values: the most common keep their colour, the rest share grey as "other".
- XLSX files stay live in LibreOffice. How they look in Excel has not been tested, and Excel will not recolour them.
- A copy of the sheet is not a second live map. Insert a new one instead.
- Files that a macro opens hidden are not reconnected.
- Changing settings redraws the map, so edits you made by hand inside the map group are lost.
- Labels keep their size when you make the map smaller or larger. Which ones fit is worked out again at the next change of
  a value or of settings.
- Label places are our own rule, not a cartographic placement engine. A label that does not fit is hidden, never moved,
  shortened or put outside with a leader line.
- In Calc, on screen only, maps drawn by version 2026.12 can show thin gaps of 1-3 pixels between
  areas, or areas past the coast, when the map spans several columns. PDF and image exports are not affected. Calc
  moves each shape by the pixel rounding of the column it starts in. Since 2026.12.1, Location Maps draws all areas from one shared
  corner, which avoids it; change any setting of an older map to redraw it. See [docs/calc-screen-drift.md](docs/calc-screen-drift.md).

## Remove it

**Tools > Extensions**, select **Location Maps**, press **Remove**, and restart. Maps in saved files stay as ordinary shapes.

## Credits

This product includes color specifications and designs developed by Cynthia Brewer (http://colorbrewer.org/).
Boundaries of every country except Indonesia: [FieldMaps](https://fieldmaps.io/data) edge-matched humanitarian
boundaries, with data from UNOCHA, geoBoundaries, the U.S. Department of State and OpenStreetMap, under the
[Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The boundary files are simplified
from that data and stay under the same licence. Each map's credit line names the agency behind its country, as does
[COUNTRIES.md](COUNTRIES.md).

Boundaries of Indonesia: Badan Informasi Geospasial (BIG), release 2026-06-01, simplified, for non-commercial use
only. Codes are BPS (Statistics Indonesia) codes.
