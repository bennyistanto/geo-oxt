# Dry and wet in Bali: an offline Calc dashboard

![The dashboard for SPI-3, December 2025, all of Bali](dashboard.png)

One spreadsheet, [`bali_drywet_dashboard.ods`](bali_drywet_dashboard.ods), that shows how dry or wet Bali, its 9
kabupaten and kota and its 57 kecamatan have been in every month from January 1950 to December 2025. It reads SPI,
SPEI and EDDI at 1, 3, 6 and 12 months, works offline and has no macros. The two maps are Location Maps thematic maps.
With the extension installed, they recolour when a dropdown changes. Without it, they stay as they were last drawn,
and everything else still works.

## What is on it

Everything on [drywet-explorer](https://bennyistanto.github.io/drywet-explorer/) for one place and month, on one long
sheet that prints on A3 portrait:

- **Ten dropdowns** in two rows at the top left, above a rule that separates them from what they show:
  - index (SPI, SPEI or EDDI), months (1, 3, 6 or 12), year, month;
  - kabupaten or kota, and kecamatan (the list only offers those of the chosen kabupaten);
  - in the second row: **Map shows** (This month, How long, Status, Pattern or Driver, the site's five
    map modes), **Conditions** (Dry and wet, Dry only or Wet only), and **From year** and **To year** for the Over time
    charts (2016 to 2025 to begin with).
- **Four tiles:**
  - the share of the area on the dry side and on the wet side, for the chosen mode;
  - the mean, its class and its rank among the same calendar month since 1970;
  - the event of the mean, if one is running, and when it began.
- **Two maps,** kabupaten and kota (labelled) and kecamatan; kecamatan outside a chosen kabupaten turn grey. Under
  them, the maps' legend again in cells, large enough to read (the maps are shrunk to fit two across, and their own
  legends shrink with them). A slot that Conditions leaves out is shown in grey.
  - In This month, a unit takes the class of its mean.
  - In the other modes, it takes the slot with the largest share of its area (a tie goes to the middle slot, then to
    the drier one). Conditions sends the excluded side to the middle slot.
- **In words:** the site's paragraph, written by formulas. In This month it says "the average over X has stayed on
  the wet side since ..." and gives the cell-by-cell share beside it, never "X was wet". In the other modes it follows
  the site's mode paragraph: the share on each side, the strong part (or, in Driver, the four drivers), the largest
  legend entry, a month and a year earlier, the rank among the same calendar month since 1970, the places inside with
  more than half their area on the side, and ENSO with the side's average share by phase. Wet only turns it to the
  wet side.
- **Share of area** in every slot of the chosen mode, as a table with bars.
- **Events of the average:** the one running, the count, the longest and the largest on each side.
- **Trend** of the annual mean since 1970 (Theil-Sen slope, Mann-Kendall p). In the map modes, the trend of the
  annual share of area on each side, worked out in the sheet the way the site does it.
- **El Niño and La Niña:** RONI this month, and the mean by ENSO phase for the calendar month. Further down, the
  site's ENSO section: RONI over the Over time years with the episodes shaded; the mean (in the map modes, the share
  of area on the side shown) by calendar month in each phase; every episode since 1970 with what the place did in it
  (driest and wettest month, months at the onset level or, in the modes, above half); and, for All Bali, the
  difference between El Niño and La Niña months in each kabupaten and kota.
- **Inside:** the kabupaten and kota of Bali, or the kecamatan of the chosen kabupaten, with their dry and wet shares
  (and, in the other modes, the site's second figure: 6 months or more, deepening, new or consecutive, or rain and
  demand together), mean and grid cells, sorted by the dry share. A chosen kecamatan is in bold among its neighbours.
- **Past events:** the record on each side (events, those outside the less reliable periods, the longest, the share of
  months inside an event), the 10 largest by magnitude (the running one in bold), events per decade, and a chart of
  every event, duration against magnitude. In the map modes the block becomes the site's **Past spells**: runs of
  months with more than half of the area on one side. It gives the figures per side (spells, months above half, the
  longest, the highest share), the 10 longest spells (the running one in bold), months above half per decade, and a
  chart of every spell, duration against peak share.
- **A calendar heatmap,** one cell per month for 76 years, and a bar chart of the last 36 months. In the map modes
  each month in the heatmap takes the slot with the largest share of the area, in the map's colours and by the rule
  the maps use for a place (grey before 1970, when shares start). The 36-month chart stacks every slot's share of the
  area, so each mode shows its own slots.
