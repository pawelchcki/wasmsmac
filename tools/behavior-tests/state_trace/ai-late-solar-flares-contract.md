# Original TRACE560 Solar Flares window

The replay loads a private copy of the exact 234344-byte Alien Crossfire
save `TRACE560.SAV`. It loads at native turn 561, MY2661. Its SHA-256
is `779dc908379d2efb798792f0803f14cdc1c4c8341dcff299666f02e37b593d1d`.
The original runs on Wine 11.20 at 1024×768. The case pins eight settled
worlds from the original T570 timeline and five receipts around the
event, alongside the exact save and original executable identity.

[Case](cases/ai-late-solar-flares.json) · [Observation](observations/smacx-gog-2.0-ai-late-solar-flares.json)

## Announcement and city energy

Two fresh original replays match across nine checkpoints, including
the private native worlds and all original city intakes and treasuries.
The loaded native world matches the source. In each replay an ordinary
Turn Complete from MY2665 opens the original Chief Planetologist
announcement at native 566 with modal flag 1. Its paint says that bases
will produce triple energy next turn. The recorder verifies the title
and body, then clicks (511,432) within OK at `[182, 422, 840, 442]`.
The first settled MY2666 map clears the modal while the native flare
word remains 1. That word reads 2 in MY2667 and 0 in MY2668.

All 42 city records retain the same slot, owner and tile across those
four checkpoints. The table shows summed stored city energy intake
for those matching records. The seven native faction treasuries are
recorded separately.

| Original checkpoint | Native turn | Flare word | Gaians, 2 cities | Hive, 34 cities | Peacekeepers, 6 cities |
| --- | ---: | ---: | ---: | ---: | ---: |
| Announcement pending | 566 | 1 | 6 | 98 | 104 |
| Settled MY2666 | 566 | 1 | 6 | 98 | 138 |
| Settled MY2667 | 567 | 2 | 18 | 98 | 103 |
| Settled MY2668 | 568 | 0 | 6 | 294 | 322 |

Both original Gaian city values triple between settled MY2666 and MY2667.
All 34 original Hive city values triple between settled MY2667 and MY2668.
One of the six Peacekeeper city values matches that multiplier at the
latter boundary. The announcement and settled MY2666 show distinct
intake and treasury snapshots at the same native turn number. These are
field readbacks at observed boundaries. The exact moment of an individual
city's recalculation remains unobserved, and the snapshots leave the cause
of unrelated activity open.

## Private comparison against the uninterrupted campaign

At the announcement, all three recorded intake fields for all 42 cities
match the uninterrupted campaign. At MY2667 and MY2668, one Peacekeeper
city at (37,53) reads one less energy in the fresh replays, while the
Gaian and Hive energy intake rows match. Other original differences
remain in the private snapshots. For example, at MY2668 the replays have
97 differing common unit slots, one source-only slot, six differing
city records, five queues, 36 tiles and directed relationship differences.
These counts compare native records by slot.

The distributed trace indexes 57 viewport rectangles and 397 points.
The private records retain all original frames and complete native
worlds, including actor positions and all seven faction records.

```sh
python3 tools/behavior-tests/original_locations.py --match ai-late-solar-flares --kind all
```
