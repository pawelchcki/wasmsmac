# Original Classic Alien Artifact link at 800×600

Each run generates the original Conquer save, loads an unchanged private copy on a physical 800×600 display, and matches the frozen starting map. The original Scenario Editor installs one Network Node at Spartan Bunker 118 and creates one Spartan Alien Artifact on the adjacent tile `(29,21)`. The original picker confirms Alien Artifact and the Spartan faction. Ordinary play resumes after the Scenario Editor is deactivated. [Original Conquer save](classic-conquer-save-resume.md) · [Frozen Explore source](classic-explore-viewport.md) · [Related original facility controls](classic-facility-bulk-sale.md)

| Original action | Observed result |
| --- | --- |
| Focus the Network Node and apply Toggle | The original inventory changes from Available to Present. The city Facilities pane shows Network Node. |
| Select the Artifact, close its guide and move northeast | The Operations Director reports arrival at Bunker 118, `(30,20)`, and initially selects Take No Special Action. The original native Artifact still occupies `(29,21)` during the offer. |
| Focus and confirm Link It to Our Network Node at Once | The original row occupies `[153,272,644,291]`. Confirming removes the Artifact before the Science Officer's successful link message appears. |
| Acknowledge the Science Officer | The original breakthrough card names High Energy Chemistry. The new-units proposal follows. Taking the default No restores the map at MY2169. |

The trace ties the Artifact's selected tile card `[143,539,208,587]` to native slot 9, design 7, faction 5, and home slot −1. The native roster returns to its original nine units after the link. All six cities and seven faction slots are checked. The Node stays installed at Bunker 118. The treasury stays at 91, and the recipient retains Scout Patrol with 0 minerals and an empty queue. When the breakthrough appears, Sparta Command's existing project 321 gains the native display name Impact Squad while keeping 22 minerals.

Unseeded original pilots picked different technologies. After the Link row has focus, this case sets both verified original RNG inputs to 2 and reads them back before the ordinary confirmation click. The fixture checks the world and facility fields at that boundary. The original chooses and displays the research award.

Two fresh original runs cover 17 checkpoints, with 303 measured viewport rectangles, one viewport input point and 365 native map points. Viewport rectangles are half-open top-left pixels. Native coordinates denote the original staggered tiles. This case records the first confirmed link and its visible technology award. It ends on the restored map. Later same-node refusal, contribution to a project, random pod acquisition and other technology awards remain open. Raw original files and memory reads stay private.

[Case](cases/classic-artifact-link-viewport.json) · [Recorder](classic_artifact_link_viewport_original.py) · [Original observations](observations/smac-gog-classic-artifact-link-viewport.json) · [Asset-free tests](../test_classic_artifact_link_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract under the [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-artifact-link-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_artifact_link_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-artifact-link-raw' \
  --output /tmp/smac-gog-classic-artifact-link-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_artifact_link_viewport
```
