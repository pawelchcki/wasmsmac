# Original stock rival Scout removals

The pinned original GOG Alien Crossfire repeats the seed-1 40×80 arid Gaians/Citizen campaign with the stock seven factions. The human uses the same Hold and Turn Complete route as the frozen stock expansion trace. The new case checks every available frozen checkpoint through MY2128 and arms its original observer at settled MY2126. [Frozen stock campaign](ai-rival-expansion-stock.md)

The observed native destruction and removal calls each pair with their actual returns. All five targets have original Scout Patrol design ID 2, no assigned raw home slot, zero damage, and zero movement spent at removal entry. All five calls occur while the removed Scout's faction is active and before its recorded movement dispatch.

| Native turn | Active faction | Scout tile | Slot at removal | Native actor count |
| --- | --- | --- | ---: | --- |
| MY2126 | Hive | [34,2] | 1 | 12 → 11 |
| MY2126 | University | [5,7] | 1 | 11 → 10 |
| MY2126 | Morgan | [30,52] | 1 | 10 → 9 |
| MY2126 | Peacekeepers | [7,59] | 3 | 9 → 8 |
| MY2127 | Believers | [3,13] | 2 | 8 → 7 |

The observer binds each removal to the same original call edge. It reads the prior check's zero result and the raw unit byte at that edge, along with the live terrain altitude, visibility and territory bytes. The meaning of the original check and the unit byte remain unverified. The native removal return observes each surviving record compacted past the removed slot. Each observed survivor field is preserved across the individual removal itself. Spartan Scout Rover records survive both settled turns. The original battle-entry hook observes zero calls during the bounded native interval. Other possible removal circumstances remain open.

Two fresh originals agree on 38 native events and three settled worlds, preserving all seven factions, seven bases, each surviving actor, and recoverable 1,600-tile native map censuses. The baseline preserves the original Scouts' tiles and visibility. The original Gaian map paints four independently measured glyphs at each 1024×768 checkpoint. Painted removal positions remain unobserved. Original raw artifacts stay private.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-stock-scout-removals.json \
  --command "python tools/behavior-tests/state_trace/ai_stock_scout_removals_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-stock-scout-removals.json \
  --repeat 2 --jobs 1 --timeout 600
```
