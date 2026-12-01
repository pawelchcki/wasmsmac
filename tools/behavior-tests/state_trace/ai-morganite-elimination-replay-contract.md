# Original MY2561 reload and Morganite elimination

Two fresh pinned Alien Crossfire processes loaded private copies of
`TRACE460.SAV`. The 226672-byte save has SHA-256
`f48d4bb66d290af6cade546fb336d34a4d0271241c50660babf9734927a0f2ec`.
The original 1024×768 selector shows that filename and the Load Summary
confirms MY2561. The source campaign used a declared seed-1 40×80 farm/resource
map, Citizen difficulty, stock factions and directed research. The case pins
the original save, source session, original world checkpoints and primary
modal receipts. [Case](cases/ai-morganite-elimination-replay.json)

The player held the Gaian units and used the original Turn Complete action.
On the loaded map, Morganite faction slot 4 owns Morgan Industries at
`(37, 53)`, native base slot 3, and Morgan Antimatter at `(4, 76)`, base slot 8.
Three Morganite units are present. By settled MY2562 the only Morganite unit
is Trained Plasma Sentinels slot 13 at Morgan Antimatter.

At the Hive project forecast on native MY2564 pending MY2565, Morgan
Industries still belongs to the Morganites with population 11. By settled
MY2565 it belongs to the Peacekeepers, slot 7, with population 10, an active
project ID of −6 and zero minerals. The primary first shows this change by
settled MY2567. This difference is visible in both fresh replays.

| Original replay stage | Native year | Pending toward | Morganite bases | Morganite units | Morgan Antimatter owner |
| --- | ---: | ---: | ---: | ---: | --- |
| Loaded map | 2561 | | 2 | 3 | Morganites |
| Settled map | 2565 | | 1 | 1 | Morganites |
| Settled map | 2570 | | 1 | 0 | Morganites |
| Security Chief eradication notice | 2570 | 2571 | 0 | 0 | Peacekeepers |
| Settled map after acknowledging the notice | 2571 | | 0 | 0 | Peacekeepers |

Morgan Antimatter population falls to three by settled MY2570 while the
Morganites remain alive. The city's queue then shows project 264 and 22
minerals. The first sampled dead flag is the original Security Chief
notice. It announces the Peacekeeper eradication while the native clock
still reads MY2570. At this paused checkpoint, owner slot 7 already holds
the city with population three, project 471, zero minerals and a Peacekeeper
Chaos Squad, unit slot 23, on the city tile. The replay clicks the measured
OK at `(511, 432)`. The settled MY2571 map preserves the transfer and dead
faction. The sealed primary shows the same last-city and elimination
boundary. Combat actions and their exact order remain unmeasured.

The recording measures the Hive project forecast and the original Human
Genome Project completion announcement. These pause from native MY2564
into MY2565 and from MY2565 into MY2566, respectively. On the already
advanced native MY2568 clock, the original Prometheus Virus notice names
Defiance Freehold and describes a three-square radius and exceptions. The
recording locates all four advisory text lines and the actual OK control.
The spread and consequences of the epidemic remain unmeasured.

The published observation includes original Load geometry, HUD labels,
notice text bounds, acknowledgment controls and the watched city and unit
locations. Viewport bounds are half-open pixels. All seven original faction
slots, native actor positions, city queues, research, terrain and directed
relationships remain in the owner-only records. The published scope matches
at all 15 checkpoints. Twelve complete checkpoint records also match
byte-for-byte. The two fresh runs differ in other native units and terrain
at settled MY2570, the eradication notice and settled MY2571. Native player
and city records agree across both fresh runs at all checkpoints. The save
bytes and raw original frames remain private.

[Original observation](observations/smacx-gog-2.0-ai-morganite-elimination-replay.json)

```sh
python3 tools/behavior-tests/original_locations.py --match ai-morganite-elimination-replay --kind all
```
