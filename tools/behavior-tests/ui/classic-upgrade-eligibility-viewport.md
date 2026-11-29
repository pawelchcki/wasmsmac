# Original Classic stock Upgrade eligibility at 800×600

Two fresh pinned Classic originals generate the verified Conquer save and load it on a physical 800×600 display. All requests occur in MY2169, using stock units and Workshop data. The visited human units are at their observed map coordinates, and the original HUD shows 91 energy credits throughout. [Original Conquer save](classic-conquer-save-resume.md) · [Compact Conquer map](classic-map-viewport.md) · [Separate wide Classic funded upgrade](classic-workshop-individual-upgrade.md)

| Original unit and input | Observed response |
| --- | --- |
| Unity Rover at `(28,22)`, Menu → Action → Upgrade Unit | The unit has one move left and its native spent movement is 3. The original shows a one-line movement warning. The readable portion says it already moved this turn. The right tail is partly obscured by HUD artwork. |
| Unspent Scout Patrol at `(25,23)`, Ctrl+U | The original displays a three-line notice saying there is no prototype of a superior model. The Scout retains its move, location and role. |
| Unspent home Unity Rover at Ironholm `(23,21)`, Menu → Action → Upgrade Unit | The original shows the same three-line notice. The home city menu includes Obliterate Base and Set Home Base. The visible Upgrade Unit row is 14 pixels below the corresponding field row, with Ctrl+U in both. The preceding Hold guide is located and closed through its real control. |
| Unspent field Unity Rover at `(26,20)`, Ctrl+U | The same nominal design shows the same three-line response outside a city. The final observation waits for that notice to clear, leaving the same selected Rover. |

The complete observed projection of seven faction slots, six cities, nine units and three sampled tiles stays equal to the freshly generated Classic save. The checked actor fields include native design, position, movement spent, home, damage and orders. The 14 checkpoints index 452 viewport rectangles and 262 native map points. The record follows each original Action cascade, notice and relevant controls at half-open top-left viewport locations. It covers the shown ordering and responses for the four selected stock actors. Possible eligibility when a stronger prototype exists, affirmative payment, the clipped tail's precise wording, and notice duration remain open for this compact Classic fixture. Raw original frames and saves stay private.

[Case](cases/classic-upgrade-eligibility-viewport.json) · [Recorder](classic_upgrade_eligibility_viewport_original.py) · [Original observations](observations/smac-gog-classic-upgrade-eligibility-viewport.json) · [Asset-free tests](../test_classic_upgrade_eligibility_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract with the repository's [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-upgrade-eligibility-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_upgrade_eligibility_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-upgrade-eligibility-800-raw' \
  --output /tmp/smac-gog-classic-upgrade-eligibility-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_upgrade_eligibility_viewport
```
