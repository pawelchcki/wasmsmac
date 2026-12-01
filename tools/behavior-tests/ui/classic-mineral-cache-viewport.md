# Original Classic Unity minerals cache at 800×600

Two independent runs regenerate the original Conquer save and load unchanged private copies on a physical 800×600 display. The first visit to Bunker 118 establishes the starting paint. The original in-game Load restores the frozen Explore map before four Tab inputs select Ironholm's Unity Rover. Both original RNG inputs are set to 2 and read back immediately before the measured Explore Automatically click. [Conquer save](classic-conquer-save-resume.md) · [Compact city](classic-city-viewport.md) · [Explore Automatically](classic-explore-viewport.md)

| Original phase | Observed result |
| --- | --- |
| Open Bunker 118 before exploring | The Resource tab has Scout Patrol, an empty production grid and Turns: 9. Native mineral stock is 0. |
| Click Explore Automatically | The Rover visits `(26,18)` and `(28,18)`, with 3 and 6 movement thirds spent. The Operations Director names Bunker 118 and Scout Patrol. The native city already has 9 minerals while the notice is open. |
| Acknowledge and reopen Bunker 118 | The Rover's Explore order clears while its exploration flag remains set. The map shows 91 energy. A double-click at physical `(528,163)` opens the city. Scout Patrol now shows a filled production grid and Turns: 0. |
| Close the city | The original map returns at MY2169. The city keeps the Scout Patrol project, empty queue and 9 minerals. |

The twelve checkpoints index 353 viewport rectangles, 273 native map points and two physical input points. The notice includes four text rows, artwork and an OK face at `[152,252,646,272]`. The filled progress grid occupies `[20,493,120,556]`. The observer safeguards all seven faction slots, six cities and all nine units. Bunker 118 remains at `(30,20)`, with population 1, the same support roster, 001 mineral intake and 001 surplus.

Paint rectangles are half-open top-left pixels. Native coordinates denote original staggered tiles. The trace ends before the year advances. The next-year case follows the same original cache through actual production. Raw frames, memory and saves stay private. [Next-year completion](classic-mineral-completion-viewport.md)

[Case](cases/classic-mineral-cache-viewport.json) · [Recorder](classic_mineral_cache_viewport_original.py) · [Original observations](observations/smac-gog-classic-mineral-cache-viewport.json) · [Asset-free tests](../test_classic_mineral_cache_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract under the [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-mineral-cache-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_mineral_cache_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-mineral-cache-800-raw' \
  --output /tmp/smac-gog-classic-mineral-cache-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_mineral_cache_viewport
```
