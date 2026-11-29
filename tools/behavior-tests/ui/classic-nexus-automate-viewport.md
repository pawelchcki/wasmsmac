# Original Classic Military Nexus Automate Units at 800×600

Two fresh pinned Classic runs generate the original Conquer save, load a private copy on a physical 800×600 display and match the frozen loaded map. Headquarters opens the Spartan Security Nexus in MY2169 with 91 energy. The report shows one Formers, two Scout Patrols and three owned Unity Rovers. The active counts agree with the observed native Spartan roster. [Original Conquer save](classic-conquer-save-resume.md) · [Compact stock map](classic-map-viewport.md) · [Nexus travel-order cancellation](classic-nexus-cancel-orders-viewport.md)

| Original input | Observed result |
| --- | --- |
| Select Unity Rover in All Units | The third row gains its green outline at `[81,129,719,170]`. The three active Rovers and their map fields stay unchanged. |
| Click Automate Units | Only owned Rover slots 2, 6 and 7 gain state-word bit `0x200`. Their tiles are `(28,22)`, `(26,20)` and `(23,21)`. The Gaian Unity Rover at `(26,14)` stays unchanged. |
| Click Automate Units again | All collected actor fields and state words match the first activation. The Unity Rover row remains selected. |
| Click Cancel Orders and then Close | Cancel clears the bit on all three Rovers. Every sampled unit record returns to its initial bytes before Close. The original returns to the same selected Rover at `(28,22)`. |

The recorder compares all nine 52-byte unit records against the initial bytes within each run. Only the stated bit at state-word offset 4 changes while automation is active. The normalized fixture retains every live actor's state word and separately checks first waypoints, the four Rover tiles, seven faction slots, six bases and three scenario focus tiles. The active order byte and spent movement stay fixed during this route. The original input save stays byte-identical. The restored map keeps the starting HUD and anchors. Its minimap water paint bounds change from `[655,472,715,503]` to `[656,472,715,502]`.

The nine matching checkpoints index 506 viewport rectangles and 200 native map points. Automate Units occupies `[564,454,787,474]`, Cancel Orders `[564,476,787,496]`, and Close `[401,342,647,362]`. The report geometry also covers the panes, design rows, flags, sprites, five filters, count columns, report icons and footer. Viewport rectangles use half-open physical coordinates from the top left. Native map positions use the original staggered grid.

This case ends after canceling automation in the report and returning to the map. Subsequent unit movement with automation still enabled, other unit designs, and later turns remain separate observations. Raw frames, complete unit records and saves stay private.

[Case](cases/classic-nexus-automate-viewport.json) · [Recorder](classic_nexus_automate_viewport_original.py) · [Original observations](observations/smac-gog-classic-nexus-automate-viewport.json) · [Asset-free tests](../test_classic_nexus_automate_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract with the repository's [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-nexus-automate-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_nexus_automate_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-nexus-automate-800-raw' \
  --output /tmp/smac-gog-classic-nexus-automate-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_nexus_automate_viewport
```
