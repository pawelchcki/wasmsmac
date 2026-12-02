# Original Farm+Solar+Road compound Former order

Two fresh GOG Alien Crossfire processes under Wine 11.20 exercise the same
seed-1 40×80 flat arid map in a physical 1024×768 display. The original
Scenario Editor creates one stock Formers, slot 7/design 1, at Gaia's
Landing (19,67). Its home is the original base slot 0. The recorder
deactivates the editor before using the original `KP_Next` to reach bare
land at (20,68). It holds the Scout at home. No faction or installed
rule records are edited.

In MY2102, the original Menu (60,539) and Terraform heading (27,447) open
the 22-row cascade. The enabled Farm+Solar+Road row at
`[140,250,450,270]` receives one click at (295,260). The measured caption
is `[152,254,274,266]` and the Ctrl+Shift+S glyph is `[356,254,435,266]`.
OCR combines the second plus sign with the adjacent glyph when reading
the whole row. Reading the isolated caption and shortcut recovers both.

| Original boundary | Unit order | Work | Movement spent | Native tile item word |
| --- | ---: | ---: | ---: | --- |
| MY2102 before assignment | 0 | 0 | 0 | `0x101002` |
| MY2102 assigned | 4 | 2 | 3 | `0x101002` |
| MY2103 Farm work | 4 | 4 | 3 | `0x101002` |
| MY2104 Farm work | 4 | 6 | 3 | `0x101002` |
| MY2105 first Farm | 0 | 0 | 3 | `0x109002` |
| MY2106 Solar work | 7 | 2 | 3 | `0x109002` |
| MY2107 Solar work | 7 | 4 | 3 | `0x109002` |
| MY2108 Solar work | 7 | 6 | 3 | `0x109002` |
| MY2109 first Solar Collector | 0 | 0 | 3 | `0x109042` |
| MY2110 first Road | 0 | 0 | 3 | `0x109046` |

The original installs the improvements in Farm, Solar Collector, then
Road order. The field worker remains at (20,68) with its home unchanged.
In MY2108 the original city completes and selects a second Formers,
slot 8 at (19,67). Holding only that new worker changes its native
order to 2. The field worker and tile census remain unchanged by the
Hold. Ordinary Turn Complete inputs use (890,584), inside the measured
`[783,572,1016,595]` control.

The final HUD prints `(FARM+SOLAR+ROAD)` at `[15,698,123,709]`, even
though the sampled native order and work have cleared. The separately
read unit state word remains `0x200`. The terrain pane
paints `FARM, SOLAR`, `COLLECTOR,` and `ROAD` on three measured lines.
The case stops at this first state with all three improvements. Later
movement recovery and composite status removal remain open, along with
already-improved, incompatible and interrupted compound sites.

All 16 checkpoints preserve the seven native factions' world, roster
positions, research and treasuries, plus the city and work-site tile rows.
Complete 1,600-tile censuses and original lossless frames remain private.
The observation includes the census fingerprints, measured controls and
top-left, half-open viewport bounds. Tile and actor points use original
map coordinates.

[Cases](cases/gaian-compound-former.json) ·
[Recorder](gaian_compound_former_original.py) ·
[Original observations](observations/smacx-gog-2.0-gaian-compound-former.json) ·
[Asset-free checks](../test_gaian_compound_former_reference.py)

## Repeat the capture

Use the supported installation, pinned Wine and Windows Python in the
[original capture setup](ai-opening-contract.md#capture). Keep the
artifact directory owner-only and outside the checkout.

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/gaian-compound-former.json \
  --command 'python3 tools/behavior-tests/state_trace/gaian_compound_former_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/original-compound-former-private' \
  --output /tmp/original-compound-former-private/observations.json --timeout 420 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p test_gaian_compound_former_reference.py -v
```
