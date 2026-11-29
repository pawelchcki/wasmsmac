# Original Classic Bunker 118 citizen assignment at 800×600

Two independent pinned GOG Classic runs generate the original Conquer scenario save, load it in a separate original at physical 800×600, and open Spartan Bunker 118 at MY2169. The city starts with population one, Scout Patrol production, and eight empty waiting rows. The first open matches the earlier compact city record. [Conquer scenario save](classic-conquer-save-resume.md) · [Compact city and production picker](classic-city-viewport.md)

| Original input | Observed result |
| --- | --- |
| Open the city and click the Worker portrait | Select a Job for This Citizen shows Worker and Doctor. Worker initially has focus. Doctor displays `+2 Psych`. The explanatory note and both row and footer controls are measured. |
| Focus Doctor and press Cancel | The Worker portrait, worked tile and native allocation remain at their opening values. |
| Focus Doctor and press OK | The original paints a Doctor portrait and removes the outlying worked-tile marker. Nutrient intake goes from 3 to 2, surplus from 1 to 0, and population growth is labeled stagnant. Minerals and energy remain at surplus 1. |
| Open Psych, return to Resource, and close the city | Psych paints a second Doctor portrait and the `Unmodified` caption. The Doctor allocation stays active in the native record through the return to the map. The map paints the Bunker 118 label, its project, MY2169 and energy 91. |
| Double-click Bunker 118 again | Reopening the city renders Worker and a different worked-tile marker. Nutrient surplus returns to 1. Mineral intake and surplus become 2. |
| Confirm Doctor a second time, then explicitly confirm Worker | The chooser now initially highlights Doctor. Confirming Worker paints a third worked-tile marker and raises mineral intake and surplus to 3. |

The six original city records contribute their observed allocation fields. The only changes among these fields are in Bunker 118, native slot 3. Its worked-tile mask is `0x8001` initially, `0x1` when Doctor is active, `0x10001` after reopening, and `0x5` after explicitly assigning Worker. The readback uses both specialist count and the type word. The type word stays 1 after Worker returns, while the count falls to zero. The independent Conquer projection guards all seven player slots, six city identities and production, nine units, and three terrain tiles at every checkpoint. The original save copy remains byte-identical.

The 18 checkpoints index 478 viewport rectangles, 324 native map points and two viewport click points. The rectangles cover the city, job chooser, visible row focus and controls, portraits, resource quantities, and worked-tile markers. Marker bounds come from the original Resource map pixel difference against a Doctor frame in the same session. The native mask records which city-relative bits are set. Individual mask-bit map coordinates, additional specialist options, subsequent years, Governor logic, and effects on research are outside this case. The reopening behavior is specific to the observed city and route. Raw screenshots and saves remain private.

[Case](cases/classic-city-citizen-viewport.json) · [Recorder](classic_city_citizen_viewport_original.py) · [Original observations](observations/smac-gog-classic-city-citizen-viewport.json) · [Asset-free tests](../test_classic_city_citizen_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract with the repository’s [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-city-citizen-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_city_citizen_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-citizen-800-raw' \
  --output /tmp/smac-gog-classic-city-citizen-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_city_citizen_viewport
```
