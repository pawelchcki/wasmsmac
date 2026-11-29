# Original Classic Group Go To at 800×600

Each pinned Classic run generates the original Conquer save on a separate 1024×768 display, then loads its private copy on a physical 800×600 display. The run repeats and checks all eight compact Go to Home Base checkpoints. This leaves two Spartan Unity Rovers on Ironholm `(23,21)` in MY2169. The source save stays byte-identical. [Original Conquer save](classic-conquer-save-resume.md) · [Compact Classic Go to Home Base](classic-go-home-viewport.md) · [Earlier compact Alien Crossfire travel and Group Go To Cancel](crossfire-ordered-travel.md)

| Original input | Observed result |
| --- | --- |
| Open Menu → Action → Group Go To | The Group Go To row at `[139,391,361,405]` exposes the J shortcut. The picker offers Bunker 118 at distance 4, Ironholm at distance 0 and Sparta Command at distance 3. Ironholm has the initial highlight. |
| Select Sparta Command and Cancel | The highlight and preview change on selection. Cancel closes the picker and restores the Ironholm stack. Every observed actor and first waypoint stays unchanged. |
| Reopen, select Sparta Command and confirm | The picker reopens with Ironholm highlighted. Confirming Sparta Command closes the picker and sets both Rovers' first waypoint to its native tile `(22,26)` with order 24. |
| Read the settled map in MY2169 | Slot 6 moves to `(22,24)` and its spent movement reaches 6 thirds. Slot 7 stays at Ironholm, with 0 movement spent and the same assigned waypoint. Both keep home slot 2. The visible HUD selects the existing Formers at `(24,24)` and shows Sparta Command, Moves: 1 and No Orders. |

Two original runs give identical output across ten checkpoints. The full guard covers all seven faction slots, six bases, nine units and three scenario focus tiles. Read-only first waypoints come from the two signed words at unit record offsets 20 and 28, with each unit's native position and current order checked against the same roster. The three additional map checks cover the Ironholm stack, the newly occupied `(22,24)` cell and the destination. Actor identity distinguishes the Rovers from a unit already on the destination tile. Treasury stays at 91.

The location index lists 477 viewport rectangles and 213 native map points. The picker measurements cover its title and list, all three rows and distance glyphs, all five footer controls, the edge and fixed-color layers of the destination preview, and the painted green preview marker after Sparta Command takes focus. The map checkpoints locate the menu and action rows, the Ironholm caption and selected-unit HUD. Rectangles are half-open in physical top-left display pixels. Native map points use the original 48×48 staggered grid.

The record ends at first dispatch in the same year. Sorting effects, later movement of the waiting Rover, final arrival, and animation positions and timing remain open. Raw original frames and saves stay private.

[Case](cases/classic-group-go-viewport.json) · [Recorder](classic_group_go_viewport_original.py) · [Original observations](observations/smac-gog-classic-group-go-viewport.json) · [Asset-free tests](../test_classic_group_go_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract with the repository's [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-group-go-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_group_go_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-group-go-800-raw' \
  --output /tmp/smac-gog-classic-group-go-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_group_go_viewport
```
