# Original Classic Hive Security Nexus at 800×600

Two freshly isolated original sessions reproduce the Dogpile opening through the first active Hive map. Headquarters opens the Hive Security Nexus at MY2251 on a physical 800×600 display. The compact report shows six rows at a time. The recorded pages together show eleven designs. [Compact Dogpile opening](classic-hotseat-dogpile-viewport.md) · [Wide Classic Gaian Nexus](classic-military-nexus.md)

| Original action | Compact observation |
| --- | --- |
| Open Military Command Nexus | The Headquarters row is at `[140, 378, 367, 392]`. The Nexus opens on All Units with no selected row. |
| Select Probe Team and scroll Down | Probe Team's initial selected row is at `[81, 129, 719, 170]`. One Down shifts it to the second visible row. Later Down inputs scroll it off the page. |
| Change filter | Land shows six designs, Naval one, Air two, and Non-Combat two. Probe Team appears selected under Non-Combat. Returning to All restores the original page with Probe Team selected. |
| Select All and scroll | Select All at `[564, 432, 787, 452]` highlights the visible rows and the later designs when they come into view. The last page contains only AAA Plasma Garrison. Further Down preserves that row and the thumb at `[740, 270, 758, 288]`. One Up restores AAA Missile Cruiser above it. |
| Close | The original returns to the same MY2251 map with 449 energy and the selected Probe Team at `(20,42)`. |

The report's active counts agree with all 24 native Hive units. The same original report paints `245 Prod` on Scout Patrol and `24-254-0` for All Units. Those displayed production values are preserved as report observations. The native guard checks the earlier Dogpile projection across all seven faction slots, 2,048 tiles, 21 bases and 64 units at each checkpoint.

The 18 checkpoints index 1,277 viewport rectangles and 2,135 native map points. The record measures half-open viewport rectangles for the original menu, report panes and captions, design rows and selection, name and role glyphs, count columns, flag and sprite paint, filter labels and tallies, scrollbar controls, selected Nexus icon, automation controls, and footer. Controls for automation, order cancellation and Datalinks are located. Their activation, the source of the production figures, and later turns remain open. Original frames stay private.

[Case](cases/classic-military-nexus-viewport.json) · [Recorder](classic_military_nexus_viewport_original.py) · [Original observations](observations/smac-gog-classic-military-nexus-viewport.json) · [Asset-free tests](../test_classic_military_nexus_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract with the [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-military-nexus-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_military_nexus_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-nexus-800-raw' \
  --output /tmp/smac-gog-classic-military-nexus-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_military_nexus_viewport
```
