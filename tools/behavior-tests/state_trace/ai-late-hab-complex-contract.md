# Original TRACE630 Hab Complex and first observed city growth

The case uses the exact 237292-byte original Alien Crossfire
`TRACE630.SAV` at native turn 631, MY2731. Its SHA-256 is
`7033b9e8a4d2d1826ee135cb6e2cccb389b42de0b71b70ed96360eeb9255ec68`.
The case pins the T630 source seal, the original MY2731–MY2732
settled worlds, and the relevant production, payment, build, and growth
receipts. The recorder uses separate original Wine 11.20 sessions at
1024×768.

[Case](cases/ai-late-hab-complex.json) · [Observation](observations/smacx-gog-2.0-ai-late-hab-complex.json)

## Original production and payment

The original loads Gaia's Landing, base slot 0, owner 1, at native tile
(19,67). The city has population 7, facilities 1 and 3, Rover Formers
project 67, no stored minerals and 511 credits in the Gaian treasury.
Ctrl+B opens the original two-row Locate Base. The replay chooses
Gaia's Landing and Zoom, then actuates the original Change control.

The first production page has 20 visible cards out of 24 native options.
The trace gives their native IDs, card frames and title glyph bounds.
It verifies the painted Hab Complex card at `[581, 393, 713, 498]`
and its original facility ID 24. Pointer focus changes the catalogue
index from 5 to 18. The measured chooser OK at `[512, 505, 612, 525]`
sets the live project to signed −24.

The original Hurry quote gives full payment 256 with reserves 511.
Never Mind is initially selected. The replay selects Spend 256 Energy
Credits at `[212, 398, 809, 418]` and confirms the original OK. The
continuous painted OK face measures `[212, 450, 809, 470]`. Treasury
then reads 255 and mineral stock 64. Hab Complex remains absent from
the city facilities.

## Installation and next-turn growth

The first ordinary Turn Complete leads to the Operations Director
notice in native 632, MY2732. Hab Complex is already in the native
facility registry. The current project is still −24 and population
still 7. Acknowledging the default Zoom to Base Control opens the
city. Its Facilities pane shows Hab Complex at `[720, 154, 794, 165]`.
Current project is now −69 (Stockpile Energy), stock 0, population 7,
stored nutrients 64 and Gaian treasury 256.

After one further ordinary Turn Complete, the Psych Chaplain reports
drone riots at Gaia's Landing. At that notice in native 633, MY2733,
native population and workers are 8, the specialist count is 0 and
the worked mask has changed from 255 to 511. Stored nutrients read 10.
The original city reopened by the notice's OK retains those values
and facilities [1, 3, 24], with Gaian treasury 257. Both notices
record Zoom, Proceed and the right-side OK at `[514, 472, 838, 492]`.
The replay uses the actual default Zoom branch.

There is no matched no-Hab control in this case. It records growth
after installation and the visible riot, with a separate native
population readback. The run ends at the original city screen before
any citizen reassignment or further turn.

The two fresh runs match across all 16 checkpoints, including their
complete native worlds, seven treasuries and measured city resources.
The native capital record at the reopening after the riot matches
the uninterrupted original. At that checkpoint, seven other native
unit records, one other city and queue, one faction record, 14 map
tiles and directed relationship fields differ from the uninterrupted
original. The complete snapshots remain private. The published trace
indexes 246 viewport rectangles and 25 points.

```sh
python3 tools/behavior-tests/original_locations.py --match ai-late-hab-complex --kind all
```
