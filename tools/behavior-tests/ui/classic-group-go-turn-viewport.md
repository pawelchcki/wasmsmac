# Original Classic Group Go To through the next turn at 800×600

Two fresh pinned Classic runs regenerate the original Conquer save and load it on a physical 800×600 display. Each run repeats all eight Go to Home Base and ten Group Go To checkpoints. This leaves two Spartan Unity Rovers assigned to Sparta Command `(22,26)` in MY2169. Slot 6 has already moved from Ironholm `(23,21)` to `(22,24)` and spent its movement. Slot 7 still waits at Ironholm. [Original Conquer save](classic-conquer-save-resume.md) · [Same-year Group Go To dispatch](classic-group-go-viewport.md)

The scenario and its saved copy stay unchanged. Immediately before confirming the focused original End Turn warning, the declared fixture sets and reads back both original RNG values to 1. The compact seed helper verifies the original executable and 800×600 client. The recorder guards the complete actor world around seeding before the ordinary OK input. Private unseeded repeats reached the same group-Rover endpoints with differing Gaian activity at the year boundary.

| Original input | Observed result |
| --- | --- |
| Click Turn Complete | The Operations Director asks about units that have yet to move. Cancel is highlighted. Both assigned Rovers and every other observed actor stay where they were. |
| Select Yes, End the Turn and click OK | The genuine ordinary turn reaches MY2170 with 92 energy, up from 91. The original HUD selects the unspent Bunker Rover at `(28,22)`. Both group orders remain 24 and both group Rovers have zero spent movement. |
| Press Tab twice | The original selects the Scout at `(25,23)`, then displays the Formers solar collector guide. Both Rovers still carry their pending orders. |
| Press Tab a third time | Slot 6 reaches Sparta Command, spends one movement third and clears its active order. The original presents the Rover guide over the map. Slot 7 remains pending at Ironholm. |
| Press Tab a fourth time | Slot 7 reaches the same base, spends three movement thirds and clears its active order. The game shows an Ironholm Unity Rover with one move and No Orders at Sparta Command. A preexisting Scout and both Rovers occupy the destination tile. |

The two arriving Rovers keep home slot 2 and native first waypoint `(22,26)`. The observed movement checkpoints track tile presence at Ironholm, the first Rover's MY2169 stopping cell and Sparta Command. At the ordinary year boundary the Gaian Rover moves from `(26,14)` to `(27,17)`. Virgin Soil and U.N. Health Authority switch from Scout Patrol to Colony Pod. All seven faction slots, six cities, nine units, and each measured first waypoint and tile flag are included in the observed projection. During the new-year selection cycle the two group Rovers are the only actors with observed changes. The original input save stays byte-identical.

The eight matching checkpoints index 130 viewport rectangles and 188 native map points. The Turn Complete button occupies `[559,405,792,428]`, the Yes option `[240,186,557,205]`, and the final painted selected Rover card `[209,539,274,587]`. The record also measures the warning body, both guide panes and controls, the active-unit HUD and the final Sparta Command caption. Rectangles are half-open physical pixels from the top left. Native points are in the original staggered grid.

This record covers the ordinary turn boundary and the two settled arrivals during unit selection. Intermediate motion within either Tab input, tutorial pointer position and timing, other routes and further turns remain open. Original frames, runtime and saves stay private.

[Case](cases/classic-group-go-turn-viewport.json) · [Recorder](classic_group_go_turn_viewport_original.py) · [Compact seed helper](classic_group_go_turn_seed_win.py) · [Original observations](observations/smac-gog-classic-group-go-turn-viewport.json) · [Asset-free tests](../test_classic_group_go_turn_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract with the repository's [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-group-go-turn-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_group_go_turn_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-group-turn-800-raw' \
  --output /tmp/smac-gog-classic-group-go-turn-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_group_go_turn_viewport
```
