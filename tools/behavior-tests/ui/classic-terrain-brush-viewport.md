# Original Classic Cross brush roads at 800×600

Two independent pinned Classic originals generate the shipped Conquer save and load it into a fresh process on a physical 800×600 display. The original editor stays in MY2169. The older Classic editor trace supplies the wide menu labels. It records Brush Style selection without painting. [Conquer save](classic-conquer-save-resume.md) · [Wide editor controls](classic-scenario-editor.md) · [Separate single-square coastal elevation](classic-coastal-elevation.md)

- Edit Map → Place Terrain Enhancements opens 15 options. Farm/Kelp Farm starts selected. Road focus and OK activate the Road tile in the editor's tool grid.
- Change Brush Size opens ten rows. The original starts with Single Square selected. Click Cross and OK, then use View movement from the selected Unity Rover to put the cursor on land tile `(27,19)`.
- Place at Cursor adds Road to exactly five cells, `(26,18)`, `(28,18)`, `(27,19)`, `(26,20)`, and `(28,20)`. The existing Rover at `(26,20)` remains in place. The original Road map paint changes within `[241,117,519,173]`, while the tile thumbnail and description initially show the earlier state. An east and return cursor movement exposes the Road caption and the changed thumbnail at `[164,419,212,442]`. The east tile `(29,19)` lies outside the footprint.
- Remove at Cursor restores the five primary native item words and the measured map paint. The HUD retains the Road caption until the same east and return refresh. Reopening Change Brush Size shows Cross still selected. Confirm Single Square, reopen to verify that focus, Cancel, and deactivate the editor.

The guarded native census reads 1,152 valid cells with 44 bytes per cell on every checkpoint. Placement only changes the primary item word and seven secondary words on the five named cells. Each secondary word adopts that cell's primary value, including its Road bit. Removal restores the primary item values and clears the Road bit in the secondary fields as well. Those secondary fields still reflect the refreshed item state, so removal leaves a difference from the opening native tile data in those fields alone. The secondary words are reported by observed order without asserting their effects on faction visibility or AI. The saved source bytes, all seven faction actor rosters, all six city production records, and all nine unit positions and orders stay unchanged in the observed projection.

The road-paint comparison excludes the blinking cursor highlight at `[335,120,432,169]`. The surrounding map patch and the tile thumbnail are sampled separately. The 31 checkpoints index 1,392 viewport rectangles and 847 map points. The viewport trace measures the scenario warning, the compact Edit Map cascade, the full feature and brush selectors with focus and controls, the active editor tool, and the map and HUD paint. Rectangles are half-open, top-left viewport pixels. Native positions use staggered map tiles with x/y and measured tile offsets. This case covers one Road brush operation on observed land, including one occupied tile. Drag painting, other brush modes, different terrain or starting road patterns, changes in fog behavior, and saving edits remain open. The original capture images and saves stay private.

[Case](cases/classic-terrain-brush-viewport.json) · [Recorder](classic_terrain_brush_viewport_original.py) · [Original observations](observations/smac-gog-classic-terrain-brush-viewport.json) · [Asset-free tests](../test_classic_terrain_brush_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract with the repository's [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-terrain-brush-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_terrain_brush_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-terrain-brush-800-raw' \
  --output /tmp/smac-gog-classic-terrain-brush-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_terrain_brush_viewport
```
