# Original MY2501 reload and Planetary Transit System completion

Two fresh pinned Alien Crossfire processes loaded private copies of
`TRACE400.SAV`. The 224356-byte original save has SHA-256
`a5d278fc1d16495d641a3474fc124f7300ae76beae65f45f696f6fa3726c6b49`.
The original 1024×768 Load selector shows the selected filename and the
Load Summary confirms MY2501. The source campaign used the declared seed-1
40×80 farm/resource map, Citizen difficulty, stock factions and directed
research. The case pins the original save, source session, ordinary world
checkpoints and the original primary notices.
[Case](cases/ai-planetary-transit-replay.json)

The player held the Gaian units and used the original Turn Complete action.
The replay reads Peacekeeper U.N. Headquarters, native base slot 6 at tile
`(14, 60)`, with active project −77 and 220 minerals on load. The original
64-entry Secret Project assignment table already has Weather Paradigm index 2
and Merchant Exchange index 3 pointing to the HQ. Both remain there through
the final checkpoint.

| Original replay stage | Native year | Pending toward | HQ active project | Stored minerals | Transit location index 7 |
| --- | ---: | ---: | --- | ---: | ---: |
| Loaded map | 2501 | | Planetary Transit System (−77) | 220 | −1 |
| Security Chief near-breakthrough notice | 2507 | 2508 | Planetary Transit System (−77) | 322 | −1 |
| Settled map | 2508 | | Planetary Transit System (−77) | 322 | −1 |
| Operations Director completion notice | 2508 | 2509 | Planetary Transit System (−77) | 7 | 6 |
| Settled map | 2509 | | Chaos Artillery (467) | 7 | 6 |
| Chief Planetologist perihelion notice | 2510 | 2510 | Chaos Artillery (467) | 22 | 6 |
| Settled map | 2510 | | Chaos Artillery (467) | 22 | 6 |

The Security Chief announces progress on the Peacekeeper project. The native
queue identifies it as the Planetary Transit System. The Operations Director
notice identifies the builder and project in two painted lines. The first
sample with the project assigned is the open completion notice. The precise
installation moment within the turn remains unmeasured. At the settled
MY2509 map, the same base has switched its active project to Chaos Artillery,
with native design 467 and an empty waiting queue.

The original Chief Planetologist notice appears on native MY2510 as the
following turn settles. It describes Hercules approaching perihelion and
forecasts increased native life activity. Both the notice and settled map
show the HQ working on Chaos Artillery with 22 minerals. The recording
measures the notice and its acknowledgment.
Native life activity over the forecast interval remains unmeasured.

The replay diverges in mineral stock from the uninterrupted original. The
MY2508 map reads 322 minerals in both fresh replays and 320 in the primary.
The build notice reads seven in both fresh replays and two in the primary.
The settled MY2510 queues show 22 minerals in the replays and 14 in the primary.
The HQ worked-tile mask and nutrient stock already differ on the MY2506 map,
when the primary and both replays still show 290 minerals.
The timing, HQ tile, original notice and project assignment are recorded at
sampled frames. The source of the stock differences remains open.

The published observation includes measured original viewport labels and OK
controls plus the native HQ tile at each checkpoint. Pixel bounds are
half-open. All seven original faction slots, native units and bases,
production queues, research, directed relationships, the map and all 64
project assignments are held in owner-only checkpoint files. The 13 complete
checkpoint JSONs matched byte-for-byte across the two fresh replays. Transit
System index 7 was the only assignment that changed. Save bytes, original
frames and full world checkpoints stay private.

[Original observation](observations/smacx-gog-2.0-ai-planetary-transit-replay.json)

```sh
python3 tools/behavior-tests/original_locations.py --match ai-planetary-transit-replay --kind all
```
