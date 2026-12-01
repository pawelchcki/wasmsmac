# Original Peacekeeper Needlejet assessment and combat

Two fresh original Alien Crossfire processes load the same sealed `TRACE450.SAV` at MY2551. Ordinary original turns replay the recorded three-year [Peacekeeper sortie](ai-peacekeeper-air-sortie-contract.md) through MY2553. The next two rounds cover assessment and a committed attack by the sole Peacekeeper Chaos Needlejet, design slot 458. The game state and the save receive no fixture edits. Original hardware observations pair native calls and follow the aircraft through removal-induced slot changes.

The original makes five assessment calls during the MY2553 round and four during MY2554. They enter and return through the battle routine with native option 0. Computations name actual Morgan defenders at the recorded map tiles. These nine calls leave the aircraft fields unchanged across each call and produce no watched aircraft damage write. The later MY2554 call enters the same routine with option 1 from (19, 57), targeting (19, 59). Both of its battle computations identify Morgan Chaos Rover design 257 in slot 40.

Inside that paired call, the active Peacekeeper aircraft's damage byte changes from 0 to 1. The original removes the Morgan Rover at damage 26. The aircraft moves from slot 45 to 44 because the earlier Rover row is removed. Its native owner 7, design 458, home 6, tile (19, 57) and remaining watched fields match across that compaction. The battle returns 1 and the same aircraft survives at MY2555 with damage 1, movement spent 39 thirds and work 1. The uninterrupted source independently places the same owner/design at the same slot and tile with damage 2. That difference and other original replay differences remain visible. Exact damage in this replay does not establish a universal combat result.

All five settled observations retain all seven factions, their cities, queues, actors and diplomacy. The replay measures the original Gaian map controls and the incoming Spartan communications dialog before and after the Close the Channel choice receives focus. The two combatants are outside that Gaian viewport. Native unit positions use the staggered original map grid. Captured viewport rectangles use 1024×768 top-left client pixels with exclusive right and bottom edges. The sealed saves, private screenshots and raw watched addresses stay out of version control.

## Re-record

Use the pinned original, Wine and Windows Python observer and the owner-only source saves and primary receipts specified in the case and its frozen prefix case.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-peacekeeper-air-combat.json \
  --command "python3 tools/behavior-tests/state_trace/ai_peacekeeper_air_combat_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_PEACEKEEPER_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output $SMAC_PRIVATE_ARCHIVE --repeat 2 --jobs 1 --timeout 600
```
