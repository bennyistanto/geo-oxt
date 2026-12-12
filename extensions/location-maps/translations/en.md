# Location Maps: English

language: en
name: English

This is the source file. Every other language is a copy of it with the texts translated. How to add a language is in
[README.md](README.md).

How this file works:

- A line starting with `## ` is the name of a text. Never change it.
- The lines under it, up to the next `## `, are the text. Translate those.
- Lines starting with `>` are notes for translators. They are not shown anywhere.
- Words in curly brackets, such as `{n}` or `{name}`, are filled in by the extension. Keep them as they are, in the
  place your language needs them.
- One text can have several lines; they are joined with spaces. A blank line inside a text starts a new paragraph.

# Menus and the extension

## extension.name
> The name in Tools > Extensions. You may keep the English name.
Location Maps

## extension.description
> Shown in Tools > Extensions under the name.
Insert a location map of an admin area, a coordinate or a bounding box, or a map of administrative units together with
the table that colours it. Fill in the table and the map follows.

In Calc, Writer, Draw or Impress, choose Insert > Location Map, or the map button next to Insert Chart. Right-click a map for its
settings. Thematic maps, coloured from a table, work in Calc. Indonesia comes with the extension, down to admin level
3; 317 more countries and territories are downloaded when first chosen.

Boundaries: FieldMaps edge-matched humanitarian boundaries (UNOCHA, geoBoundaries, U.S. Department of State,
OpenStreetMap), ODbL 1.0, simplified. Indonesia: Badan Informasi Geospasial (BIG), for non-commercial use only,
simplified. This product includes color specifications and designs developed by Cynthia Brewer (http://colorbrewer.org/).

## menu.insert
> In the Insert menu, below Chart.
Location Map...

## menu.settings
> In the Insert menu and in the right-click menu of a map.
Location Map Settings...

## toolbar.insert
> Tooltip of the toolbar button.
Location Map

## toolbar.settings
Location Map Settings

# Messages

## message.title
> The title of message boxes.
Location Maps

## message.open_document
Open a spreadsheet, a text document, a drawing or a presentation first.

## message.drawing_needs_newer
> {needed} and {version} are version numbers, such as 26.8.3.
Location maps in Draw and Impress need LibreOffice {needed} or later. Older versions can crash when the document is closed. This is version {version}.

## message.thematic_calc_only
Thematic maps work in Calc only, because they are coloured from a table.

Open a spreadsheet for a thematic map. Location maps work here too.

## message.open_map_first
Open a document with a location map first.

## message.select_map
Select a location map first, or go to the sheet, page or slide that has one.

## message.insert_failed
> Followed by the technical reason, in English.
The map could not be inserted.

## message.settings_failed
The settings could not be changed.

# Buttons

## button.insert
Insert

## button.ok
OK

## button.cancel
Cancel

## button.apply
Apply


## button.download
Download...
# First window: what to map

## chooser.title
Insert map

## chooser.question
What would you like to map?

## chooser.admin
> A button. Keep it short.
An admin area

## chooser.admin.text
A province, district or smaller area, shown in red among its neighbours

## chooser.point
A coordinate

## chooser.point.text
A point from its latitude and longitude

## chooser.box
A bounding box

## chooser.box.text
A rectangle from its west, south, east and north edges

## chooser.thematic
A thematic map

## chooser.thematic.text
Units coloured by values you type in a table

## chooser.thematic.elsewhere
> Beside the greyed-out thematic button, outside Calc.
Needs a table, so it works in Calc only. Open a spreadsheet for it

# Location map window

## location.title.insert
Insert location map

## location.title.settings
Location map settings

## location.show
Show

## location.country
Country


## location.country_download
> A country whose boundaries are not on this computer yet. {mb} is a size in megabytes, such as 1.2.
{name} (download {mb} MB)
## location.level
> A level of administrative units, such as provinces. {n} is 1 to 4.
Admin {n}

## location.lat
Latitude

## location.lon
Longitude

## location.point_label
Label

## location.west
West

## location.south
South

## location.east
East

## location.north
North

## location.around
Map extent

## location.title
Title

## location.background
Background

## location.markers
Markers

## location.marker_style
Marker style

## location.note
Note

## location.scalebar
Scale bar

## location.north_arrow
North arrow

## location.grid
Grid of degrees

## location.names
Names of areas

## location.help.lat
For example -15.4167, 15.4167 S or 15°25'00"S

## location.help.lon
For example 28.2833, 28.2833 E or 28°17'00"E

## location.help.point_label
Written beside the point. Leave empty for none

## location.help.title
Leave empty for a map without a title

## location.help.markers
One marker per line: latitude, longitude, label. The label is optional. Use ; between them when your numbers have
decimal commas

## location.help.note
Your own text under the map, for example a source or a disclaimer

## location.whole
> The first entry of a list of areas: all of the area chosen above it. {name} is that area or the country.
(whole {name})

## location.not_available
(not available)

## location.no_level
No admin {n} boundaries on this computer

## location.level_named
> {name} is the everyday name of the level, such as Province.
{name} (admin {n}, {count} units)

## location.level_plain
Admin {n} ({count} units)

## location.no_boundaries
No boundaries are on this computer, so the map shows only the grid.

## around.point
> A choice of how wide a map around a point is.
{km} km across

## around.just
Just the area

## around.times
{times} times the area

## symbol.circle
Circle

## symbol.square
Square

## symbol.triangle
Triangle

## symbol.diamond
Diamond

## symbol.star
Star

## symbol.none
Text only

## colour.dark_blue
Dark blue

## colour.black
Black

## colour.red
Red

## colour.orange
Orange

## colour.green
Green

## colour.purple
Purple

## paper.white
White

## paper.grey
Light grey

## paper.none
None (transparent)


# Downloads

## download.title
Download boundaries

## download.ask
> Asked before anything is downloaded. {host} is a web address such as github.com, {folder} a folder on this computer.
Location Maps needs to download the boundaries of {names} from {host}.

About {mb} MB will be saved on this computer, in {folder}

Download now?

## download.note
> Under a point or box map, when the place lies in countries whose boundaries are not on this computer.
The boundaries of {names} are not on this computer yet ({mb} MB to download).

## download.needed
Download the boundaries of {name} first.

## download.failed
The boundaries could not be downloaded. Check the internet connection and try again.

# Coordinates

## hemisphere.n
> Letters after a latitude or longitude, on the grid and in titles. Typed letters in English are always understood too.
N

## hemisphere.s
S

## hemisphere.e
E

## hemisphere.w
W

## coord.empty.lat
Enter a latitude.

## coord.empty.lon
Enter a longitude.

## coord.direction.lat
{letter} is not a direction for a latitude.

## coord.direction.lon
{letter} is not a direction for a longitude.

## coord.degrees.lat
The latitude is not a number of degrees.

## coord.degrees.lon
The longitude is not a number of degrees.

## coord.both.lat
Give the latitude either with a minus sign or with a direction, not both.

## coord.both.lon
Give the longitude either with a minus sign or with a direction, not both.

## coord.range.lat
A latitude lies between -90 and 90.

## coord.range.lon
A longitude lies between -180 and 180.

## box.order
West must be less than east, and south less than north.

## markers.missing
Marker line {n}: give latitude and longitude, separated by a comma.

## markers.line
> {error} is one of the coordinate messages above.
Marker line {n}: {error}

## markers.too_many
At most {most} markers.

# On the map

## map.area_of_interest
> The title of a map of a bounding box.
Area of interest

## map.north
> The letter on the north arrow.
N

## map.point_title
> The title of a map of a point without a label.
{lat}, {lon}

## map.credit_hdx
> {source} is an agency, {date} is a date such as 2026-01-26.
Boundaries: {source} via OCHA HDX, changed {date}, CC BY-IGO, simplified.

## map.credit
Boundaries: {source}, {license}, simplified.

## map.no_boundaries
No boundaries are available here yet, so only the grid is drawn.

## map.caption.location
> Not shown on the map: the description of the drawing, read by screen readers.
Location map: {title}

## map.caption.thematic
Map of {area} by admin {level}

## undo.insert
Insert location map

## undo.settings
Location map settings

## undo.location
Location map

# Thematic map: table and window

## table.code
Code

## table.name
Name

## table.parent
> The column with the name of the unit one level up. {n} is that level.
Admin {n} name

## table.area
Area (km²)

## table.value
> The heading of the column you type values in.
Value

## thematic.title
Insert thematic map

## thematic.country
Country

## thematic.level
Level

## thematic.area
Area

## thematic.column
Data column

## thematic.level_item
Admin {n} ({count} units)

## thematic.whole_country
Whole country


## thematic.download_first
> In the level and area lists, for a country whose boundaries are not on this computer yet.
(download the boundaries first)
# Thematic map settings

## settings.symbology
Symbology

## settings.column
Data column

## settings.divide
Divide by

## settings.per
Per

## settings.colour
Fill colour

## settings.scheme
Colour scheme

## settings.method
Method

## settings.classes
Classes

## settings.limits
Limits

## settings.middle
Middle value

## settings.hue
Hues

## settings.palette
Colour ramp

## settings.nodata
Units without data

## settings.background
Background

## settings.labels
Labels

## settings.label_size
Label size

## settings.title
Title

## settings.safe
Only colour-blind safe ramps

## settings.reverse
Invert colour ramp

## settings.label_fit
Hide labels that do not fit inside their unit

## settings.scalebar
Scale bar

## settings.north
North arrow

## settings.neighbours
Show neighbours

## settings.help.limits
Separate with semicolons, for example 10; 50; 100

## settings.help.middle
Values below and above it get different colours

## settings.help.title
Leave empty to use the column header, and the title follows the header

## settings.help.divide
For example the area column for a density, or a population column you add for a rate

## settings.legend
Legend and number of units

## settings.no_header
(column {n}, no header)

## settings.divide_none
None

## settings.other_colour
Other colour...

## settings.points
> A font size.
{n} pt

## settings.error.middle
The middle value is not a number.

## settings.error.limits
Limits must be numbers, separated with semicolons.

## settings.error.limit_count
Enter 1 to {most} limits.

## settings.note.no_ramp
No ramp matches these filters, so all are shown.

## settings.note.no_numbers
This column has no numbers. For text, choose Unique values.

## settings.note.empty
This column is empty.

## settings.note.fewer_classes
Equal values stay together, so there are only {n} classes.

## settings.note.single
Single symbol shows no legend.

## settings.note.counts
These look like counts. Dividing by area or population compares units of different size fairly.

## settings.every_unit
every unit

## symbology.single
Single symbol

## symbology.unique
Unique values

## symbology.graduated
Graduated

## scheme.seq
Sequential

## scheme.div
Diverging

## scheme.qual
Qualitative

## method.natural
Natural breaks (Jenks)

## method.quantile
Quantile (equal count)

## method.equal
Equal interval

## method.manual
Manual

## method.headtail
Head/tail breaks

## method.geometric
Geometric interval

## method.arithmetic
Arithmetic progression

## hue.all
All

## hue.single
Single hue

## hue.multi
Multi-hue

## nodata.hatch
Hatched

## nodata.grey
Grey

## nodata.white
White

## fill.light_blue
Light blue

## fill.blue
Blue

## fill.light_green
Light green

## fill.sand
Sand

## fill.grey
Grey

## fill.white
White

## labels.none
None

## labels.names
Names

## labels.values
Values

## labels.both
Names and values

# Legend on the map

## legend.all
All values

## legend.up_to
up to {a}

## legend.range
{a} to {b}

## legend.over
over {a}

## legend.other
> The grey class that holds the least common values. {n} is how many values it holds.
other ({n})

## legend.no_data
no data

## legend.per
> A title such as "Cases per km²".
{header} per {unit}

## legend.per_many
> A title such as "Cases per 100,000 Population".
{header} per {per} {unit}
