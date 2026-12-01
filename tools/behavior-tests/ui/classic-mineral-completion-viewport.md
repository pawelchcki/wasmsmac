# Original Classic mineral-funded Scout Patrol completion at 800×600

Two independent runs regenerate the original Conquer save and load unchanged private copies on a physical 800×600 display. Each run matches the twelve original Unity minerals-cache checkpoints, including the seed 2 Explore command that raised Bunker 118's mineral stock to 9. Both original RNG inputs are set to 1 and read back at the focused ordinary End Turn warning. [Conquer save](classic-conquer-save-resume.md) · [Unity minerals cache](classic-mineral-cache-viewport.md)

| Original input or checkpoint | Observed result |
| --- | --- |
| Select Yes in the Turn Complete warning and click OK | The normal turn begins. The Communications Officer presents Lady Deirdre on channel 6. The HUD already reads MY2170 and 91 energy while Bunker 118 still has 9 minerals and Scout Patrol remains its active project. |
| Close the channel and acknowledge the following notice | The recorded Close the Channel row occupies `[153,290,644,309]`. Its OK reveals the original Gaian hostility notice. Acknowledging that notice completes the remaining turn and adds a Spartan Scout Patrol at Bunker 118. |
| Close the general hints and reopen Bunker 118 | The status pane announces the Governor's Scout Patrol build. The new Scout is selected with one available move and no order. An ordinary double-click at physical `(432,211)` opens the city. Colony Pod is next, with 13 displayed turns, 1 mineral and an empty queue. |

The Scout is original slot 9, design 2, owner 5, home slot 3, at `(30,20)`, with zero damage and spent movement. The selected card occupies `[209,539,274,587]`. The city keeps population 1 and now supports both the existing Rover and the new Scout. Mineral intake displays 002 minus 000, with surplus 002. The treasury reaches 92.

The observer covers all seven faction slots, six cities and all nine or ten units at each of the nine checkpoints. Before the Spartan maintenance completes, the Gaian Rover moves from `(26,14)` to `(27,17)`, Gaia's High Garden gains two minerals, and Virgin Soil and U.N. Health Authority select Colony Pod. The matching readbacks include 159 physical rectangles, 230 native map points and one physical input point.

Viewport rectangles are half-open top-left pixels. Native coordinates denote original staggered tiles. This trace ends in the MY2170 city view. Later Scout orders, Colony Pod completion, exact timing and numeric diplomatic fields remain open. Original frames, saves and memory reads stay private.

[Case](cases/classic-mineral-completion-viewport.json) · [Recorder](classic_mineral_completion_viewport_original.py) · [Original observations](observations/smac-gog-classic-mineral-completion-viewport.json) · [Asset-free tests](../test_classic_mineral_completion_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract under the [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-mineral-completion-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_mineral_completion_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-mineral-completion-800-raw' \
  --output /tmp/smac-gog-classic-mineral-completion-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_mineral_completion_viewport
```
