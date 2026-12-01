# Original Peacekeeper Needlejet damage recovery and transfer

Two fresh original Alien Crossfire processes load an unchanged, sealed `TRACE460.SAV` at MY2561 and advance two ordinary original rounds. The save already contains one damaged Peacekeeper Chaos Needlejet, design slot 458. The original owner is 7 and the aircraft's native home slot is 17, U.N. Equality Village at (18, 60). The loaded aircraft is parked at Morgan Collections, the captured Peacekeeper base slot 15 at (1, 53).

In the MY2561 round the aircraft stays at Morgan Collections and changes its native order from 0 to 2 while retaining damage 4. In the MY2562 round, the original directly stores damage 0 to the same aircraft's indexed damage byte. At that write the original active faction is 7, the same aircraft is still at Morgan Collections, it has spent 0 movement thirds, and the watched vehicle dispatch has yet to start. The next dispatch enters at the same tile with damage 0. The aircraft advances over ten native tile assignments to U.N. Headquarters slot 6 at (14, 60). It settles at MY2563 with damage 0, order 0, movement spent 36 thirds and work 0. Its native home stays U.N. Equality Village. Three monitored earlier-row removals compact the aircraft from slot 39 to 37 and then 36, preserving its original owner, design, location, rank, work and damage across each compaction.

The three settled aircraft observations agree with the sealed uninterrupted campaign's available fields. The fresh runs preserve unrelated world differences at MY2562 and MY2563. The trace establishes the timing and location of this direct original damage write and subsequent flight. The criteria that selected this damage write or route remain open. Individual continuity across different saved games remains open.

All three settled checkpoints retain all seven factions, their cities, queues, actors and diplomacy. The original Load selector and summary, map controls, and the initial painted Morgan Collections name are measured in 1024×768 top-left viewport pixels with exclusive right and bottom edges. A separate native camera projection locates the occupied Morgan Collections tile, with the original horizontal wrap. The initial aircraft shares that tile with the base. Its independently painted sprite bounds and the later movement animation remain unmeasured. No adjacent prompt required acknowledgment during these two recorded original rounds. Original saves, game assets, raw captures and native writer addresses remain private.

## Re-record

Use the pinned original, Wine and Windows Python observer and the owner-only source save and receipts named in the case.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-peacekeeper-air-repair.json \
  --command "python3 tools/behavior-tests/state_trace/ai_peacekeeper_air_repair_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_PEACEKEEPER_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output $SMAC_PRIVATE_ARCHIVE --repeat 2 --jobs 1 --timeout 600
```
