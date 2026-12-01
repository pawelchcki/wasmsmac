# Original Classic Monolith choices after Rover damage

The GOG Classic fixture reproduces the original Monolith opening and 12 further movement checkpoints at 800×600. At `(28,20)`, it opens the original Scenario Editor and enters damage `05` and moves expended `0` in Edit Vehicle Data. The live actor retains its original owner, design and home. After deactivating the editor, the recorder reselects the unit and closes its original damage tutorial. [Recorded Monolith discovery](classic-explore-monolith.md) · [Frozen Rover movement](classic-explore-rover-return.md)

| Original decision | Observed Rover state |
| --- | --- |
| Move north into `(28,18)` | The original opens the Monolith offer with Leave It Alone selected. The Rover still has damage `5` and has spent three movement thirds. |
| Confirm Leave It Alone | The original returns to the map. The Rover stays at `(28,18)` with damage `5` and three movement thirds spent. |
| Focus Investigate, then confirm | The original clears damage to `0`, changes spent movement to six thirds, and displays the Veteran (+) result. The raw status word at offset 4 changes `0x04010004 → 0x04010104`. |
| Acknowledge the investigation result | The original returns to the map with the repaired actor still at `(28,18)`. |

The original offer has Leave It Alone at `[153,250,644,269]`, Investigate at `[153,272,644,291]`, Always Investigate Monoliths at `[153,294,644,313]`, and OK at `[153,322,644,342]`. The Veteran notice has an independent OK at `[152,252,646,272]`. Both branches declare seed 1 before confirming the choice and read it back from both original random states. The four fresh sessions match across 34 checkpoints, including 1,041 physical viewport rectangles, 986 native map points and 30 physical input points. Each checkpoint records the original camera and the native positions of all seven factions' cities and units. The final target item word is `0x12103002` after Investigate and `0x10103002` after Leave It Alone. The original Always Investigate control is measured at the offer. Its persisted preference has a separate outstanding coverage gap.

[Declared cases](cases/classic-monolith-decisions.json) · [Original recorder](classic_monolith_decisions_original.py) · [Paired evidence](observations/smac-gog-classic-monolith-decisions.json) · [Asset-free checks](../test_classic_monolith_decisions.py)

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-monolith-decisions.json \
  --command 'python3 tools/behavior-tests/ui/classic_monolith_decisions_original.py --assets /path/to/game --wine /path/to/wine --artifacts /path/to/private-directory' \
  --output /path/to/private-directory/monolith-decisions.json \
  --timeout 600 --repeat 2 --jobs 2
```
