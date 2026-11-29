# Original Classic Unity Foil recovery at 800×600

Across two independent original runs, seven checkpoints match exactly. The original Classic Conquer scenario supplies a fresh guarded save in each run. The compact display loads an unchanged private copy and matches the first four checkpoints of the frozen Explore route. Four Tab inputs select the unspent Spartan Unity Rover from Ironholm, native slot 6 at `(26,20)`. Immediately before clicking the original Explore Automatically row, the fixture sets both original RNG inputs to 7937 and reads both back. [Original save and fresh load](classic-conquer-save-resume.md) · [Frozen Explore route](classic-explore-viewport.md)

| Original input | Observed result |
| --- | --- |
| Click Explore Automatically | The Rover visits `(26,18)` and `(28,18)`, with 3 and 6 movement thirds spent. The Operations Director announces a working Unity Foil. Original native slot 9 already holds the Spartan Foil on ocean shelf tile `(29,17)`. |
| Click the notice's OK button | The Rover retains Explore order 24. The original nutrient resource guide appears over the Foil view with one Close button. |
| Click Close on the nutrient guide | The original selected unit pane identifies Unity Foil, Bunker 118, two available moves, zero cargo and No Orders. The selected card and its map status bar are both visible. The original tile pane reads `(29,17)`, Ocean Shelf and depth 884m. |

The recovery notice has two measured text lines, its illustration and a measured OK face at `[152,252,646,272]`. The guide measures three text lines and its Close face at `[24,557,518,577]`. The selected Foil card occupies `[143,539,208,587]`. The associated map bar occupies `[359,198,361,219]`. The location index contains 185 viewport rectangles and 163 native map points. Viewport rectangles are half-open, with pixel coordinates measured from the top left. Native positions describe original staggered tiles.

The native guard reads original owner, design, home, position, damage, movement spent, order and first waypoint across all seven faction slots, six cities and every live actor. All eight original bystanders retain their measured state. The new Foil has design 13, Spartan owner 5, Bunker 118 home slot 3, zero damage, zero movement spent and no order. Bunker 118 gains its support entry. City project and mineral fields remain unchanged. Year and treasury remain MY2169 and 91 energy. The four tracked native cells include the Foil's tile, unoccupied before the reward and occupied alongside the Rover's final land tile afterward.

The observation begins at the fresh compact load and ends with the still-unspent Foil selected by the original workflow. The Rover retains Explore order 24 and its exploration flag through the final checkpoint. Later movement, loading cargo, upkeep, odds of different rewards, complete animation paths and timing remain open. Raw original files, frames and native reads stay in private capture directories.

[Case](cases/classic-explore-foil-viewport.json) · [Recorder](classic_explore_foil_viewport_original.py) · [Original observations](observations/smac-gog-classic-explore-foil-viewport.json) · [Asset-free tests](../test_classic_explore_foil_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract with the repository's [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-explore-foil-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_explore_foil_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-explore-foil-800-raw' \
  --output /tmp/smac-gog-classic-explore-foil-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_explore_foil_viewport
```
