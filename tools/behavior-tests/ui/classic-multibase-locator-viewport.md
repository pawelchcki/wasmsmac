# Original Classic compact Base Locator with three cities

Two fresh 800×600 Classic sessions load separately produced original Conquer saves. The Base Locator projects three owned Spartan cities from a live world of six cities, nine units and seven factions. The route measures the entire locator panel, every row and control, selection, the Sort Size text, and map or city geometry after closing the panel.

| Original stage | Painted rows in order | Selected city | Camera target |
| --- | --- | --- | --- |
| Open | Bunker 118 (2), Ironholm (3), Sparta Command (5) | Bunker 118 | `(28,22)` |
| Down and Sort Size | Sparta Command (size 2), Ironholm (size 1), Bunker 118 (size 1) | Ironholm | `(28,22)` |
| Sort Distance, then Sort Name | Bunker 118 (2), Ironholm (3), Sparta Command (5) | Ironholm | `(28,22)` |
| Reopen after Cancel | Bunker 118 (2), Ironholm (3), Sparta Command (5) | Ironholm | `(28,22)` |
| Select Sparta Command and confirm OK, then reopen | Bunker 118 (7), Ironholm (3), Sparta Command (0) | Sparta Command | `(22,26)` |
| Sort Distance from Sparta Command | Sparta Command (0), Ironholm (3), Bunker 118 (7) | Sparta Command | `(22,26)` |
| Select Bunker 118 and Zoom | Actual Bunker 118 Resource city view | Bunker 118 | `(30,20)` |

Parenthesized values are the original displayed distances unless labeled size. The compact Sort Name caption appears as `SORT: NA...`. Initially Sort Name and Sort Distance yield the same order. The second distance sort shows an actual change in order after recentering. Cancel preserves the camera and the selected row when reopened. OK recenters the map and Zoom opens the city. The restored map stays centered on Bunker 118 after closing its city window.

The capture guards the saved world at each checkpoint and measures 15 boundaries. Viewport bounds are half-open pixels. City positions are original staggered map coordinates. This route covers the three owned cities in the shipped Conquer setup, one starting camera position and one recentered distance comparison. The observed order of the two size-one cities is specific to this route. Distance calculation and other tie cases remain open. Screenshots and original saves stay private.

[Declared case](cases/classic-multibase-locator-viewport.json) · [Paired observations](observations/smac-gog-classic-multibase-locator-viewport.json) · [Tests](../test_classic_multibase_locator_viewport.py)

Run from the repository root with the [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-multibase-locator-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_multibase_locator_viewport_original.py --assets /path/to/smac-assets --wine /path/to/wine --artifacts /tmp/original-classic-locator' \
  --output /tmp/smac-gog-classic-multibase-locator-viewport.json \
  --timeout 600 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_multibase_locator_viewport
```
