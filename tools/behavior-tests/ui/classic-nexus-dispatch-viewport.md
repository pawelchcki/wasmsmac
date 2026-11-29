# Original Classic Military Nexus automation on Close at 800×600

Two fresh pinned Classic runs generate the original Conquer save, load a private copy on a physical 800×600 display and match the seven frozen Nexus checkpoints through repeated Automate Units. All three Spartan Unity Rovers have state-word bit `0x200`. Immediately before the real Close input, the declared fixture sets and reads back both original RNG values to 1 while guarding the complete actor world. The scenario and source save stay unchanged. [Original Conquer save](classic-conquer-save-resume.md) · [Frozen activation and cancellation](classic-nexus-automate-viewport.md) · [Separate individual exploration](classic-explore-viewport.md)

| Original input | Observed result |
| --- | --- |
| Click Close with automation active | Rover slot 2 moves from `(28,22)` to `(28,20)`, with movement spent 3→6. Slot 6 moves from `(26,20)` to `(28,18)`, with movement spent 0→6. Both carry native order 24 and first waypoint `(28,18)`. The Operations Director reports manufacturing supplies worth 150 energy. |
| Acknowledge the recovery notice | The HUD treasury goes from 91 to 241 in MY2169. Slot 6 clears its order, slot 2 keeps order 24 at its stopping tile, and the still-automated slot 7 remains at Ironholm with no order. The HUD selects the existing Scout at `(25,23)`. |
| Press Tab twice | The first Tab opens the real Formers solar collector guide. The second returns to the Scout HUD. Slot 7 stays at `(23,21)`, gains order 2 and spends all 6 movement thirds. Its first waypoint stays unset. The other two Rovers retain their locations, spent movement and orders. |

The complete observed world includes all seven faction slots, six bases, nine units and three scenario focus tiles. All three affected Rovers keep `0x200` throughout. The Gaian Unity Rover remains unchanged. The recorder retains the full state words, each actor's first waypoint, seven additional tile checks and the original movement samples around Close. The sampled order places slot 2 at its stopping tile before slot 6 crosses `(26,18)` with 3 movement thirds spent and reaches `(28,18)`.

The five new matching checkpoints index 136 viewport rectangles and 133 native map points. Close occupies `[401,342,647,362]` and the recovery OK occupies `[152,252,646,272]`. In the map return the status bar at the first Rover's stopping tile occupies `[404,122,406,143]`, and the second Rover's sprite markings occupy `[417,105,458,121]`. The Formers guide and its controls are independently located. Rectangles use half-open physical coordinates from the top left. Native positions use the original staggered grid.

This record ends during the same year after all three automated Rovers are processed. Other reward outcomes, additional unit designs, later movement and animation timing remain open. Raw original frames, actor records and saves stay private.

[Case](cases/classic-nexus-dispatch-viewport.json) · [Recorder](classic_nexus_dispatch_viewport_original.py) · [Original observations](observations/smac-gog-classic-nexus-dispatch-viewport.json) · [Asset-free tests](../test_classic_nexus_dispatch_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract with the repository's [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-nexus-dispatch-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_nexus_dispatch_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-nexus-dispatch-800-raw' \
  --output /tmp/smac-gog-classic-nexus-dispatch-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_nexus_dispatch_viewport
```
