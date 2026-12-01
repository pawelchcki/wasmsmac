# Original Spartan aircraft removal at its home base

The pinned Alien Crossfire executable replays the [original Spartan production case](ai-spartan-air-production-contract.md) from the unchanged private `TRACE370.SAV`. All four measured MY2471–74 states match the prior repeat-backed reference. The beginning of this case is the settled MY2474 birth at University Base. The observer verifies the unique Spartan slot `45`, Chaos Penetrator design `327`, home base `2`, tile `(12, 8)`, damage and movement before arming read-only hardware observations. A normal Gaian Turn Complete advances one round.

During native MY2474 processing, the active faction is the Spartans. The original removal entry receives the same healthy aircraft still on its home tile. Movement reads `0` at that entry, compared with `30` thirds at the settled birth. Hold, work `0`, home and tile remain the same. The native destroy wrapper calls the removal routine. The paired return confirms the inventory changes from `46` to `45` and that slot `45` itself was removed. On the settled MY2475 map, the Spartan aircraft set for design `327` is empty. The registry row and University Base's Recreation Commons project and one stored mineral remain.

The watched aircraft dispatch, coordinate-write and battle-compute paths produce no events for this actor before removal. The original call chain does not match the previously observed Hive fuel-loss caller. The trace leaves the reason for removal open and does not infer a flight, battle or fuel event. The separate uninterrupted primary checkpoint also has no Spartan `327` actor. The scoped replay retains the actual differences from that primary world and the complete seven-faction units, cities, relations and native positions. Painted 1024×768 rectangles locate the Gaian year, Turn Complete and map HUD panels. The remote aircraft's locations come from native fields and the observed call frames.

## Re-record

Use the isolated original game, pinned Wine and Windows Python observer and the same owner-only inputs from the production contract. Provide the separately pinned private primary MY2475 receipt to compare the original settled result. The ordinary original actions execute in two new processes. Raw screenshots, full tile data and call addresses remain private.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-spartan-air-dispatch.json \
  --command "python3 tools/behavior-tests/state_trace/ai_spartan_air_dispatch_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_SPARTAN_INPUTS --primary $SMAC_PRIVATE_MY2475 --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output $SMAC_PRIVATE_ARCHIVE --repeat 2 --jobs 1 --timeout 600
```
