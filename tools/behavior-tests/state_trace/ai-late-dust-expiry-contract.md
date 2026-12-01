# Original TRACE590 asteroid dust abatement

The case loads the exact 233880-byte original Alien Crossfire
`TRACE590.SAV` at native turn 591, MY2691. The save has SHA-256
`1be7e667bd53414932ca79e33682b9314421b3531faff9444c41ed08e0dc5c74`.
The case pins the T590 source seal, the starting dust snapshot, the
uninterrupted announcement and the next settled world. The recorder
uses separate original Wine 11.20 sessions at 1024×768.

[Case](cases/ai-late-dust-expiry.json) · [Observation](observations/smacx-gog-2.0-ai-late-dust-expiry.json)

## Untouched save and one ordinary turn

Both fresh processes load the sole verified private save through the
original selector. Its small filename glyphs can read as `TRACESSO`
in OCR. The recorder also verifies the selected row, the exact save
bytes, the painted MY2691 summary and the loaded native world.

Both fresh replays match across three checkpoints. Native turn 591
shows stored dust word 1. One ordinary Turn Complete leads to the
original Chief Planetologist notice and dust word 0 at native 592.
The original notice says energy production has returned to normal.
The recorder verifies its heading, two body lines and visible OK.
It clicks (511,432) within `[182, 422, 840, 442]`. The same native
year settles with the modal cleared and dust word still 0.

| Original checkpoint | Native turn | Modal | Dust word | Cities | Unit records |
| --- | ---: | ---: | ---: | ---: | ---: |
| Loaded MY2691 | 591 | 0 | 1 | 39 | 124 |
| Dust-abatement notice | 592 | 1 | 0 | 40 | 124 |
| Settled MY2692 | 592 | 0 | 0 | 40 | 124 |

All seven faction slots and their treasuries are read throughout. The
new Hive city is at native tile (4,14). All 40 city locations and
owners agree between the notice and settled year. Summed stored
energy intake for the Gaians, Hive and Peacekeepers is 4/24/43 on
Load and at the notice, then 6/24/53 on the settled map. These are
discrete field readbacks. The exact timing of individual city
recalculations and later resource effects remain unobserved.

## Replay variance

At all three checkpoints, both fresh runs match each other's complete
private worlds and scoped records. Compared with the uninterrupted
settled MY2692 source, both fresh replays have six differing native
unit records, 11 differing map tiles and directed relationship
differences. The city, queue and faction records match across that
comparison. Full actor, terrain and relationship readbacks remain in
each private capture. The published trace indexes 33 viewport
rectangles and 125 native and camera points.

```sh
python3 tools/behavior-tests/original_locations.py --match ai-late-dust-expiry --kind all
```
