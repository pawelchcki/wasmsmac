# Original Classic compact Warning and Map Preferences at 800×600

Two fresh original Classic sessions match at 13 checkpoints.
Each recreates and loads the same Conquer save. The trace records
seven faction slots, six cities and nine units, the native camera
and both private save copies throughout.
[Declared case](cases/classic-compact-map-preferences.json) ·
[Original observations](observations/smac-gog-2.0-classic-compact-map-preferences.json) ·
[Original 1024×768 Warning and Map Preferences](classic-map-preferences.md)

## Warning pages

Ctrl+W opens the first Warning page at the top edge. The panel
occupies `[73,0,773,386]`. The original paints 13 checkboxes
on the first page. More at `[306,360,520,378]` opens four
further warnings for starvation, mineral and energy shortages,
and random events. Back uses the same face and restores the
first page. The trace measures button faces, glyphs, all 17
warning labels and their original checkbox paint.

## Map captions

Map Preferences paints eight controls. The Show Base Names
checkbox paints at `[306,109,324,127]` when checked and
`[307,110,323,126]` when cleared. Clicking it and choosing Cancel leaves the
three sampled city names and both sampled production captions
on the map. Reopening still shows the checkbox selected.

Clearing the checkbox and clicking OK removes those captions.
The next Map Preferences dialog shows it cleared. Show Production
with Base Names stays checked. Selecting Show Base Names again
and clicking OK restores all five measured captions.

| Original caption | Native city tile | Restored bounds |
| --- | --- | --- |
| Bunker 118 | (30,20) | `[498,183,559,192]` |
| Bunker 118 production | (30,20) | `[478,197,577,208]` |
| Ironholm | (23,21) | `[169,211,216,220]` |
| Ironholm production | (23,21) | `[142,225,241,236]` |
| Sparta Command | (22,26) | `[97,331,193,342]` |

The index contains 378 painted rectangles and 294 points. The camera
remains on (28,22). The visible original Unity Rover,
year and energy remain present. The trace stores absolute physical
viewport bounds with exclusive right and bottom edges. Additional
map options, the clipped objective annotation and persistence
across a cold start remain outside this case. Raw original frames
and game files stay private.

## Re-record

Use the pinned [original capture dependencies](../state_trace/ai-opening-contract.md#capture),
Wine 11.20 and `SMAC_UI_WINDOWS_PYTHON_ROOT`.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-compact-map-preferences.json \
  --command 'python3 tools/behavior-tests/ui/classic_compact_map_preferences_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-classic-map-prefs-800' \
  --output /tmp/smac-classic-map-prefs-800.json --timeout 600 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_classic_compact_map_preferences.py'
```
