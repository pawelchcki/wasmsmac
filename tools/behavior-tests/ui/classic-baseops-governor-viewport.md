# Original Classic Base Operations Governor commands at 800×600

Two fresh pinned Classic runs generate the original Conquer save, load a private copy on a physical 800×600 display and match the frozen Spartan Base Operations report. The report starts on Production and Governor in MY2169. Its three visible cities are Sparta Command, Ironholm and Bunker 118. [Original Conquer save](classic-conquer-save-resume.md) · [Compact report icons](classic-report-icons.md) · [Wide Advanced Governor scope](classic-governor-base-scope.md)

| Original input | Observed result |
| --- | --- |
| Select Ironholm's report row | Only Ironholm gains the green row outline. The Base Locator shows the white outline at `[655,470,727,503]`. Ironholm still displays Scout Patrol. |
| Click Set to Build | The report paints Build and Recycling Tanks on Ironholm's row. Its native Governor word changes from `0x80dfbe01` to `0x84dfbe01`, and the signed current project changes from `2` to `-3`. |
| Click Turn Governor Off | Ironholm shows Governor Off while Recycling Tanks remains current. Its native Governor word becomes `0x04dfbe01`. The two other Spartan city rows stay unselected. |
| Close the report and open Ironholm from the original map | The map paints the Recycling Tanks project at Ironholm. The city shows Recycling Tanks, a 30-turn estimate, `002-001` mineral flow and `+001` surplus. Native stock stays at 6. |

The recorder reads the Governor word at byte 56 and the signed project at byte 80 of all six original 304-byte base records. The two changes apply only to Ironholm at native tile `(23,21)`. The observed world accounts for all seven faction slots, six cities and nine units. Each run verifies all nine complete unit records against the original loaded bytes and checks first waypoints and eight sampled map cells. The original save copy stays byte-identical. The report and map show 91 energy throughout.

The nine checkpoints index 400 physical viewport rectangles, 236 native map points and one physical input point. Set to Build occupies `[13,497,236,519]`, and Turn Governor Off occupies `[13,563,236,585]`. The record also measures report panes, all three city rows, report tabs and Governor buttons, report icons, the map caption, and the city's project/resource controls. Rectangles use half-open physical coordinates from the top left. Native tiles use the original staggered grid.

This case ends on Ironholm's production readback at MY2169. Later construction, other Governor priorities, group selection and additional tabs remain open. Raw original frames, base and unit records and saves stay private.

[Case](cases/classic-baseops-governor-viewport.json) · [Recorder](classic_baseops_governor_viewport_original.py) · [Original observations](observations/smac-gog-classic-baseops-governor-viewport.json) · [Asset-free tests](../test_classic_baseops_governor_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract with the repository's [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-baseops-governor-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_baseops_governor_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-baseops-governor-800-raw' \
  --output /tmp/smac-gog-classic-baseops-governor-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_baseops_governor_viewport
```
