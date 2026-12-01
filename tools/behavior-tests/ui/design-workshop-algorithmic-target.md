# Original Probe Team headquarters targeting

The stock and enhanced Probe Teams select Scout Patrol production at The
Hive in the pinned GOG Alien Crossfire 2.0 executable. Each case replays the
original Workshop authoring, placement and first contact through sabotage
scope. The fresh 28-checkpoint stock prefix and 30-checkpoint enhanced
prefix must match their frozen original records before targeting begins.
[Workshop and widespread sabotage source](design-workshop-algorithmic-enhancement.md).

Both cases use the same flat arid 40×80 map and private Gaian faction source
with Planetary Networks, Doctrine: Mobility, Nanominiaturization and the
stock Probe Team faction bonus. The opening has no deployed Probe Team.
Both original RNG inputs read back `1` before the opening confirmation.
The Scenario Editor places native unit 7 at `(1,5)` with the selected recipe
and closes before the unit enters the mission.

| Original design | Specific-target scope quote | HQ Proceed quote | Repeat-backed endpoint |
| --- | --- | --- | --- |
| Stock Probe Team, slot 6 | 50%, 0% | 0%, -50% | Completed mission and return to map |
| Enhanced Rover Probe Team, slot 127 | 75%, 50% | 50%, 25% | Focused HQ Proceed control |

Both cases choose Scout Patrol and move focus from Abort Mission to Proceed
at the headquarters warning. The stock recorder then sets both declared RNG
inputs to `1`, checks their readbacks and the observed native state, and
presses the original confirmation control. The original reports compromise
and elimination. The Probe Team remains at `(1,5)` while that report is
visible. Acknowledgment removes the team, clears the tile's vehicle-present
flag and exposes Chairman Yang's Vendetta declaration. Dismissing the
notice returns to the map with the starting Scout Tank selected at Gaia's
Landing `(19,67)` and reciprocal Vendetta. The Hive at `(1,3)` has Scout
Patrol selected, an empty waiting queue, five minerals in both observed
stock fields, and Perimeter Defense. Both traces include all seven factions,
cities, treasuries, research, actors and observed diplomatic states.

| Original control | Measured viewport bounds | Action |
| --- | --- | --- |
| Specific target | `[183,442,838,462]` | Click `(410,451)`, then Return |
| Perimeter Defense | `[182,340,839,360]` | Initially focused |
| Scout Patrol (Production) | `[182,362,839,382]` | Click `(420,372)`, then Return |
| Attempt to Abort Mission | `[182,384,839,404]` | Visible choice |
| HQ Abort Mission | `[183,420,838,440]` | Initially focused |
| HQ Proceed | `[183,442,838,462]` | Focus with `(430,451)`, press Return in stock case |
| Stock compromise report OK | `[182,422,840,442]` | Return |
| Stock Vendetta OK | `[182,459,840,479]` | Return |

Two fresh originals agree exactly per design across nine stock and six
enhanced branch checkpoints. The trace indexes 185 measured viewport
rectangles, 298 original map points, 15 native camera origins and 14
camera-projected viewport points. It includes caption and body frames,
glyph bounds, actual focus, and the stock quote's minus stroke at
`[543,453,548,455]`. Viewport rectangles use physical 1024×768 pixels
with a top-left origin and exclusive right and bottom edges. At mission
entry the verified staging tile projects to `(528,168)`.

## Enhanced original outcome variation

A separate experimental pair reached the same enhanced submission with
identical observed native state and quotes. Both measured original RNG
inputs read back `1` immediately before submission. One run painted compromise and
elimination. The other painted successful activation and the two Hive
mineral fields fell from five to zero with Scout Patrol still selected.
Both receipts, measured location records and original raw captures are
private. The repeat-backed enhanced case ends at the focused confirmation
control. Repeatable enhanced mission outcomes, other targets, abort behavior
and probability estimates remain open. An earlier stock-only trace covers
a separate original production denial setup.
[Stock original production denial](../state_trace/probe-sabotage.md).

Configure the Windows Python helper with `SMAC_UI_WINDOWS_PYTHON_ROOT` and
use an owner-only output directory. The focused test runs without game assets.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/design-workshop-algorithmic-target.json \
  --command 'python3 tools/behavior-tests/ui/workshop_algorithmic_target_original.py --assets /path/to/game --wine /path/to/wine --artifacts /private/raw' \
  --output /private/algorithmic-target.json --repeat 2 --jobs 1 --timeout 600
python3 -m unittest discover -s tools/behavior-tests -p test_workshop_algorithmic_target.py
```
