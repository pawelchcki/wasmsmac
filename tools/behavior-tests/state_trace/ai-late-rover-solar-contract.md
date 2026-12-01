# Original TRACE540 Rover Formers Solar Collector

Two fresh pinned Alien Crossfire processes load private copies of the
231464-byte original `TRACE540.SAV`. It loads at native turn 541,
MY2641, with SHA-256
`3b9d4488daac6244a92255dd0378ecdb99aef2e57b4c42f0118b0e4ea548dcf0`.
The original runs on Wine 11.20 at 1024×768. The case pins the save,
session, original T550 timeline seal, four settled campaign worlds and
nine supporting original receipts. The starting native world is checked
against the uninterrupted campaign before sending any gameplay input.

[Case](cases/ai-late-rover-solar.json) · [Observation](observations/smacx-gog-2.0-ai-late-rover-solar.json)

## Original order and progress

The reloaded map contains a unique Gaian Rover Formers with design 67
and native home base slot 0. It is at (21,67) with native order 2.
The two initial fresh runs showed that the uninterrupted campaign's
pointer location (624,311) selects the terrain at (23,67) after a fresh
Load. The fresh camera targets (21,67). The matching terrain moves
96 pixels left from the uninterrupted frame.
The replay uses (528,311) on that reopened view and verifies the actual
actor selection and order change to 0. Keypad Right moves it east to (23,67) and raises movement
spent from 0 to 3. The trace measures the real Menu button, root menu,
Terraform cascade and visible rows. Original **Construct Solar
Collector (4 Turns)** is enabled at `[140, 41, 491, 61]`; point
(230,51) selects it.

| Original checkpoint | Native turn | Order | Work | Movement spent | Tile (23,67) item word |
| --- | ---: | ---: | ---: | ---: | ---: |
| Command issued in MY2641 | 541 | 7 | 2 | 6 | 537953282 |
| Settled MY2642 | 542 | 7 | 4 | 6 | 537953282 |
| Settled MY2643 | 543 | 7 | 6 | 6 | 537953282 |
| Settled MY2644 | 544 | 0 | 0 | 6 | 537953346 |

The command clears selection and immediately records its first work.
The target item word is unchanged at issuance. The original advances
three times through ordinary Turn Complete. At the third settled year,
work and order have cleared and the target word has gained mask
`0x40`. Native actor coordinates remain (23,67) throughout construction.

## Measured boundaries

The two fresh runs match across all nine checkpoints, including complete
native worlds, all seven treasuries, and the tracked Rover's raw record.
At issuance, the Rover is the sole changed unit record, and all map-tile
records, factions, cities, queues and directed relationships match the
previous checkpoint. At completion the Rover is in native slot 80 in
both replays versus slot 79 in the uninterrupted campaign.

The private comparison retains differences from the uninterrupted run.
At Load the native world and all directed relationships match, with a
different inactive commlink peer field. At MY2644 there are differences
in 34 common unit slots, four city records, one faction record and 21
map tiles, plus three queue records and directed relationship differences.
These counts compare native records by slot. Both independent replays
reach the observed Solar Collector outcome.

The published trace indexes 168 rectangles and 39 points, including
native terrain, camera and the original menus. Exact sprite and
improvement-pixel bounds and the improvement's energy effects remain
unmeasured.

```sh
python3 tools/behavior-tests/original_locations.py --match ai-late-rover-solar --kind all
```
