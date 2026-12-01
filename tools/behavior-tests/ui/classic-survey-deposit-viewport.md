# Original Classic Survey Pod mineral deposit at 800×600

Each original run generates the Conquer save, loads an unchanged private copy on a physical 800×600 display, and matches the four opening checkpoints from the frozen Explore Automatically route. Four Tab inputs select the unspent Ironholm Unity Rover at `(26,20)`. Both original RNG inputs are set to 43 and read back immediately before the measured Explore Automatically click. [Original Conquer save](classic-conquer-save-resume.md) · [Frozen Explore route](classic-explore-viewport.md)

| Original input | Observed result |
| --- | --- |
| Click Explore Automatically | The Rover visits `(26,18)` and `(28,18)`, with 3 and 6 movement thirds spent. The map displays a Survey Pod message about abundant minerals at `[167,347,626,358]`. The selected HUD still reads Bunker 118's Rover. |
| Select the moved Rover at physical `(432,110)` | The view recenters on `(28,18)`. Its tile readout shows Minerals Bonus at `[147,479,217,486]` and depicts the mineral icon at `[169,415,210,439]`. The displayed year and treasury remain MY2169 and 91. |

The five tracked cells include the Rover's starting tile, intermediate tile, the mineral deposit and two neighboring cells. At `(28,18)`, the native item word changes from `0x10001000` to `0x10101402` when the survey is reported and stays there after reselection. That word also includes the original actor occupancy, which is independently checked. The recorder verifies all seven faction slots, six cities and nine actors at each step. The other actor positions, city production stock and all rosters stay the same. The Rover keeps its destination waypoint and clears its exploration flag on reselection.

Two fresh originals match across three published checkpoints with 58 viewport rectangles, 73 native map points and one physical input point. Physical rectangles are half-open top-left pixels. Native coordinates denote original staggered map tiles. This case ends at the original map and tile-preview readback. Later extraction, other Survey Pod outcomes and message timing remain open. Original saves, images and native memory bytes stay in private capture directories.

[Case](cases/classic-survey-deposit-viewport.json) · [Recorder](classic_survey_deposit_viewport_original.py) · [Original observations](observations/smac-gog-classic-survey-deposit-viewport.json) · [Asset-free tests](../test_classic_survey_deposit_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract with the repository's [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-survey-deposit-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_survey_deposit_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-survey-deposit-800-raw' \
  --output /tmp/smac-gog-classic-survey-deposit-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_survey_deposit_viewport
```
