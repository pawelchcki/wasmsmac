# Original rival settlement and city ownership in MY2431–2451

The same original Citizen campaign records 21 consecutive native worlds. Its
base census rises from eight to twelve on MY2432, reaches fifteen on MY2433,
and reaches eighteen on MY2435. Each newly present city has population one.
All six opponents acquire new native city locations during the observed span.
The two Gaian cities remain on `[19, 67]` and `[13, 67]`.

| First observed year | Faction | New city tile | Native city slot | Prior same-owner pods on tile |
| --- | --- | --- | --- | --- |
| 2432 | Morgan | `[4, 76]` | 8 | 1 |
| 2432 | Spartans | `[28, 28]` | 9 | 1 |
| 2432 | Believers | `[14, 24]` | 10 | 1 |
| 2432 | Peacekeepers | `[12, 48]` | 11 | 1 |
| 2433 | Hive | `[31, 1]` | 12 | 2 |
| 2433 | University | `[17, 1]` | 13 | 1 |
| 2433 | Spartans | `[36, 70]` | 14 | 1 |
| 2435 | Hive | `[35, 1]` | 15 | 1 |
| 2435 | Morgan | `[1, 53]` | 16 | 1 |
| 2435 | Spartans | `[36, 20]` | 17 | 0 |

The preceding settled checkpoint supplies the on-tile Colony Pod candidate
slots. The native founding call, which pod founded a city, intermediate tiles,
and the selection criteria remain outside this capture. The last row's zero
means the previous settled world has no same-owner pod on that tile.

The Spartan city at `[36, 70]` is present through MY2436 and absent on
MY2437. Before disappearance, a neutral Mind Worm is at `[34, 70]`. After
it, the tile has a different territory and item word. The record establishes
neither a combat event nor which actor caused removal.

Morgan Collections at `[1, 53]` changes Morgan→Peacekeepers on MY2445 and
Peacekeepers→Morgan on MY2446. The city table retains slot 15 in both
transfers. MY2446 also transfers University Base `[12, 8]` from University
to Spartans, with city slot 2 retained. Each settled transfer has a Chaos
Squad of the incoming owner on the city tile. The two occupant slot-23
readbacks at Morgan Collections identify different faction actors. Stable
city identity here uses consecutive year, tile, retained native city slot,
and owner where ownership stays constant. The MY2451 name readbacks bind
names to their later coordinates and owners.

The record retains all seven native faction assessments, all actors and
cities with owner and staggered `(x, y)` map coordinates, city queues and
prototype registries, directed relations, terrain fingerprints and a scoped
tile readback at each observed boundary. Each map frame independently binds
the measured original Mission Year and Turn Complete glyphs to the same
native year. Glyphs use half-open top-left pixel bounds in the 1024×768
viewport. Foreign city window contents and battle animation are unobserved.
All original saves, frames and raw activity sources remain owner-only.

```sh
python3 tools/behavior-tests/state_trace/rival_expansion_campaign_record.py validate \
  tools/behavior-tests/state_trace/rival-expansion-campaign-observations/citizen-gaian-rival-cities.json
python3 -m unittest discover -s tools/behavior-tests -p test_rival_expansion_campaign_record.py -q
```
