# Try Location Maps

A short guide for hands-on testing. Version 2026.12, Zambia only (adm1 to adm3).

Tested with LibreOffice 26.2.4.1 on Windows. Version 26.2 or later is required, because nothing older has been tried.

## Install or update

1. Save your work in LibreOffice.
2. Open Calc, then **Tools > Extensions**, and press **Add**.
3. Choose `extensions/location-maps/dist/location-maps-2026.12.oxt`. If the file is missing, run
   `python extensions/location-maps/tools/build_oxt.py` first.
4. If an older version is installed, LibreOffice asks whether to replace it. Say yes.
5. Restart LibreOffice when it asks.

It adds two buttons next to **Insert Chart** on the standard toolbar, and two entries in the **Insert** menu. It works
only in Calc and does not use the internet.

## Insert a map

Choose **Insert > Location Map...**, or the map button next to Insert Chart. It first asks what you would like to map:

![What would you like to map?](examples/chooser.png)

### A location map: an admin area, a coordinate or a box

Shows where something is: the place in red, its neighbours, a grid of degrees, a title, a north arrow and a scale bar.
It is drawn on the current sheet, at the selected cell. It has no table and does not change by itself.

| Show | You give | The map shows |
|---|---|---|
| An admin area | Country, then one list per level, each holding the units inside the one chosen above it. The last one chosen is the area | The area in red among its neighbours at the same level |
| A coordinate | Latitude and longitude, as `-15.4167`, `15.4167 S` or `15°25'00"S`, and a label if you like | A red point in the middle, with its label |
| A bounding box | West, south, east and north edges in degrees | The box in red |

**Map extent** sets how much is around it: for an area or a box, 1 to 5 times its size; for a point, 2 to 1,000 km across.
The title starts as the area's name with the areas above it, and stays yours once you type in it.

**Markers** add your own places to any location map, one per line: latitude, longitude, then a label if you want one.

```
-12.97, 28.64, Ndola
-17.85, 25.85, Livingstone
15 25 S; 28 17 E; Lusaka, the capital
```

Use semicolons between the parts when your numbers have decimal commas. Choose a symbol (circle, square, triangle,
diamond, star, or text only) and a colour for all of them. Labels sit beside their symbol, on a light background, and
area names make room for them. Markers outside the map are left out. **Note** is your own text under the map, for
example a source or a disclaimer. Markers and the note are kept with the map, so they survive every change of settings.

![Markers at Ndola and Livingstone around Lusaka, with a note](examples/location_markers.png)

![The location dialog](examples/location_dialog.png)

To zoom in or out, or change anything else later, open the settings in the same three ways as for a thematic map
(below). The same dialog comes back, and **OK** redraws the map in its place and at its size.

| District, 3 times its size | Point, 25 km across | Box, twice its size |
|---|---|---|
| ![Chibombo](examples/location_admin.png) | ![Lusaka](examples/location_point.png) | ![Box](examples/location_box.png) |

Context lines follow the width of the map: provinces above 400 km, districts from 100 to 400 km, the third level below
100 km. Outside Zambia the map is grey, because there are no other countries in the extension yet.

### A thematic map from a table

1. Choose the country, the level, the area and the name of the data column. **Area** becomes available from adm2.

   ![The insert dialog](examples/dialog.png)

2. Press **Insert**. A new sheet appears, with the table on the left and the map on the right.
3. Type or paste values in the last column. The map and legend follow.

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

![The settings dialog](examples/settings.png)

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

On a whole-country map of Zambia's 116 districts, 55 names fit at 5 pt. A province has room for names and values at 7 pt.

![Northern province with names and values](examples/labels.png)

The values in this picture are each district's share of its province's area, calculated from the table's area column.

## Map another column

1. Type a header in the first empty column to the right of the table, for example `Cases 2024`.
2. Fill in its values.
3. Open the settings and choose it under **Data column**.

Several columns can be mapped one after the other. Each map shows one column. For two maps of the same area side by side,
insert a second map.

## What to try

| Try | You should see |
|---|---|
| Each symbology, scheme and method on the same data | The legend in the dialog changes before you press OK |
| Text such as `3 Crisis` with Unique values | One colour per text. `n/a`, `-` and empty cells are "no data" |
| Manual limits with a typing mistake | OK and Apply are greyed out, with a message |
| Ctrl+Z after changing settings, then Ctrl+Y | The previous look comes back, and the map still follows the table |
| Make the map smaller, then change settings | It keeps its new size and place |
| Save as ODS or XLSX, reopen, change a value | The map still follows, with its settings |
| Open a file made with 0.1.0 and change settings | It gets a background and the new legend |
| Add a `Population` column, then Divide by it | The title says per 100,000, and changing a population recolours |
| Labels: names and values, then type a new value | The label changes and stays in the middle of its unit |
| A larger label size | Fewer labels, none crossing a border |
| A coordinate in degrees and minutes, such as `15 25 S` | The point in the middle of the map |
| A box with west larger than east | OK is greyed out, with a message |
| A location map, made smaller, then a larger extent | It keeps its new size and place |
| Markers, then a larger or smaller extent | The markers stay on their places |
| A marker line with a typing mistake | OK is greyed out, and the message names the line |

## Known limits

- Zambia is the only country. A location map elsewhere shows only the grid.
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

## Remove it

**Tools > Extensions**, select **Location Maps**, press **Remove**, and restart. Maps in saved files stay as ordinary shapes.

## Credits

This product includes color specifications and designs developed by Cynthia Brewer (http://colorbrewer.org/).
Boundaries: Disaster Management and Mitigation Unit (DMMU) Zambia via OCHA HDX, CC BY-IGO.
