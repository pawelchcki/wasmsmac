# Original Classic Human Genome Project completion at 800×600

Each fresh run matches the 17-checkpoint first Artifact link and the 16-checkpoint Artifact contribution. At Bunker 118 `(30,20)`, the original city starts the measured extension with 50 of 180 minerals in The Human Genome Project. Original Audio/Visual Preferences turns off Secret Project Movies and keeps Interludes enabled. Reopening Preferences verifies the setting. [Artifact contribution](classic-artifact-project-viewport.md)

The original Scenario Editor’s Edit Minerals field starts with 50 selected. Typing 179 leaves native stock at 50 while the field is open. The ordinary editor OK applies 179. City production reads one turn remaining and its flow shows `+001` minerals. The editor is deactivated before the ordinary End Turn action. The case reads back Classic RNG seed 1 at the confirmation boundary.

The next year automatically opens the original project’s Datalinks card. Its title is at `[363,15,646,27]` and its selected library row at `[33,172,207,186]`. With the card open, native stock is 0 and the current project ID is still `-39`. Returning to the map reveals the original two-line notice that Bunker 118 built it. The city then has Plasma Sentinels as native project 320, zero minerals and an empty queue.

Spartan Secret Project Reports attributes the finished project to Bunker 118 and the Spartans. Selecting the row shows the effect description. A separate painted sample captures the transient recipient locator marker at `[695,481,701,487]`. The reopened city shows the Human Genome entry in Facilities beside the linked Network Node. All six bases and nine units are compared across the measured native fields for seven faction slots. The trace ends in MY2170. The effects on citizen composition and the disabled cinematic are outside this recording.

Two fresh runs match across 20 new checkpoints, 599 viewport rectangles, nine viewport sample points and 428 native map points. Viewport rectangles are half-open top-left pixels. Native points follow the original staggered tiles. [Case](cases/classic-secret-project-completion-viewport.json) · [Recorder](classic_secret_project_completion_viewport_original.py) · [Original observations](observations/smac-gog-classic-secret-project-completion-viewport.json) · [Asset-free tests](../test_classic_secret_project_completion_viewport.py)

## Reproduce

Use the [original capture environment](../README.md#capture-or-compare-with-the-original) with the pinned Classic executable, Wine, Xvfb, xdotool, ImageMagick, Tesseract and the Windows Python runtime for the declared seeds.

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-secret-project-completion-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_secret_project_completion_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-secret-project-completion-raw' \
  --output /tmp/smac-gog-classic-secret-project-completion-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_secret_project_completion_viewport
```
