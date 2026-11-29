# Original Classic map camera and view cursor at 800×600

Two fresh original Classic runs match at six checkpoints. The original
Conquer save contains seven faction slots, six cities and nine units.
Every checkpoint preserves the saved native world and the source
and target file bytes. The recorder reads the pinned Classic camera
fields and measures the lit cursor and associated original paint.
[Declared case](cases/classic-map-camera.json) ·
[Original observations](observations/smac-gog-2.0-classic-map-camera.json) ·
[Original Classic context menus](classic-map-context-viewport.md)

| Original phase | Native zoom | Camera tile | Top-left tile | Tile pitch |
| --- | --- | --- | --- | --- |
| Loaded map | 0 | (28,22) | (19,13) | 96 × 48 |
| Z zoom in | 2 | (28,22) | (20,14) | 112 × 56 |
| X restores zoom | 0 | (28,22) | (19,13) | 96 × 48 |
| Eastern context menu | 0 | (28,22) | (19,13) | 96 × 48 |
| Move Cursor to Here | 0 | (32,20) | (23,11) | 96 × 48 |
| C | 0 | (32,20) | (23,11) | 96 × 48 |

The pixel origin stays (0,0). Restoring zoom also changes the
sampled Minimap water paint from `[655,472,715,503]` to
`[656,472,715,502]`. The other measured map elements agree with
their opening positions. Right-clicking `(600,164)`
opens the eastern context menu. Clicking Move Cursor to Here at
`(500,173)` moves the camera and opens the tile detail. The HUD
shows Ocean Shelf, depth 844 m and Minerals Bonus at (32,20).
The lower unit detail clears. The original cursor, minimap
viewport outline and Bunker 118 label occupy separate locations.

| Element after Move Cursor to Here | Bounds | Native tile |
| --- | --- | --- |
| Lit view cursor | `[388,194,479,239]` | (32,20) |
| Tile coordinate glyphs | `[194,516,232,525]` | (32,20) |
| Bunker 118 label | `[306,231,367,240]` | (30,20) |
| Minimap viewport outline | `[671,467,743,500]` | |

The index contains 139 painted rectangles and 134 points.
C preserves the shifted native camera and the listed painted
locations in this original route. Viewport bounds use top-left
pixels and exclusive right and bottom edges. The case samples
the lit cursor and leaves its blink timing open. Raw original
screens and save files stay in private capture storage.

## Re-record

Use the pinned [original capture dependencies](../state_trace/ai-opening-contract.md#capture)
with Wine 11.20 and `SMAC_UI_WINDOWS_PYTHON_ROOT`.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-map-camera.json \
  --command 'python3 tools/behavior-tests/ui/classic_map_camera_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-classic-camera-800' \
  --output /tmp/smac-classic-camera-800.json --timeout 600 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_classic_map_camera.py'
```
