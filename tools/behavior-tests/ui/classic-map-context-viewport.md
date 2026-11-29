# Original Classic map context menus at 800×600

The pinned original Classic executable repeats this route twice from
freshly recreated Conquer saves. The compact original opens all five
context menus and follows Zoom to Base. The native save projection
captures seven factions, six cities and nine units at each checkpoint.
The source and target save bytes remain intact.
[Declared case](cases/classic-map-context-viewport.json) ·
[Original observations](observations/smac-gog-2.0-classic-map-context-viewport.json) ·
[Original compact saved map](classic-map-viewport.md)

| Invocation | Input pixel | Menu body | Rows |
| --- | --- | --- | --- |
| East of Bunker 118 | `(600,164)` | `[399,166,601,320]` | 11 |
| Far east near the viewport edge | `(770,246)` | `[569,248,771,402]` | 11 |
| Active Unity Rover sprite | `(431,192)` | `[432,194,634,376]` | 13 |
| Other visible rover sprite | `(337,159)` | `[338,161,540,329]` | 12 |
| Bunker 118 | `(527,158)` | `[528,160,730,426]` | 19 |

Both eastern invocations open their menus to the left of the pointer.
The active rover menu includes Action and Activate Unit Here. The
other rover menu includes Activate Unit Here. Bunker 118 exposes
Zoom to Base, Change Production, Hurry Scout Patrol and four
Governor focus choices. The observations record the painted body,
outer frame, 14-pixel rows, separators and separate shortcut glyphs.

Escape dismisses the map popups. The capital Zoom to Base row
opens Bunker 118 at native tile (30,20) with Resource selected.
The location trace includes the original city panels, Resource,
Support, Psych, queue rows and the OK face at `[410,354,588,374]`.
Clicking that face restores the compact Unity Rover map.
The complete observed world agrees from the initial load through
the final map.

The index contains 381 painted rectangles and 223 points. Bounds
use top-left physical pixels and exclusive right and bottom edges. The route covers the five sampled menu contexts and the real
city transition. Other menu commands and native Classic camera fields
are outstanding. Raw original screens and assets stay in private
capture storage.

## Re-record

Use the pinned [original capture dependencies](../state_trace/ai-opening-contract.md#capture)
with Wine 11.20 and `SMAC_UI_WINDOWS_PYTHON_ROOT`.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-map-context-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_map_context_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-classic-context-800' \
  --output /tmp/smac-classic-context-800.json --timeout 600 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_classic_map_context_viewport.py'
```
