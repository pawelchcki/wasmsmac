# Original Classic Sky Hydroponics Lab launch at 800×600

Each fresh original generates and loads the frozen Classic Conquer opening. The original Scenario Editor grants Orbital Spaceflight through Edit Technology. The breakthrough identifies the Sky Hydroponics Lab and reopening the editor list shows the technology as discovered. Sparta Command's existing project 321 gains the native display name Impact Squad. At Bunker 118 `(30,20)`, the original facility inventory moves Aerospace Complex from Not Available to Present. The verified facility byte gains bit `0x20` at Bunker alone. [Frozen Conquer opening](classic-explore-viewport.md)

The original city picker selects Sky Hydroponics Lab, native project `-34`. The ordinary Edit Minerals control applies 107 from a zero stock. The native stock stays zero until OK. The city then forecasts one turn. The editor is deactivated before the ordinary End Turn action, which uses the declared and read-back original RNG seed 1.

The original Operations Director first reports that the first satellite can map the remaining unexplored parts of Planet. A second notice says Bunker 118 built the Lab. Choosing Proceed restores the map in MY2170. In the covered overview crop, land-colored pixels rise from 634 to 859 and water-colored pixels from 368 to 14,542. These measurements describe the visible overview. Native per-tile fog flags and orbital trajectories remain outside this recording.

Satellite Summary reports one Spartan Sky Hydroponics Lab at `[344,208,349,217]`. The six other factions and all other satellite columns show their previous values. The reopened Bunker city reads nutrient intake `004 − 002` and surplus `+002`, up from `003 − 002` and `+001`. Bunker retains Aerospace Complex and begins Synthmetal Garrison, native project 320, with zero minerals and zero waiting items. The case compares the measured native fields and map locations of all six bases and nine units for seven faction slots. The Orbital Attack View and later satellite behavior remain untested. [Earlier empty Satellite Survey route](classic-project-orbital-reports.md)

Two fresh runs match across 33 checkpoints, 966 viewport rectangles and 697 native map points. Viewport rectangles are half-open top-left pixels. Native points follow the original staggered tiles. [Case](cases/classic-sky-hydroponics-launch-viewport.json) · [Recorder](classic_sky_hydroponics_launch_viewport_original.py) · [Original observations](observations/smac-gog-classic-sky-hydroponics-launch-viewport.json) · [Asset-free tests](../test_classic_sky_hydroponics_launch_viewport.py)

## Reproduce

Use the [original capture environment](../README.md#capture-or-compare-with-the-original) with the pinned Classic executable, Wine, Xvfb, xdotool, ImageMagick, Tesseract and the Windows Python runtime for the declared turn seed.

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-sky-hydroponics-launch-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_sky_hydroponics_launch_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-sky-hydroponics-raw' \
  --output /tmp/smac-gog-classic-sky-hydroponics-launch-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_sky_hydroponics_launch_viewport
```
