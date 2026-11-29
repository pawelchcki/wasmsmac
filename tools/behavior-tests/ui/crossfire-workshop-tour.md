# Original Alien Crossfire compact Design Workshop tour

Two fresh sessions per route exercise the genuine Workshop Tour at 800×600.
One follows all seventeen lesson pages and the other clicks End Tour on the
first page. Both locate Tour and Continue in the opening offer. The pages
explain chassis, weapons, armor, reactors, abilities, mineral costs, combat
statistics, stored designs, roster navigation, presets, and each editor action.

| Observed page | Tour frame | Continue control |
| --- | --- | --- |
| First lesson | [6, 391, 442, 587] | [24, 557, 222, 577] |
| Fourth lesson | [356, 391, 792, 587] | [374, 557, 572, 577] |
| Eighth lesson | [12, 0, 442, 168] | [24, 138, 222, 158] |
| Ninth lesson | [12, 0, 442, 151] | [24, 121, 222, 141] |
| Tenth lesson | [356, 0, 788, 167] | [374, 137, 572, 157] |

Three lessons reach the top edge. The observer measures each visible
message line, button face and glyph. It fingerprints the rendered message
ink and verifies each actual Continue input against the preceding control.
The top-left coordinate system uses exclusive right and bottom edges.

The final Continue and the early End Tour both return to the stock Scout
Infantry draft at eight minerals. Done closes the editor. Reopening it in
the same game goes straight to the editor. The trace reads all seven factions,
their treasuries, bases and units at every step. It also guards saved designs
and production queues through both routes. The guide's moving pointer and
preview animation remain in private frames. The public trace measures the
stable lesson and editor geometry.

[Cases](cases/crossfire-workshop-tour.json) ·
[Original observations](observations/smacx-gog-2.0-crossfire-workshop-tour.json)

## Re-record

Use the original assets and Windows Python helper from the
[original compact Workshop](crossfire-workshop-viewport.md).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-workshop-tour.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_workshop_tour_original.py --assets /path/to/original --wine /path/to/wine --artifacts /tmp/smac-compact-workshop-tour-raw' \
  --output /tmp/smac-compact-workshop-tour.json --repeat 2 --jobs 1 --timeout 600
python3 -m unittest discover -s tools/behavior-tests -p 'test_crossfire_workshop_tour.py'
```
