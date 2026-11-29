# Original Classic Support From Here at 800×600

Each pinned Classic run generates the Conquer save in an isolated original, loads its private copy on a physical 800×600 display and checks the previously observed map and all-player state. In MY2169, four Tab inputs select the unspent Ironholm Unity Rover. Two ordinary Right inputs move slot 6 from `(26,20)` through `(28,20)` to Bunker 118 `(30,20)`. Spent movement rises from 0 to 3 to 6 thirds. The arrival HUD switches to the other Rover at `(28,22)`. Bunker 118's city window separately shows the arriving Rover under Units Present, while Ironholm still supports it. [Original Conquer save](classic-conquer-save-resume.md) · [Compact Go to Home Base](classic-go-home-viewport.md) · [Separate wide Scout rehome](classic-home-transfer.md)

| Original input | Observed result |
| --- | --- |
| Select the stationed Rover in Bunker 118 | The city displays its existing Ironholm home, Already Moved and No Orders. Its context menu adds Support From Here and Zoom to Home Base. |
| Choose Zoom to Home Base | The original opens Ironholm with Support selected. Ironholm displays three supported units, mineral flow `002-001`, surplus `+001` and a three-turn Scout Patrol estimate. |
| Return to Bunker 118 and choose Support From Here | The command immediately closes the popup and changes the native home from slot 2 to slot 3. The Rover stays stationed at Bunker. Bunker's visible roster grows from one to two with the same `001-000` flow and nine-turn estimate. |
| Reopen the stationed-unit context, then close it | The local context keeps Activate Unit, Sleep / Board Transport, Hold and Disband. Support From Here and Zoom to Home Base disappear. Escape resumes the updated Bunker Support view. |
| Reopen Ironholm with its original map control | Its original roster now shows two units, with `002-000` mineral flow and `+002` surplus. The Scout Patrol estimate drops to two turns. Its resident Rover stays stationed there. |

All seven faction slots, six bases, nine units and three scenario focus tiles are included in the observed native projection. Before assignment, the old and new bases' supported slots are `[1,6,7]` and `[2]`. After assignment they are `[1,7]` and `[2,6]`. Movement, home and the corresponding support rosters are the only changed fields in that projection. Both cities keep their projects and mineral stock of 6 at Ironholm and 0 at Bunker. Treasury remains 91. The physical tile checks follow the two cities and the two field tiles during the route. The original source save stays byte-identical.

Two fresh originals match all 18 checkpoints. The location index lists 519 viewport rectangles, 403 native map points and seven physical input points. The measured compact city panes and controls include the Resource and Support tabs, queue slots, production and mineral glyphs, visible roster icons and the stationed Rover. The original Support From Here row occupies `[269,529,418,543]`. The Zoom to Home Base row occupies `[269,543,418,557]`. Rectangles use half-open physical display pixels from the top left. Actor and tile positions use the original 48×48 staggered grid.

This case ends during the same mission year. It observes the displayed mineral flow and production estimate immediately, while later upkeep, resulting production completion, reversing the transfer and save/load of the new home remain open. Raw original screenshots and saves stay private.

[Case](cases/classic-support-transfer-viewport.json) · [Recorder](classic_support_transfer_viewport_original.py) · [Original observations](observations/smac-gog-classic-support-transfer-viewport.json) · [Asset-free tests](../test_classic_support_transfer_viewport.py)

## Reproduce

Use the pinned version, Wine, Xvfb, xdotool, ImageMagick and Tesseract with the repository's [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-support-transfer-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_support_transfer_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-support-transfer-800-raw' \
  --output /tmp/smac-gog-classic-support-transfer-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_support_transfer_viewport
```