- **Over time,** for the years chosen (the site's drag window becomes the two year boxes):
  - the share of area by class, or by slot of the mode shown, every bar to 100%, in the colours of the legend;
  - the mean as a line, with the months inside an event of the mean shaded on their side and the chosen month marked;
    in the map modes, the site's share of area on each side as two lines, with a dashed line at one half;
  - all four accumulation periods as a strip of cells in the heatmap's classes.
  A chart holds 240 bars, so 10 years give each month two bars, 20 years one, and a longer window averages several
  months a bar (the strip: 76 cells).
- **How to read this,** at the foot of the page: the site's section of that name and its "i" texts, for Bali. The
  three indices, the accumulation period, Map shows and Conditions; classes and share of area (with Bali's cell
  counts), events of the average, the less reliable periods, and Over time with ENSO.
- **Other sheets:** the data as imported (`Data`, five `Shares` sheets, `Events`, `Trend`, `ENSO`, `Episodes`), the
  working tables (`Now`, `Lists`, `Units`) and `About` (sources, the maps, how the workbook is built).

![Buleleng and Gerokgak chosen, October 1997](dashboard-gerokgak-1997.png)

## Rebuild it

1. **Export the data** from a checkout of
   [drywet-explorer](https://github.com/bennyistanto/drywet-explorer), with a Python 3 that has numpy (miniforge's
   does; LibreOffice's does not). About 40 s:

   ```powershell
   python export_drywet.py ..\..\..\..\..\drywet-explorer\site\data
   ```

   It writes the 13 tables in `data/` (8.8 MB), listed under Files: the mean of all 12 layers from 1950; the share of
   area in each slot of class, how long, status, pattern and driver for every unit and month from 1970; every event;
   the trend per unit and layer; and ENSO.
2. **Build the spreadsheet** with LibreOffice's own Python. It starts a private, headless LibreOffice, so close nothing:

   ```powershell
   & "C:\Program Files\LibreOffice\program\python.exe" build_dashboard.py
   ```

   On 2026-12-07 it took 207 s, and the file is 15.3 MB. It opens in about 20 s (20.7 and 19.7 s, headless, without the
   extension).
3. **Check it** with Location Maps installed in a private profile. Build `dist/` first with `tools/build_oxt.py`:

   ```powershell
   & "C:\Program Files\LibreOffice\program\python.exe" check_dashboard.py C:\TEMP\dash
   ```

   It reads `data/` on its own, not through the spreadsheet, changes the dropdowns and checks:
   - no formula errors on Dashboard, Lists and Now;
   - the mean, rank and tiles against `means.csv.gz` and `shares_class.csv.gz`;
   - for every mode, on SPI-3 December 2025 and EDDI-12 October 1997: each kabupaten's slot is its largest share, the
     legend has all 9 or 11 slots, and every unit is drawn in its legend colour;
   - the legend in cells has the same words, in the same order and colours, as each map's own legend;
   - Dry only leaves no unit in a wet slot;
   - the Inside table lists the right units in the right order, with their shares (This month and Driver);
   - in Driver, a cell dry on one index and wet on another counts on both sides, as on the site;
   - the In words paragraph of every mode, word for word, against a paragraph the check writes itself from `data/` by
     the site's rules (Bali on SPI-3 December 2025 and EDDI-12 October 1997, Wet only for Pattern and Driver, and
     Buleleng with its kecamatan);
   - Bali's past events on EDDI-12 against `events.csv`: counts, longest, share of months, the 10 largest, events per
     decade. The same figures are in the site's own `adm1/eddi12_summary.json`;
   - Over time: which months the bars cover, the December 2025 bar against the class shares, the mean line, the event
     shading, the strip, and the averaging when the window is 1950 to 2025;
   - the site's own figures for EDDI-12, December 2025: 0% and 100%; 4 months on the low demand side since September
     2025; 7th lowest of 56; 9 high demand events, the longest 39 months from October 2002; trend +0.05 per decade,
     p = 0.475;
   - El Niño and La Niña, against `enso.csv`, `enso_episodes.csv`, `means.csv.gz` and the share tables: RONI and the
     episode shading on all 240 bars; the 36 calendar-month averages; all 35 episodes since 1970; the tally sentence;
     the kabupaten differences and their order. In This month on SPI-3 and EDDI-12, in Pattern (dry side) and in
     Driver (Wet only);
   - the map modes' own views, in Pattern on EDDI-12 (October 1997), Driver with Wet only, and How long on SPI-3
     (December 2025). The check covers the heatmap's slot for all 672 months from 1970, every slot's 36-month bars, and
     the two side lines on all 240 bars. It recomputes the trend sentence (Theil-Sen and Mann-Kendall). For Past
     spells it covers the 10 longest, the figures per side, the months per decade, the note and the scatter;
   - How to read this sits below the ENSO section, with its eight paragraphs, and the About sheet points to it;
   - 1965 is not ranked and has no shares; kecamatan outside Buleleng go grey; a kecamatan of another kabupaten falls
     back to the kabupaten.

   It also writes nine PDFs of the Dashboard. On 2026-12-08, with LibreOffice 26.8.3.1, all 114 checks passed. A second argument checks another copy of the spreadsheet instead of the one beside the script.

   **Look at the maps in Calc, not only in the PDFs.** On screen, Calc rounds each column to whole pixels and moves
   each drawing shape by the rounding error of the column the shape starts in. A map 4 columns wide then has units
   that start in different columns, and they slip 1-3 px apart: the land under them shows as slivers between units,
   and fills spill past the coast. PDF and image exports are not affected, so the check can't catch it. Location Maps
   (in the source since 2026-12-07) gives every area a zero-size ring at one shared
   corner, so all of them start at the same point and move together. Seen clean in Calc at 75% and 100% zoom. Details
   in [docs/calc-screen-drift.md](../../../docs/calc-screen-drift.md).

## Limits

- **The maps keep the whole of Bali in view.** They don't zoom to the chosen kabupaten, because a map's extent is
  fixed when it is drawn. Following a cell would need a new Location Maps feature, or a macro.
- **EDDI runs the other way.** Its dry side (high evaporative demand) is positive. The maps, tiles and bars put high
  demand on the brown side, and the 36-month chart keeps EDDI's sign: high demand up, in brown.
- **The file is large** (15.3 MB, about 20 s to open), because the share tables hold every unit, month and slot from
  1970.
- **Shares are whole percent.** The slots of a unit can add up to 101; the dashboard shows 100. The rank and the
  ENSO averages in the In words paragraph also use whole percent, where the site uses the exact area, so a tie or a
  rounding can come out one place or one percent apart from the site.
- **ENSO in the map modes shows one side.** With Dry and wet, the calendar-month chart shows the dry side, where the
  site draws both side by side; Wet only shows the wet side. The site's links (click an episode to go to its peak) are
  not in Calc: change Year and Month instead.
- **Some mode views are this dashboard's own.** The site has no heatmap or 36-month chart, so their mode versions
  are new: the largest-share slot per month, and stacked slot shares. The trend of the annual share is a sentence here, where the site draws it.
  Past spells adds a chart (duration against peak share) and a table per side that the site does not have. The charts
  that switch between the mean and shares scale their own y axis. For the 36-month chart, Calc takes a 100% stack to an
  axis of 120, and the label above 100 is left blank.
- **Two choices are proposals,** not drywet-explorer's: the largest-share colouring of a unit (the site colours cells,
  not units), and grouping the site's 8 patterns into 5 per side.
