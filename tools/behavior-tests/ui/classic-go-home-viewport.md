# Original Classic Go to Home Base at 800×600

Two independent pinned Classic runs each generate the original Conquer save and load its private copy on a physical 800×600 display. Four ordinary Tab inputs select the unspent Spartan Unity Rover at `(26,20)`. The actor already has Ironholm `(23,21)` as home. [Original Conquer save](classic-conquer-save-resume.md) · [Separate wide Classic home transfer](classic-home-transfer.md) · [Compact Alien Crossfire home travel](crossfire-ordered-travel.md)

| Original input | Observed result |
| --- | --- |
| Open Menu → Action from the field | The original Go to Home Base command exposes Shift+G. The selected Rover shows two moves, no orders and home Ironholm. |
| Choose Go to Home Base | The Rover reaches Ironholm in MY2169. Native movement spent changes from 0 to 4 thirds. The HUD shows `0 2/3` moves and No Orders. The Ironholm stack shows the arriving Rover selected, the resident Rover and the city population marker. |
| Reopen Action at Ironholm | Set Home Base appears with Ctrl+H, in place of the field Go to Home Base. The original base-local Action cascade also exposes Obliterate Base. |
| Choose Set Home Base at the existing home and close Menu | The live rover retains home slot 2, the same location, remaining movement and order. The visible selected card remains unchanged. |

The observed projection covers all seven faction slots, six cities, nine units and three sampled tiles. The only changed actor fields are the moving Rover's coordinates, tile record offset and spent movement. The read-only samples around the original click observe `(26,20)` → `(24,20)` with order 24 and movement spent 3 → `(23,21)` with order 0 and movement spent 4. The full actor guard applies at the settled checkpoints. The original tile flags show the field loses its unit marker and the city remains occupied. The private source save stays byte-identical. The eight checkpoints index 317 viewport rectangles and 168 native map points. Half-open rectangles locate both commands, their text and shortcuts, the map base caption and selected-unit HUD, and the final stack controls. Native actor points use staggered map coordinates.

This case covers one stock land Rover returning to its already assigned home, followed by reaffirming that home. It records the settled origin and destination plus the sampled occupied intermediate tile. Exact timing, transient native coordinates during movement, alternate route selection, later turns, assigning a different home, and raw original frames and saves remain outside this record.

[Case](cases/classic-go-home-viewport.json) · [Recorder](classic_go_home_viewport_original.py) · [Original observations](observations/smac-gog-classic-go-home-viewport.json) · [Asset-free tests](../test_classic_go_home_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract with the repository's [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-go-home-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_go_home_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-go-home-800-raw' \
  --output /tmp/smac-gog-classic-go-home-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_go_home_viewport
```
