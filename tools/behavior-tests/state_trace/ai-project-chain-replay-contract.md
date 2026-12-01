# Original MY2471 reload and Peacekeeper Secret Project sequence

Two fresh pinned Alien Crossfire processes loaded private copies of
`TRACE370.SAV` through the original 1024×768 Load selector. The 223628-byte
original save has SHA-256
`fd5fe109ec3c67278eda74f2e31ee785bdba1cc87e3c5008af055608421ac7cf`.
The original Load Summary displays MY2471. The source campaign used a declared
seed-1 40×80 farm/resource map, Citizen difficulty, stock factions and directed
research. The case pins the save, its receipt, the campaign source and four
private uninterrupted world receipts. [Case](cases/ai-project-chain-replay.json)

The player held the Gaian units and used the original Turn Complete action.
The trace binds each observed project and waiting queue to Peacekeeper base
slot 6, U.N. Headquarters at native tile `(14, 60)`. The two project location
values come from the original 64-entry Secret Project assignment table.
A value of `−1` is the recorded unbuilt sentinel. A value of `6` points to
that original base. The signed project and assignment indices are distinct.

| Checkpoint | Current native year | Pending toward | HQ active project | Stored minerals | Weather location index 2 |
| --- | ---: | ---: | --- | ---: | ---: |
| Loaded map | 2471 | | Weather Paradigm (−72) | 195 | −1 |
| Security Chief near-breakthrough notice | 2471 | 2472 | Weather Paradigm (−72) | 210 | −1 |
| Settled map | 2472 | | Weather Paradigm (−72) | 210 | −1 |
| Operations Director completion notice | 2472 | 2473 | Weather Paradigm (−72) | 6 | 6 |
| Netflash Merchant Exchange authorization | 2472 | 2473 | Merchant Exchange (−73) | 6 | 6 |
| Settled map | 2473 | | Merchant Exchange (−73) | 6 | 6 |
| Settled map | 2474 | | Merchant Exchange (−73) | 22 | 6 |

The original completion message names U.N. Headquarters as the builder. The
first replay sample with Weather Paradigm assigned is the open completion
notice. Acknowledging that notice led to a distinct authorization notice while
the native clock still read MY2472. The HQ waiting queue is empty throughout.
Merchant Exchange location index 3 remains `−1` through the final checkpoint.
The observed sequence establishes the original values and order at those frames.
Exact installation timing within the turn and the reason for the next project
choice remain open.

The recording locates the selected save row, Load Summary, original HUD dates,
notice captions, sampled body text and actual OK controls. Pixel bounds are
half-open. The HQ coordinate is a native map tile. All seven original faction
slots, unit and base locations, production queues, directed relationships, the
map and the full project assignment table were checked and saved privately at
each checkpoint. The seven full private checkpoint records also matched
byte-for-byte across the two fresh runs. Weather Paradigm was the sole changed
entry in either run's 64-slot assignment table. The uninterrupted primary
comparison shows a different diplomacy peer slot on load and some unrelated
actor, diplomacy and terrain differences on the following turns. The repeat
gate covers the published project sequence and measured locations. The save,
raw frames, complete state and world comparisons remain private.

[Original observation](observations/smacx-gog-2.0-ai-project-chain-replay.json)

```sh
python3 tools/behavior-tests/original_locations.py --match ai-project-chain-replay --kind all
```
