# Original Alien Crossfire Standard and Full Zoom at 800×600

Two fresh pinned original Alien Crossfire sessions match at
13 checkpoints on physical 800×600 displays. The seeded Gaian
MY2101 opening uses the same 40×80 stock map and seven-player
state as the relative zoom trace. The recorder clicks all four
named preset rows in the original Map submenu.
[Declared case](cases/crossfire-map-zoom-presets.json) ·
[Original observations](observations/smacx-gog-2.0-crossfire-map-zoom-presets.json) ·
[Relative zoom baseline](crossfire-map-zoom.md)

| Original command | Click | Native zoom | Tile pitch | Native top-left tile | Pixel origin |
| --- | --- | --- | --- | --- | --- |
| Standard Zoom In at startup | (198, 311) | 0 | 96 × 48 | (10, 58) | (0, 0) |
| Standard Zoom Out | (202, 325) | −6 | 64 × 32 | (6, 54) | (0, 0) |
| Full Zoom In | (183, 339) | 16 | 200 × 100 | (14, 62) | (0, 0) |
| Full Zoom Out | (187, 353) | −14 | 8 × 4 | (38, 4) | (320, 113) |
| Standard Zoom In after Full Zoom Out | (198, 311) | 0 | 96 × 48 | (10, 58) | (0, 0) |

Each command closes the Map submenu and keeps the parent
menu open. Reopening Map yields the same measured row positions
at all sampled zoom levels. The final Menu click closes the
parent. The original camera target, city, and Scout stay on
(19, 67), and the active native unit remains 0.

## Painted world

| View | City name | Scout highlight | Lower World Map frame |
| --- | --- | --- | --- |
| Startup | `[392,235,473,246]` | `[423,177,436,204]` | Absent |
| Standard Zoom In | `[392,235,473,246]` | `[423,177,436,204]` | `[615,518,723,545]` |
| Standard Zoom Out | `[381,221,451,230]` | `[408,181,417,195]` | `[591,512,747,549]` |
| Full Zoom In | `[460,288,541,299]` | `[478,167,505,223]` | `[639,524,693,539]` |
| Full Zoom Out | Absent | Absent | Absent |

The startup Standard Zoom In refreshes the World Map frame
while holding the same camera fields and main-map anchors.
Full Zoom In brings the terrain to both horizontal edges of
the map area sampled beside the parent menu. Full Zoom Out
paints an isolated main grid at `[316,111,481,266]`, the
visible arid patch at `[390,232,420,247]`, and a 4×4 green
marker at `[404,236,408,240]`. The normal labels and white
Scout highlight are absent at this preset. Both native actors
remain at tile byte offset 59,356. The lower HUD keeps the
visible tile readout `(19, 67)`. Standard Zoom In restores
the initial main-map paint and the usual lower World Map frame.
[Compact World Map and Detail Map](crossfire-minimap-viewport.md)

Bounds use top-left viewport pixels and exclusive right and
bottom edges. The index contains 642 viewport rectangles and
13 native rectangle records. Main-scene geometry is sampled
when the child menu is closed, and the lower World Map stays
measured throughout. Every checkpoint guards all seven native
factions and treasuries, seven bases, seven units, and the
active Scout. The record covers this preset sequence at the
stock camera target and excludes alternate start tiles, other
display sizes and transient animation timing. Original files
and raw frames remain private.

## Re-record

Use the [original capture dependencies](../state_trace/ai-opening-contract.md#capture)
with pinned Wine 11.20, `SMAC_UI_WINDOWS_PYTHON_ROOT`, and the private
audio dependencies from the [compact Audio/Visual trace](crossfire-audio-visual-viewport.md).

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-map-zoom-presets.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_map_zoom_presets_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-map-zoom-presets-800' \
  --output /tmp/smac-map-zoom-presets-800.json --timeout 420 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_crossfire_map_zoom_presets.py'
```
