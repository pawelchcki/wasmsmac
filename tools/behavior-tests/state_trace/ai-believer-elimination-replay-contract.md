# Original MY2541 reload and Believer elimination

Two fresh pinned Alien Crossfire processes loaded private copies of
`TRACE440.SAV`. The 226368-byte save has SHA-256
`5dc3c2a264afcdacb045ffc64c4e590e0528d2197c5e8d05def121b8103c4bca`.
The original 1024×768 Load selector shows the selected filename and the
Load Summary confirms MY2541. The source campaign used a declared seed-1
40×80 farm/resource map, Citizen difficulty, stock factions and directed
research. The case pins the original save, source session, original world
checkpoints and primary modal receipts. [Case](cases/ai-believer-elimination-replay.json)

The player held the Gaian units and used the original Turn Complete action.
The native city record identifies House of Martyrs as base slot 10 at
`(14, 24)`. The original Believer faction is slot 6. The city keeps its name,
slot and tile after it changes hands.

| Original replay stage | Native year | Pending toward | City owner | Population | Project and minerals | Believer units |
| --- | ---: | ---: | --- | ---: | --- | ---: |
| Loaded map | 2541 | | Believers | 6 | 396, 28 | 1 |
| Settled map | 2542 | | Believers | 6 | −6, 29 | 1 |
| Adaptive Doctrine notice and research chooser | 2543 | 2543 | Believers | 6 | −6, 30 | 0 |
| Settled map | 2543 | | Believers | 6 | −6, 30 | 0 |
| Security Chief eradication notice | 2543 | 2544 | Spartans | 5 | 329, 0 | 0 |
| Settled map after acknowledging the notice | 2544 | | Spartans | 5 | 329, 0 | 0 |
| Settled map | 2545 | | Spartans | 5 | −6, 1 | 0 |

Believer Missile Infantry slot 14 occupies the city tile in MY2541 and
MY2542. By the open Adaptive Doctrine notice it has disappeared. At that
checkpoint the original still marks the Believers alive with one base.
The Gaians already own Adaptive Doctrine (80) and have no next target.
The actual two-card chooser offers Doctrine: Initiative and Doctrine:
Loyalty. The replay clicks the measured Doctrine: Initiative card at
`(340, 397)`, following the primary's selection. The settled Gaian target
is 35 with one accumulated research.

The next Turn Complete opens the Security Chief notice announcing Spartan
eradication of the Believers. The native clock still reads MY2543 while
the original is pending MY2544. The same city is already Spartan-owned (slot 5), with
population five, zero minerals and a Synthmetal Garrison (unit slot 20)
on its tile. Believer slot 6 is dead with zero bases and zero units. The
observed pointer acknowledgment at `(511, 432)` dismisses the notice.
Settled MY2544 preserves the owner, population and garrison. By MY2545 the
garrison still occupies the city tile alongside Spartan Chaos Battery
slot 30. The original snapshots measure the observed ownership changes
and their relation to the notice. Individual combat actions and their exact
timing remain unmeasured.

The published observation includes original Load geometry, HUD labels,
notice text bounds, acknowledgment controls, both research cards and
native city and garrison locations. Viewport bounds are half-open pixels.
All eight complete original checkpoints matched byte-for-byte across the
two fresh replays. All seven original faction slots, native actor positions,
production queues, research, terrain and directed relations remain in the
owner-only checkpoints. The primary matches the recorded elimination timing
and removal of the final unit before it, while unrelated actor, faction,
map and diplomacy differences are preserved in private comparisons. Save
bytes and raw original frames remain private.

[Original observation](observations/smacx-gog-2.0-ai-believer-elimination-replay.json)

```sh
python3 tools/behavior-tests/original_locations.py --match ai-believer-elimination-replay --kind all
```