- **The 1950s and 1960s read too dry.** drywet-explorer flags every month before 1970 because TerraClimate reads drier
  than gauges then (its `docs/method.md`, "Before 1970, everywhere"). So the rank only compares months from 1970 on, as
  drywet-explorer does, and earlier months show "Not ranked". The heatmap still shows them.
- **Kecamatan are small,** so their values rest on few grid cells, and neighbours share border cells.
- **Classes for SPEI** are the SPI classes. drywet-explorer marks that use as proposed.

## Sources

- SPI, SPEI and EDDI: [drywet-explorer](https://bennyistanto.github.io/drywet-explorer/), computed from TerraClimate v1.1 and
  standardised against 1991 to 2020. The area-weighted mean of each unit, its events and their summaries are read from
  the files the site loads. Two things are computed in `export_drywet.py`: the shares of area in `data/` (zonal
  statistics over the site's own cells, all cells touching the unit, weighted by cell area), and the trend (Theil-Sen
  slope and Mann-Kendall p of the annual mean from 1970, as the site computes it in the browser).
- Boundaries: Badan Informasi Geospasial (BIG), kecamatan of 2026-06-01, as packed in Location Maps. The CSV codes are
  Location Maps codes (`ID` + the BPS code). drywet-explorer has no codes for kecamatan, so `export_drywet.py` matches
  them by name inside their kabupaten. All 57 match, and it stops if one does not.
- Classes: WMO-No. 1090, *Standardized Precipitation Index User Guide*, Table 1, for SPI and SPEI; for EDDI, the
  percentile classes of the EDDI User Guide v1.0, as drywet-explorer uses them.

## Files

| File | Role |
|---|---|
| `export_drywet.py` | drywet-explorer `site/data` to `data/` |
| `data/units.csv`, `layers.csv`, `slots.csv` | The 67 units, the 12 layers, and the slots of each map mode, ordered dry to wet |
| `data/means.csv.gz` | Mean of every layer, unit and month from 1950 |
| `data/shares_*.csv.gz` | Share of area (whole percent, empty for 0) in each slot of class, how long, status, pattern and driver, from 1970. Pattern also stores its historical part on its own (`_hd`, `_hw`): it is drawn in the sporadic slots but, as on the site, left out of the dry and wet totals |
| `data/events.csv`, `trend.csv` | Every event of every unit and layer; the trend of every unit and layer |
| `data/enso.csv`, `enso_episodes.csv` | RONI, ONI and phase by month; the 44 El Nino and La Nina episodes |
| `build_dashboard.py` | Builds `bali_drywet_dashboard.ods` from `data/` and the Location Maps packs |
| `check_dashboard.py` | Opens the spreadsheet with Location Maps installed and checks it |
| `dashboard.png`, `dashboard-gerokgak-1997.png` | The pictures above, from the check's PDFs |
