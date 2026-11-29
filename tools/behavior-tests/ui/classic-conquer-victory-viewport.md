# Original Classic Conquer victory and Continue at 800×600

Two fresh pinned Classic originals each replay the 27-checkpoint defended High Garden capture and the first 30 checkpoints of the last-city eradication route. The original saves the verified MY2169 world after three objectives are acknowledged. A fresh original process on a physical 800×600 display loads the private copy and follows a normal turn through **Victory**, the score and **Continue**. [Defended capture](classic-conquer-capture.md) · [Wide eradication and Victory](classic-conquer-eradication.md) · [Independent Save/Load](classic-conquer-save-resume.md)

| Original input | Observed result |
| --- | --- |
| Load the pre-victory save | It restores the complete observed six-city and eight-unit world and opens the Virgin Soil Hold guide. Audio/Visual Preferences shows Secret Project Movies and Interludes unchecked, as they were before saving. Cancel returns to the map. |
| Review Objectives and confirm ordinary Turn Complete | The compact loaded-scenario panel shows three achieved objectives and both thresholds at three. The original warns about unmoved units. Choosing Yes and OK advances to MY2170, then Victory names Colonel Santiago and says the scenario was won. |
| Acknowledge Victory | Spartan Alpha Centauri Score displays three objectives worth +300, a Victory bonus of +100, total 400, Victory and the Cheated marker for editor use. Both footer controls and all seven report icons are located. |
| Close the score and sample terminal Replay | Replay fills the viewport and reaches 2169. Two colored map layers are measured. The bright green layer observed in the separate compact defeat fixture is absent from the sampled victory frame. |
| Close Replay, choose Continue, and confirm | The Game Over prompt begins on Done. Confirming Continue restores the MY2170 map, the selected Unity Rover and the Hold guide pointing at Virgin Soil. Closing the guide and reviewing objectives again reads three. |

The original game produced both captures and the resulting saves. An exploratory source run painted the wide Support map left edge at x469 and the frozen run painted it at x463. Both final source runs painted x469. The source-only guard accepts the two observed positions while checking the other wide fields exactly. Every compact output requires exact repeat equality. The recorder compares the wider source and compact live stages against their verified original world projections. The six cities and eight survivors retain their observed positions, production stock and unit fields. Gaia's High Garden and Virgin Soil are Spartan, and the Gaian actor roster is empty. U.N. Health Authority changes from Scout Patrol to Colony Pod on the winning turn, as in the wider Victory. The live state is projected independently of the Replay runtime, whose header reads 48×48, 13 temporary base records and eight unit records. Closing Replay restores the same winning live projection through Continue. The source save copy stays byte-identical.

The 17 compact checkpoints include 16 live-world projections and index 289 viewport rectangles, 278 native map points and three viewport sample points. Measured areas include the compact preference controls, the Hold guide text and pointer, map anchors, scenario objectives, turn warning, Victory, the score, Replay layers and Game Over choices. Viewport rectangles are half-open pixel bounds. The test covers the genuine loaded scenario and immediate continuation at MY2170. The outcome shown in the compact notice uses the loaded scenario's generic wording. Timing between Replay years, other victory types, the victory Datalinks button, further turns and private original screenshots and saves remain outside this record.

[Case](cases/classic-conquer-victory-viewport.json) · [Recorder](classic_conquer_victory_viewport_original.py) · [Original observations](observations/smac-gog-classic-conquer-victory-viewport.json) · [Asset-free tests](../test_classic_conquer_victory_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick, Tesseract and the Windows Python runtime for the already-declared original combat seed helper. [Original capture environment](../README.md#capture-or-compare-with-the-original)

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-conquer-victory-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_conquer_victory_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-victory-800-raw' \
  --output /tmp/smac-gog-classic-conquer-victory-viewport.json --timeout 590 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_conquer_victory_viewport
```
