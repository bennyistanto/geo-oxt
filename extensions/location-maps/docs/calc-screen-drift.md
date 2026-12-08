# Map areas slip apart on screen in Calc

Found on 2026-12-07 while building the Bali dry/wet dashboard (`examples/showcase/bali-drywet/`), with LibreOffice 26.8.3.1 on
Windows 11. Notes on how it was measured are in `temp/claims-brainstorm.md` (not in git).

## What you see

In Calc, on screen only, the areas of a thematic map do not meet. Thin slivers of 1-3 px show between neighbouring
units (the land drawn under them shows through, beige for Indonesia), and fills spill past the coast outline. The
slivers grow towards one side of the map.

It is easy to miss:

- **Exports are clean.** PDF and PNG (through `GraphicExportFilter`) draw every shape where it belongs, so the
  automated checks, which look at PDFs, cannot catch it.
- **It depends on where the map sits on screen.** Hiding the row and column headers turned a clean test map into one
  with slivers, and the pattern changes with zoom. A view at 200% that looks clean proves nothing about 100%.
- It is not the renderer (seen with Skia on and with `UseSkia=false`), not the extension (seen in a clean profile without
  Location Maps), and not the saved geometry (identical in files with and without slivers).

## Why

Calc draws cells at whole-pixel column widths, and moves each drawing shape on screen by the rounding error of the
column the shape starts in (the left edge of its bounding box). Shapes that start in different columns move by
different amounts. A map 4 columns wide has units starting in all 4, so neighbours slip apart.

The evidence:

| Test | On screen |
|---|---|
| Dashboard as built, maps 4 columns wide | slivers |
| Same file, each map inside one wide column (same total width) | clean |
| Original columns, every unit given the same bounding-box corner | clean at 75, 100, 110, 140% |
| Map group anchored to a cell instead of the page | no change |

The column rounding is inferred from these tests, not read in LibreOffice's source. Row heights did not show an
effect in these tests, but the fix covers them too.

## The fix

Give every area the same top-left bounding-box corner, so they all start in the same column and row and move
together. A zero-size ring does it: three identical points at the top left of all the areas, added to each one. It has
no area and draws nothing: in a PNG export at 3.8 px/mm, a ring with a 0.35 mm line left no pixel (a scratch test, not kept).

Location Maps does this in `calc.py` since 2026-12-07 (after the 2026.12 `.oxt` was published on 2026-12-06; the version stays 2026.12), for thematic and location maps:

```python
def _shared_corner(later):
    points = [p for item in later for ring in item[2] for p in ring]
    if not points:
        return []
    corner = (min(p[0] for p in points), min(p[1] for p in points))
    return [[corner, corner, corner]]

corner = _shared_corner(later)
for k, (z, slot, rings, key, look) in enumerate(later):
    s = _polygon(doc, page, list(rings) + corner)
```

`later` holds every area and border of the map (units, outlines, neighbouring land), so all of them share the corner.
The box of a location map gets it too, so it stays on the areas under it. Labels are placed from the rings without the
corner, so they do not move.

Recolouring still works (it changes fills, not geometry), and scaling or moving the group afterwards keeps the shared
corner. Maps drawn by the published 2026.12 `.oxt` (release and Extensions site, built before the fix) get the corner the next time they are redrawn, for example by changing a
setting.

Labels, legend boxes and the scale bar still move by their own column's error. A pixel there does not show.

The first version of the fix lived in the Bali dashboard's build script: two rings at the west and north tips of
Bali's outline, added after drawing. It was removed when `calc.py` took over.

## What did not work

- **A grey fill under the units** (the outline filled in the unit border grey): the slivers became uneven heavy grey
  borders, more visible on light fills.
- **Wider unit borders** (0.2 mm instead of 0.1 mm): the slivers are wider than the extra line.
- **Anchoring to a cell**, and earlier guesses (the Default cell style's font, page style, gridlines, the chart, cell
  content): no change. The Default cell style was wrongly named as the cause first, from a 200% view.

## Checking for it

Look at the map in Calc itself at 100% zoom, with the window as the user has it, and zoom into a screenshot of the
borders between units. Then try one other zoom level. Do not rely on exports.

## Checked

On 2026-12-07, LibreOffice 26.8.3.1, Windows 11, test profile without Location Maps installed and `UseSkia=false`:

- Bali dashboard, both maps: clean on screen at 75, 100, 110 and 140% (two-ring version) and at 75 and 100% (the
  `calc.py` version). `check_dashboard.py`: 11 ok.
- Zambia district map from `tests/calc_check.py` (map beside its table, over many default columns): clean at the zoom it
  opened at. Not looked at before the fix, so that map is not proof that ordinary maps had the slivers.
- `tests/calc_check.py`: 11 ok. pytest: 268 passed, 2 skipped.

## Not checked

- Location maps on screen, Writer and Draw (no columns, so probably not affected), XLSX files, other operating systems,
  and Skia on with the fix in place.
