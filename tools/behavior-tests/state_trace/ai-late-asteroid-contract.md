# Original TRACE580 asteroid strike and dust countdown

The case loads the exact 235860-byte original Alien Crossfire
`TRACE580.SAV` at native 581, MY2681. Its SHA-256 is
`19f211ff26d8c5aea96e2df751187a7e2cdbd56e7b5b91365bdb73a180bb0b64`.
It pins the T580 seal and starting world, the uninterrupted notice and
dust snapshots, and the next two settled uninterrupted worlds. Fresh
original runs use separate Wine 11.20 game copies and a physical
1024×768 display.

[Case](cases/ai-late-asteroid.json) · [Observation](observations/smacx-gog-2.0-ai-late-asteroid.json)

## Notice, city removal and dust countdown

One ordinary Turn Complete leads from native 581 to the original Chief
Planetologist notice at native 582, MY2682. Its text names University
Base and says dust clouds will reduce global energy production for ten
years. The replay verifies the text and acknowledges the visible OK at
(511,432), within `[182, 422, 840, 442]`. One further ordinary Turn
Complete settles MY2683.

| Original checkpoint | Native turn | Modal | Dust word | Cities | Unit records |
| --- | ---: | ---: | ---: | ---: | ---: |
| Loaded MY2681 | 581 | 0 | 0 | 43 | 139 |
| Asteroid notice | 582 | 1 | 10 | 39 | 122 |
| Settled MY2682 | 582 | 0 | 10 | 39 | 121 |
| Settled MY2683 | 583 | 0 | 9 | 39 | 121 |

Four Hive city locations are absent by the notice. They were at (8,8),
(12,8), (13,13) and (15,5). The same 39 owner-and-location pairs remain
through MY2683. All seven original faction slots and native treasuries
are accounted for.

Summed stored city energy for the Gaians, Hive and Peacekeepers reads
6/103/100 on Load, 6/81/100 at the notice, 4/81/89 at settled MY2682
and 4/22/37 at settled MY2683. The census changes between Load and the
notice. These values describe field readbacks at recorded boundaries.
The exact time of individual production recalculations, their causes and
the dust cloud's eventual expiration remain unobserved.

## Terrain and replay variance

Two independent pairs agree on actor locations and terrain-field changes
from Load through settled MY2682. Between Load and the notice, the
replays record 456 changed map tiles, including 24 with contour changes.
Compared with the uninterrupted run's 23 contour changes, 22
coordinates overlap and their ending values differ. The uninterrupted
run alone changes contour at (12,8); the fresh replays alone change
contour at (11,7) and (12,6). These counts compare complete native
snapshots across the boundary.

After one more turn the two MY2683 worlds in each pair disagree on
one Hive actor. Native unit slot 77 is at (4,8) in one and (4,6) in
the other. The corresponding tile-item updates are also at alternate
coordinates. The published MY2683 checkpoint records the matching dust
word, city locations and resources, native treasury and faction slots,
per-faction unit counts and terrain-field totals. Both independent
replays of this scope agree across all four checkpoints. The complete
native actor and terrain rows for all runs remain in the private
captures.

Compared with the uninterrupted run, settled MY2683 has 10 differing
native unit records and 45 differing tiles. The captured city records,
queues and directed relationships match by then. The published
location index returns 38 viewport rectangles and 1008 indexed points.

```sh
python3 tools/behavior-tests/original_locations.py --match ai-late-asteroid --kind all
```
