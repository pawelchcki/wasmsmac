# Original Classic three-city browsing at 800×600

Two fresh runs of the original Classic Conquer scenario match at 13
checkpoints, including two matched source checkpoints. The route
replays the frozen map and Base Locator opening and uses the actual Zoom
button to open Bunker 118. It measures the city titles, arrows, tabs, pane
bounds and original close control. Each step compares the native world
to the matched source, including its seven factions, six bases and nine
units. The source and target save bytes stay unchanged.
[Original three-city Locator](classic-multibase-locator-viewport.md)

| Original action | Viewed city | Selected tab |
| --- | --- | --- |
| Zoom from Base Locator | Bunker 118 at (30,20) | Resource |
| Support, then Next | Ironholm at (23,21) | Support |
| Next | Sparta Command at (22,26) | Support |
| Psych, then Next | Bunker 118 at (30,20) | Psych |
| Previous three times | Sparta Command, Ironholm, Bunker 118 | Psych on all three |
| Previous once more | Sparta Command at (22,26) | Psych |

Even when the visible city is Sparta Command, the native map camera
remains at Bunker 118. The original OK control closes the city and the
map shows Bunker 118 under the same camera. Both arrow sequences wrap
within the three owned cities. This trace measures the fixed 800×600
layout at settled checkpoints. Opening a different source city,
keyboard navigation and intermediate transition timing remain open.

| Original element | Measured viewport bounds |
| --- | --- |
| Previous Base arrow | `[269,417,287,450]` |
| Next Base arrow | `[514,417,532,450]` |
| Sparta Command city title | `[302,424,501,442]` |
| Bunker 118 map caption after OK | `[402,231,463,240]` |

The location index returns 277 rectangles and 82 points. Viewport
coordinates use unscaled pixels with a top-left origin and exclusive
right and bottom edges. Raw captures and saves stay private.
[Declared case](cases/classic-city-cycle-viewport.json) · [Paired original observations](observations/smac-gog-classic-city-cycle-viewport.json) · [Tests](../test_classic_city_cycle_viewport.py)

Run from the repository root using the [original capture dependencies](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-city-cycle-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_city_cycle_viewport_original.py --assets /path/to/smac-assets --wine /path/to/wine --artifacts /tmp/original-classic-city-cycle' \
  --output /tmp/smac-gog-classic-city-cycle-viewport.json \
  --repeat 2 --timeout 540 --jobs 1
PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_city_cycle_viewport
```
