# Original Classic repeated Artifact link at 800×600

Each run compares the full 17-checkpoint first Artifact link to the frozen original record. The original Scenario Editor is enabled again. Create Unit opens with Alien Artifact already focused from the first placement. The player confirms a second independent Spartan Artifact on `(29,21)` and deactivates the editor. The matching original save copy stays private and unchanged. [First Artifact link](classic-artifact-link-viewport.md)

The player previews Bunker 118 in View mode, returns to `(29,21)`, and clicks the Artifact card before issuing the move. The original still displays both options on the second arrival. Take No Special Action starts selected at `[153,250,644,269]`. The player can focus Link It to Our Network Node at Once at `[153,272,644,291]`, then confirm at `[153,300,644,320]`. The native Artifact remains on `(29,21)` through both offer checkpoints.

Confirming opens the Science Officer notice. It says Bunker 118 has already linked an Artifact and directs the second one to a Node at another base. The notice acknowledges at `[152,252,646,272]`. Native evidence places the surviving second Artifact at Bunker 118 `(30,20)`, design 7, faction 5, home slot −1, movement spent 3. After acknowledging, the restored map initially shows the Rover. Viewing the city tile shows the Artifact’s selected card at `[209,539,274,587]`, marked Independent, Already Moved and No Orders.

The six city records and nine other actor records match the end of the first link across the observed fields for all seven factions. Bunker 118 retains its installed Node, Scout Patrol project, zero minerals and empty queue. The trace ends when the city tile is reopened in MY2169 with 91 energy credits. Later transport and linking at a different Node remain untested.

Two fresh runs match across 13 new checkpoints, 199 viewport rectangles, one viewport input point and 287 native map points. Viewport locations are half-open top-left pixel bounds. Native locations are staggered map tiles. [Case](cases/classic-artifact-reuse-viewport.json) · [Recorder](classic_artifact_reuse_viewport_original.py) · [Original observations](observations/smac-gog-classic-artifact-reuse-viewport.json) · [Asset-free tests](../test_classic_artifact_reuse_viewport.py)

## Reproduce

Use the [original capture environment](../README.md#capture-or-compare-with-the-original) with the pinned Classic executable, Wine, Xvfb, xdotool, ImageMagick, Tesseract and the Windows Python runtime for the first link’s declared seed.

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-artifact-reuse-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_artifact_reuse_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-artifact-reuse-raw' \
  --output /tmp/smac-gog-classic-artifact-reuse-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_artifact_reuse_viewport
```
