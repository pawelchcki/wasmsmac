# Original Classic Always Investigate preference

The original GOG Classic fixture matches the frozen Monolith route through 12 movement and 14 editor checkpoints. The selected Unity Rover is at `(28,20)`, has damage `5` and has its movement available. The original Automation Preferences checkbox starts unchecked. Closing Preferences returns to the same native state, then an ordinary north move opens the Monolith offer. [Recorded Monolith decisions](classic-monolith-decisions.md) · [Original compact Preferences](classic-preferences-compact-gamma.md)

| Original choice | Native and visible result |
| --- | --- |
| Always Investigate Monoliths | Confirming repairs the Rover at `(28,18)` and returns directly to the map. Automation Preferences shows the checkbox checked. It remains checked after Cancel and reopening. |
| Investigate | Confirming repairs the same Rover and displays the Veteran (+) report. After acknowledging it, Automation Preferences shows the checkbox unchecked. It remains unchecked after Cancel and reopening. |

Both routes retain the original actor's owner, design and home. Both read back seed `1` from each original random state immediately before confirming the choice. The original automation label is at `[328,328,490,342]`. Its checkbox is measured at `[306,325,324,343]` while checked and `[307,326,323,342]` while unchecked. The trace measures all 14 original Automation rows and the controls on each preference view. Two fresh originals per route match across 25 checkpoints, with 634 physical viewport rectangles, 725 native map points and 17 measured inputs. Every checkpoint includes all seven factions and their native unit and city locations. The later-entry case records the corresponding automatic and manual routes. Game restart persistence remains open. [Original second Monolith visit](classic-second-monolith.md)

[Declared cases](cases/classic-monolith-automation.json) · [Original recorder](classic_monolith_automation_original.py) · [Paired evidence](observations/smac-gog-classic-monolith-automation.json) · [Asset-free checks](../test_classic_monolith_automation.py)

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-monolith-automation.json \
  --command 'python3 tools/behavior-tests/ui/classic_monolith_automation_original.py --assets /path/to/game --wine /path/to/wine --artifacts /path/to/private-directory' \
  --output /path/to/private-directory/monolith-automation.json \
  --timeout 600 --repeat 2 --jobs 2
```
