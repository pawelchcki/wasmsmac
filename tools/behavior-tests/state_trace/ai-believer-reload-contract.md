# Original New Jerusalem behavior after loading MY2371

A fresh pinned Alien Crossfire original opens the separately retained original
`TRACE270.SAV` through Load Game. The save is 219720 bytes and its SHA-256 is
`07456e4c29338f434d45811a85ad2fd304f52e552d0ae19a88412c6deb0146d4`.
The file and original Save Game receipt came from native turn 271, Mission
Year 2371. The source campaign used stock factions, Citizen difficulty,
directed research and the declared seed-1 farm/resource map. Its eleven
settled original world receipts and separate session and save receipt are
sealed by independent hashes in the [case](cases/ai-believer-reload-oscillation.json).

The replay initializes in MY2101 in an independent original process and
selects the private copy of `TRACE270.SAV` in the actual file list. Its Load
Summary reads **MISSION YEAR 2371** and **DIFFICULTY LEVEL: CITIZEN**. The
normalized observation contains the original Save receipt's measured filename
and controls, the replay's Load selector and summary, and the painted map HUD
for each loaded or ordinarily advanced year. The date comes from the lower-right
mission-year glyphs. Viewport rectangles are half-open
1024×768 screen pixels. Every observed unit and city record in each world carries
its original integer map tile. Changed map records also carry their tile
coordinates and before/after fields.

The initial replay matches all measured native cities, actors, queues, prototypes,
tile fields and current selection. The original closed
diplomacy context has peer slot 0 after loading and 7 in the uninterrupted
receipt. The first normal turn through MY2372 already has different native unit
records at seven slots, fourteen changed tiles, and changed diplomacy
relationships. Original differences are retained at each subsequent year.
Comparisons of units, bases and queues use native slots within the compared
checkpoints. A changed slot may reflect compaction or reuse. The comparison
retains all owned and unowned actors and the complete seven-faction diplomacy
records. The intact tile grids and prototype tables are compared by canonical
hash and count, with every differing tile field listed.

## New Jerusalem

The original Believer capital is native base slot 5, owner 6, at `(9, 13)`. Its
measured location is the native tile while the original Gaian map stays active.
The live replay identifies the native city name and reads production names from
the loaded original rule records. Values below are native project IDs and
worker/specialist counts.

| Mission year | Uninterrupted original | Fresh original replay |
| --- | --- | --- |
| 2371–2373 | Gatling Squad 390, 7/0 | Gatling Squad 390, 7/0 |
| 2374–2376 | Hab Complex −24, 7/0 | Hab Complex −24, 7/0 |
| 2377 | Research Hospital −17, 6/1 | Research Hospital −17, 6/1 |
| 2378 | Hab Complex −24, 7/0 | Hab Complex −24, 7/0 |
| 2379 | Research Hospital −17, 6/1 | Research Hospital −17, 6/1 |
| 2380 | Hab Complex −24, 7/0 | Research Hospital −17, 7/0 |
| 2381 | Research Hospital −17, 6/1 | Research Hospital −17, 6/1 |

New Jerusalem's observed minerals and waiting queue match throughout. In the
replay, the Hospital stays selected from MY2379 through MY2381, while the
specialist changes from one doctor to zero and back to one doctor. The
uninterrupted original had an active project change at MY2380 instead.
These observations establish the two trajectories. The cause of the wider
post-load divergence and later years remain open.

The final two fresh replays match all eleven worlds and the measured load and
HUD controls. Earlier independent replays matched through MY2379 and yielded
a second trajectory with 46 units at MY2380 and 45 at MY2381. The recorded
trajectory has 48 and 47 units, including two additional native Mind Worms at
`(16, 56)` in MY2380 and `(17, 57)` in MY2381. Each faction, base, queue and New
Jerusalem worker reading agrees across both replay trajectories at those years.
The original save bytes, full private receipts and raw frames remain owner-only. The trace observes a normal original Load Game and Hold /
Turn Complete, ending at MY2381. [Original observation](observations/smacx-gog-2.0-ai-believer-reload-oscillation.json)

```sh
python3 tools/behavior-tests/original_locations.py --match ai-believer-reload-oscillation --kind all
```
