# Original TRACE490 mandatory retirement and score flow

A fresh pinned Alien Crossfire process loads a private copy of
`TRACE490.SAV`. The 228684-byte original save has SHA-256
`9d3ab0938c1c1eff65ee55ca3bcb175907a284dd442ec8a462a8236e3097004e`.
The original 1024×768 selector shows that filename and the Load Summary
confirms MY2591, native turn 491. The source was the declared seed-1 40×80
farm/resource campaign on Citizen difficulty with stock factions and
directed research. The case pins the save, primary campaign and original
private checkpoint receipts. [Case](cases/ai-mandatory-retirement-replay.json)

The player held the Gaian units and used the original Turn Complete action.
The two fresh runs reproduce the Hive Virtual World progress and build
notices in the late turns. The Garden of Paradise support dialog appears
twice at native MY2599. Each time, its default is Zoom to Base Control.
The replay selects Proceed and confirms with the measured OK, following the
primary route. The modal says a Recon Rover has been disbanded. The recorder
retains the complete native before and after worlds.

## Terminal boundary

The last settled map shows MY2599 at native turn 499, with the original
Turn Complete visible, 30 bases and seven faction slots. Both first fresh
replays counted 84 native units there. The primary counted 82. After one
ordinary Turn Complete, the original shows **END OF GAME**, **MANDATORY
RETIREMENT YEAR**, **M.Y. 2600**, and **END OF GAME**. The modal uses native
turn 500 and the sole OK measures `[181, 442, 841, 462]`. The original
primary and both fresh runs retain the same living faction slots (Gaian 1,
Hive 2 and Peacekeepers 7), with the other four slots still registered.

The initial independent pair stops at the original modal before OK. Its
complete private worlds have 83 and 85 native units on turn 500. The
published repeat scope keeps the calendar, modal, factions, cities and
painted geometry. The final score pair also has 83 and 85 terminal units.
The changing unit data remains in the private checkpoints.

## Original score flow

A fresh pair takes the measured OK at `(511, 452)` after capturing that
same original modal. The original Gaian Alpha Centauri Score shows
population `+14`, commerce `+2`, technology `+22`, rare life forms `−9`,
and total `29`. The Score Close opens Planetary Archives, which shows a 1%
Alpha Centauri Rating. Its Close opens Highest Score, where the actual
entry names Lady Deirdre, Gaians, and `1% M.Y.2600`. The capture ends at
Highest Score before activating its Close. In each replay, the complete
native world stays equal from the retirement modal through Highest Score.

The linked observation locates the original controls, score rows and
values, Archives title and rating, Highest Score icon rows, visible rank
frames and the native Gaian city tiles. Viewport bounds are half-open
pixels. All native player slots, cities, actor positions, queues, research,
relationships and the map are held in owner-only records. Raw save bytes
and original frames remain private. All 19 published checkpoints match
across two fresh originals. The 15 complete checkpoints before native 500
match byte-for-byte, and the final four differ in unrelated native units
and their locations.

[Original observation](observations/smacx-gog-2.0-ai-mandatory-retirement-replay.json)

```sh
python3 tools/behavior-tests/original_locations.py --match ai-mandatory-retirement-replay --kind all
```
