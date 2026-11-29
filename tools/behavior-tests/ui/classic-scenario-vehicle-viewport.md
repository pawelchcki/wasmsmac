# Original Classic Vehicle Data and damage tutorial at 800×600

Two fresh original sessions generate and load the Classic Conquer save, then open Scenario Editor → Edit Unit → Data on the selected Unity Rover. The compact recording uses a physical 800×600 display and stays in MY2169. The target is original unit slot 2 at `(28,22)`, home Bunker 118. The wider Classic Scout record supplies the known command and field labels. [Conquer save](classic-conquer-save-resume.md) · [Wide original Damage Incurred](classic-scenario-edit-damage.md)

| Original input | Measured result |
| --- | --- |
| Scenario Editor activation | Edit Unit starts dimmed. The warning highlights No by default. Selecting Yes and confirming OK enables Edit Unit, paints the editor notice at `[318, 361, 474, 370]`, and opens the terrain toolbox. |
| Edit Unit → Data | Seven unchecked flags and six editor buttons are visible. Vehicle Data includes Damage Incurred, Moves Expended and Year to End Lurking. Their initial values are `0`, `3` and `0`. |
| Draft `05` → Cancel | The damage field paints `05` at `[394, 129, 407, 140]`. Cancel returns to the original unit and reopening reads `0`, `3`, `0`. |
| Draft `05` → OK | The original stores damage 5 on the stationary Rover. Active selection advances to the Scout Patrol, while the Rover paints a yellow map status bar. |
| Select the damaged Rover | A click at `(434,193)` opens the original damage guide, with its pointer drawn to the Rover and Close at `[24, 557, 424, 577]`. Closing exposes the Rover's original red Already Moved readout and yellow 50% at `[66, 529, 86, 536]`. |
| Reread `5` → restore `0` | The same Data panel reads `5`, `3`, `0`. OK on the zero draft restores the green unit and stack bars and one move. Disabling the editor paints the original deactivation notice. |

The native guard checks all seven player slots, six bases, nine units and three selected terrain tiles. The only difference in that projection is the target unit's temporary damage. The actor remains on the same tile and its raw spent movement stays 3. The game’s original guide describes ordinary combat damage when the edited Rover is selected. Its glyph bands and pointer are recorded as actual paint.

The 26 checkpoints index 1,398 viewport rectangles, 468 native map points, and one measured viewport input point. Rectangles are half-open viewport pixels. The case measures the Scenario cascade, consent and focus, editor notices and toolbox, flags, fields and digits, and the guide and affected HUD. The menu and flags use names verified in the wider original recording. The case stops at the deactivation notice on the MY2169 map with the original left menu still open. Scenario scoring, tutorial timing and audio, later turns and healing remain open. Original saves and raw images stay private.

[Case](cases/classic-scenario-vehicle-viewport.json) · [Recorder](classic_scenario_vehicle_viewport_original.py) · [Original observations](observations/smac-gog-classic-scenario-vehicle-viewport.json) · [Asset-free tests](../test_classic_scenario_vehicle_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract with the repository's [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-scenario-vehicle-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_scenario_vehicle_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-vehicle-800-raw' \
  --output /tmp/smac-gog-classic-scenario-vehicle-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_scenario_vehicle_viewport
```
