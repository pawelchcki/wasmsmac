# Original Classic Artifact contribution at 800×600

Each fresh original records the 17-checkpoint first-link prefix. The Scenario Editor at Bunker 118 then clears the checked Conquer rule No Secret Projects Can Be Built. The original picker offers The Human Genome Project and The Merchant Exchange. The player chooses the Human Genome Project, native project `-39`, and uses the original Create Unit editor to put a second independent Spartan Alien Artifact on `(29,21)`. The editor is deactivated before the ordinary move. [Frozen first link](classic-artifact-link-viewport.md)

The Operations Director offers Take No Special Action, Link It to Our Network Node at Once and a contribution to The Human Genome Project. The contribution row at `[139,294,658,313]` names the project and reports `0 of 180 minerals`. The Artifact remains at `(29,21)` while the offer and its focus are visible. Confirming at `[139,322,658,342]` returns directly to the map and consumes the Artifact. The native stock at Bunker 118 `(30,20)` rises from 0 to 50, with the same project and zero waiting items.

The reopened city shows the filled production paint and its forecast changing from 180 to 130 turns. Network Node (Linked) remains visible at `[608,61,710,70]`. The six cities, seven faction slots and nine other units are compared across the measured native fields. The original remains in MY2169 with 91 energy credits. The route ends before the project finishes. Other projects and contribution sizes remain untested.

Two fresh runs match across 16 new checkpoints, 498 viewport rectangles and 345 native map points. Viewport rectangles are half-open top-left pixels. Native points are original staggered tiles. [Case](cases/classic-artifact-project-viewport.json) · [Recorder](classic_artifact_project_viewport_original.py) · [Original observations](observations/smac-gog-classic-artifact-project-viewport.json) · [Asset-free tests](../test_classic_artifact_project_viewport.py)

## Reproduce

Use the [original capture environment](../README.md#capture-or-compare-with-the-original) with the pinned Classic executable, Wine, Xvfb, xdotool, ImageMagick, Tesseract and the Windows Python runtime for the first link’s declared seed.

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-artifact-project-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_artifact_project_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-artifact-project-raw' \
  --output /tmp/smac-gog-classic-artifact-project-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_artifact_project_viewport
```
