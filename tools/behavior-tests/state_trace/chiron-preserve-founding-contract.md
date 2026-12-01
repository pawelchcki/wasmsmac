# Original BR636 Chiron Preserve founding

The source is the sealed 236656-byte Alien Crossfire save `BR636.SAV`
at native turn 637, MY2737. Its SHA-256 is
`6036af8dcaa8908a6fcf460d36985e89f89b095a306a20663f7b18b23cc295c9`.
The original Save receipt ties these exact bytes to the separately
sealed original before input. The replay uses the original Load
selector and visible MY2737 summary in private Wine 11.20 sessions
with a 1024×768 display.

[Case](cases/chiron-preserve-founding.json) · [Observation](observations/smacx-gog-2.0-chiron-preserve-founding.json)

## Original selected actor and naming

At Load the Gaians have nine units at native tile (5,29) and no base.
The camera targets the stack. The original restores native selected
slot 139, a Gaian Colony Pod with home slot −1. The recorder verifies
that selection before pressing the original Build Base key, B.

The original name dialog selects the default **Chiron Preserve** text
at `[323, 294, 431, 314]`. The case measures the caption, Name label,
edit selection, and OK and Cancel. It confirms the original name
unchanged with (390,344) inside the measured OK. The original Chief
Librarian confirms the founding in MY2737, with OK at
`[182, 422, 840, 442]`. The recorder acknowledges with (511,432).

## Founding and return to the map

The native city exists during the Chief Librarian notice, with base
slot 45, Gaian owner 1, population 5, 3 workers and two Doctors
(codes 1 and 1). The worked mask is 15. The live original native
project is 65 (Recon Rover), with no waiting entries and no stored
minerals or nutrients. The consumed actor is the selected Colony Pod
slot 139. Eight other Gaian units remain on the tile, with their
original home slots −1.

The notice acknowledgment opens the named city and the original
project caption. Escape returns to the map, where the fresh original
paints the city label at `[485, 331, 572, 340]`. The uninterrupted
original's label is at `[437, 355, 524, 364]` in its own camera framing.
Both have the same city coordinates. The trace ends on that native
year before any ordinary turn after founding. Full native worlds,
positions and treasuries remain private.

## Repeat and comparison scope

Two fresh original sessions matched the normalized observation exactly.
The complete private native worlds matched at all five game checkpoints.
Against the uninterrupted original, the loaded map, founding notice and
map return also matched in world positions, players, treasuries, actors,
bases, queues, prototypes and tile state. The inactive native diplomacy
peer slot differed between the fresh and uninterrupted sessions. The
location index exposes 57 native tile points, 5 camera-origin points and
43 viewport rectangles.

```sh
python3 tools/behavior-tests/original_locations.py --match chiron-preserve-founding --kind all
```
