# Original Peacekeeper Maritime Control Center installation

Two fresh original Alien Crossfire processes load unchanged `TRACE580.SAV` in MY2681 and take ordinary turns through MY2685. Morgan Antimatter is the Peacekeeper city at (4, 76). At Load it has native city slot 8, project −80 and 338 stored minerals. Native project registry index 10 reads −1.

The Chief Planetologist’s asteroid notice opens in native MY2682. The native city roster already lacks four Hive cities present before the turn. University Base at (12, 8), old slot 2, is the sole removed slot before Morgan Antimatter. Morgan Antimatter retains its owner, name and tile at slot 7. Every retained native city follows the observed compaction. Registry indices 0 and 6 move from old slot 2 to −2, and indices 2, 3 and 7 move from old slot 6 to 5. The recording measures the asteroid notice and actual OK. Maritime index 10 still reads −1.

At settled MY2684, Morgan Antimatter still holds project −80 and 358 stored minerals. The original completion notice for pending MY2685 opens while the native calendar still reads MY2684, turn 584. The registry already assigns the Maritime Control Center to city slot 7. The city still has project −80 with six minerals. Original OK brings the session to the settled MY2685 world, where the registry stays assigned and the city's current project becomes Hologram Theatre, −11, with six minerals and an empty waiting queue. Index 10 is the only registry entry changed at the completion boundary. The original completion routine and allocation criteria remain outside the observed scope.

The project registry and city queue agree with the sealed uninterrupted campaign at Load, completion and settlement. Other later unit differences are preserved. All five settled and two paused original observations retain every faction, native cities and actors, and their locations. The Load selector and summary, map HUD, asteroid and project notices and actual OK controls use measured top-left 1024×768 viewport rectangles. The project site coordinates are native map tiles. Saves, game assets, and raw original screenshots remain private.

## Re-record

Use the pinned original, Wine and Windows Python runtime and the owner-only save and receipts named in the case.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-peacekeeper-maritime.json \
  --command "python3 tools/behavior-tests/state_trace/ai_peacekeeper_maritime_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_MARITIME_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output $SMAC_PRIVATE_ARCHIVE --repeat 2 --jobs 1 --timeout 600
```
