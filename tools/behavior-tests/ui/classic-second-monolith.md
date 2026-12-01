# Original Classic second Rover visits the same Monolith

Each route replays the original damaged Rover's investigation, starting settings and same-session reopening until the original Bunker 118 Rover becomes available. The fresh original matches 12 movement, 14 editor and 12 or 13 automation checkpoints before the new route. [Original Monolith choices](classic-monolith-decisions.md) · [Original automation effect](classic-monolith-automation.md)

The second Rover is native slot 2, home slot 3. It starts at `(28,22)` and the measured original viewport input `(432,254)` selects it in that camera. Two ordinary keypad Up controls reach `(28,20)` and `(28,18)`. Movement thirds spent are `0 → 3 → 6`. The original already repaired Ironholm Rover is also at `(28,18)`.

| Earlier preference | Second original visit |
| --- | --- |
| Always Investigate enabled | The second Rover reaches the Monolith and receives the upgrade on entry. The original shows the map controls at the settled checkpoint. |
| Always Investigate unchecked | The arrival opens the Monolith offer and focuses Leave It Alone. Focusing Investigate leaves the unit's raw fields unchanged. Confirmation upgrades the second Rover and displays Veteran (+). Acknowledging the report restores the map. |

Both routes end with the second Rover at `(28,18)`, health undamaged and six movement thirds spent. Native byte 5 changes from `0` to `1`, and byte 36 changes from `2` to `3`. These are the observed original raw fields. The source declares original seed 1 at the second entry, with a second explicit readback before the manual confirmation. Four fresh sessions match across nine new checkpoints. The trace measures 100 viewport rectangles, 270 native map points and five physical inputs, with all seven factions' cities and units included.

[Declared cases](cases/classic-second-monolith.json) · [Original recorder](classic_second_monolith_original.py) · [Paired evidence](observations/smac-gog-classic-second-monolith.json) · [Asset-free checks](../test_classic_second_monolith.py)

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-second-monolith.json \
  --command 'python3 tools/behavior-tests/ui/classic_second_monolith_original.py --assets /path/to/game --wine /path/to/wine --artifacts /path/to/private-directory' \
  --output /path/to/private-directory/second-monolith.json \
  --timeout 600 --repeat 2 --jobs 2
```
