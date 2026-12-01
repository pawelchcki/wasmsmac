# Original TRACE630 Doctor assignment and later Gaian world

This original Alien Crossfire replay uses the same private
`TRACE630.SAV` and independently checks the [Hab Complex replay](ai-late-hab-complex-contract.md)
as its exact 16-checkpoint prefix. The 237292-byte save has SHA-256
`7033b9e8a4d2d1826ee135cb6e2cccb389b42de0b71b70ed96360eeb9255ec68`.
The original runs on Wine 11.20 at 1024×768. The case pins the prefix,
the primary Doctor confirmation and riot-ended receipts, and the five
settled MY2733–MY2737 comparison worlds.

[Case](cases/ai-late-riot-remedy.json) · [Observation](observations/smacx-gog-2.0-ai-late-riot-remedy.json)

## Original Doctor selection

The prefix opens Gaia's Landing from the original MY2733 Psych
Chaplain riot notice. At native 633, the city is population 8 at
(19,67), with 8 workers, 0 specialists, worked mask 511, and installed
facilities [1, 3, 24]. The replay clicks (289,652) and measures the
actual citizen job chooser. Worker starts selected. The chooser also
shows Technician, Doctor, Librarian, OK and Cancel. The full painted
Doctor row measures `[212, 383, 809, 403]`, with a visible +2 Psych
caption. The original source's OCR receipt used a smaller row crop.

Clicking (260,392) selects Doctor, while the city's native workers,
specialists and worked mask retain the previous values. The actual
OK at `[213, 441, 508, 461]` confirms the choice. The city then has 7
workers, 1 specialist with code 1, and worked mask 255. Population and
the Hab Complex remain. Escape returns to the map. One ordinary Turn
Complete settles MY2734, where the original displays **The drone riots
at Gaia's Landing have ended** at `[293, 589, 551, 599]`. The Doctor
is still assigned.

## Original continuation and divergence

Two fresh originals match the 16-checkpoint prefix and all nine
new checkpoints, including their complete private worlds and all
seven treasuries. Both proceed through MY2737 with no further city
orders. Gaia's Landing (19,67) and Garden of Paradise (13,67) remain,
with populations 8 and 7 and one Doctor each. The final map has eight
Gaian units at four native tiles, grouped by design and location in the
trace. The watched tile (5,29) is empty. The private worlds retain all
individual actors, queues, relationships and terrain. Each final turn
has three distinct sampled frames. The published trace indexes 57
viewport rectangles and 96 points.

The uninterrupted world also has the two cities through MY2736. At
settled MY2737 it has no Gaian cities and nine Gaian units at (5,29),
three design 0, one design 1 and five design 65. The case records the
fresh original's different outcome and leaves the cause of the
uninterrupted change open. The recorded boundary is the settled map,
before any later building, relocation, or citizen input.

```sh
python3 tools/behavior-tests/original_locations.py --match ai-late-riot-remedy --kind all
```
