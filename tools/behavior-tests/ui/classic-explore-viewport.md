# Original Classic Explore Automatically and recovered supplies at 800×600

Two fresh pinned Classic runs generate the original Conquer save, load a private copy on a physical 800×600 display and reproduce the frozen loaded map. Four Tab inputs select the unspent Ironholm Unity Rover, native slot 6 at `(26,20)`. The declared fixture sets and reads back both original RNG values to 1 immediately before the actual Explore click, with the actor world guarded around the seed control. The scenario and source save stay unchanged. The record remains in MY2169. [Original Conquer save](classic-conquer-save-resume.md) · [Frozen compact map](classic-map-viewport.md) · [Separate Alien Crossfire Patrol route](crossfire-compact-patrol.md)

| Original input | Observed result |
| --- | --- |
| Open Menu → Action | The original Explore Automatically row occupies `[139,321,362,335]`, with the slash shortcut glyph at `[347,325,350,334]`. The Rover shows two moves and No Orders. |
| Click Explore Automatically | The Rover reaches `(28,18)` and spends 6 movement thirds. The original Operations Director reports manufacturing supplies worth 150 energy credits. During the notice, the Rover has order 24, first waypoint `(28,18)`, and state bit `0x4000` set. The HUD still shows 91 energy. |
| Click the notice's OK button | The HUD treasury rises to 241. The active order clears to 0 and the exploration bit remains set. The HUD selects the existing Bunker 118 Rover at `(28,22)`. |
| Reselect the moved Rover at physical pixel `(432,110)` | The view centers on the Rover at `(28,18)`. The HUD shows Ironholm, Already Moved, No Orders and 241 energy. The exploration bit clears while its location, spent movement, home and first waypoint stay unchanged. |

The observed native projection covers all seven faction slots, six cities, nine units and three scenario focus tiles throughout. The recorder separately verifies first waypoints and the `0x4000` bit for every live actor, and map occupancy at three acted-on tiles. Read-only samples around the original click track `(26,20)` → `(26,18)` → `(28,18)`, with movement spent 0, 3 and 6. The 150-credit effect is observed in the original notice and HUD. All other measured actors and city fields stay unchanged.

The seven checkpoints index 207 viewport rectangles, 154 native map points and one physical input point. The recovered-supplies message, illustration and OK face are measured. The Explorer's sprite markings occupy `[417,105,458,121]` before its original map selection and `[417,201,458,217]` after recentering. Its selected Rover card occupies `[143,539,208,587]`. Painted coordinates are half-open top-left pixels. Native coordinates describe staggered original map tiles.

This case covers the immediate original movement, one declared recovery result and ordinary map reselection. Private unseeded runs produced the same sampled position route with different recovery presentations. Other rewards, exploration target selection in other terrain, later turns, unsampled animation positions and exact timing remain open. Raw frames, runtime samples and saves stay private.

[Case](cases/classic-explore-viewport.json) · [Recorder](classic_explore_viewport_original.py) · [Original observations](observations/smac-gog-classic-explore-viewport.json) · [Asset-free tests](../test_classic_explore_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract with the repository's [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-explore-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_explore_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-explore-800-raw' \
  --output /tmp/smac-gog-classic-explore-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_explore_viewport
```
