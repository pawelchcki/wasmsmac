# Original Classic Rover movement after the Unity Pod

The GOG Classic game repeats the Monolith and 150-energy supplies openings from their frozen observations. Both routes use the 800×600 viewport and declare seed 1 immediately before confirming End Turn. The original seed input reports 1 from both the runtime and game state. [Original Explore supplies](classic-explore-viewport.md) · [Original Monolith discovery](classic-explore-monolith.md)

| Original checkpoint | Native Rover and painted controls |
| --- | --- |
| Confirm End Turn, then decline Deirdre on channel 6 | MY2170 is already painted. The Rover stays at (28,18) with six movement thirds spent. Close Channel is at `[153,290,644,309]`, and the channel OK is at `[153,340,644,360]`. |
| Dismiss Gaian hostility and the first-contact guide | The separate hostility OK is at `[152,289,646,309]`. The original completes human maintenance, restores two visible moves, and credits one energy. The Gaian Rover is now at (27,17). |
| Reselect the Spartan Rover and press keypad Left | The reselect point `(432,206)` lies in the measured original sprite region. The original Zone of Control guide opens with Close at `[24,557,424,577]`. The Rover remains at (28,18) with zero movement thirds spent. Its raw status word at offset 4 changes from `0x04010000` to `0x04010004`. |
| Close the guide, then press keypad Down and Up | The Rover reaches (28,20) with three movement thirds spent. It returns to (28,18) with six spent. The Monolith branch ends with tile item word `0x10103002`. The supplies branch ends with `0x10101002`. |

Each original route matched in two fresh sessions. The 26 checkpoints include 311 physical viewport rectangles, 754 native map points and 18 physical input points. Each checkpoint records the original camera, all seven faction slots, six cities and nine actors. The returning Rover's last checkpoint measures native arrival and the painted year and treasury. Private pilot frames sometimes continued to show the prior tile caption after arrival. The raw status words are recorded as observed.

[Declared cases](cases/classic-explore-rover-return.json) · [Original recorder](classic_explore_rover_return_original.py) · [Paired evidence](observations/smac-gog-classic-explore-rover-return.json) · [Asset-free checks](../test_classic_explore_rover_return.py)

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-explore-rover-return.json \
  --command 'python3 tools/behavior-tests/ui/classic_explore_rover_return_original.py --assets /path/to/game --wine /path/to/wine --artifacts /path/to/private-directory' \
  --output /path/to/private-directory/rover-return.json \
  --timeout 600 --repeat 2 --jobs 2
```
