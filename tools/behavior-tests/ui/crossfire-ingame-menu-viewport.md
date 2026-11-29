# Original Alien Crossfire gameplay menus at 800×600

Two fresh pinned original Alien Crossfire sessions match at
16 checkpoints on physical 800×600 displays. The seeded Gaian
MY2101 map opens Menu and visits all nine parent headings in
order. Each new heading replaces the previous cascade in place.
The capture measures all 211 visible row slots, including
170 command captions, 136 printed shortcuts and 41 separators.
[Declared case and pilot transcript](cases/crossfire-ingame-menu-viewport.json) ·
[Original observations](observations/smacx-gog-2.0-crossfire-ingame-menu-viewport.json) ·
[Original 1024×768 menu trace](ingame-menu-locations.md)

| Heading | Visible slots | Outer frame at 800×600 | Original row area at 1024×768 |
| --- | ---: | --- | --- |
| Game | 15 | `[139,193,363,405]` | `[140,362,421,662]` |
| HQ | 18 | `[139,211,367,465]` | `[140,380,423,740]` |
| Network | 10 | `[139,229,344,371]` | `[140,398,396,598]` |
| Map | 24 | `[139,247,390,585]` | `[140,1,453,481]` |
| Action | 23 | `[139,265,361,589]` | `[140,1,418,461]` |
| Terraform | 24 | `[139,0,387,338]` | `[140,1,450,481]` |
| Scenario | 34 | `[139,0,372,478]` | `[140,1,427,681]` |
| Edit Map | 36 | `[139,0,406,506]` | `[140,1,475,721]` |
| Help | 27 | `[139,0,361,380]` | `[140,1,416,541]` |

The compact cascade row pitch is 14 pixels. The 1024×768 trace
uses 20 pixels. Terraform, Scenario, Edit Map, and Help touch
the top of the compact viewport. Their first and final glyphs
remain visible. The Map outer frame in this case ends at the
contiguous lower border. The earlier compact zoom measurement
includes surrounding lower HUD paint. All bounds use a top-left
origin and exclusive right and bottom edges.
[Compact Map zoom](crossfire-map-zoom.md)

Each command has separate measured caption and shortcut extents
when both are present. Caption order is checked against the larger
trace. The compact screenshot reads **Toggle map grid**, **Place
Unit "On Alert"**, and **Farm+Solar+Road** with punctuation clarified
from the earlier OCR. The compact shortcut transcription includes
the two printed Edit Map cursor modifier instructions. Terraform
Level's underscore measures `[369,155,376,156]`, one scanline
below its normal row boundary at y155. The pilot transcript pairs
each visible caption and shortcut with a checksum of its original
painted glyph mask. Both fresh recordings independently verify
each mask. Raw pixels remain private.

The active parent heading paints orange. A pointer move over Help's
Index row paints its selected rectangle `[139,1,361,15]`. Moving
to General Concepts shifts the highlight to `[139,15,361,29]`.
Moving away clears the row highlight. Escape dismisses the Help
cascade and keeps the parent with Help highlighted. Clicking the
Menu button then returns to the unchanged map. The route uses
heading clicks, pointer moves, and dismissal inputs.

The recorder checks the same camera target (19, 67), native zoom,
tile pitch and origin, selected Scout, all seven native factions
and treasuries, seven bases and seven units after each input.
The index contains 992 compact viewport rectangles and nine
1024×768 comparison rectangles tagged with their original
viewport size. Command activation and transition timing remain
outside the sampled route. Original assets stay private.

## Re-record

Use the [original capture dependencies](../state_trace/ai-opening-contract.md#capture)
with pinned Wine 11.20, `SMAC_UI_WINDOWS_PYTHON_ROOT`, and the private
audio dependencies from the [compact Audio/Visual trace](crossfire-audio-visual-viewport.md).

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-ingame-menu-viewport.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_ingame_menu_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-ingame-menu-viewport-800' \
  --output /tmp/smac-ingame-menu-viewport-800.json --timeout 420 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_crossfire_ingame_menu_viewport.py'
```
