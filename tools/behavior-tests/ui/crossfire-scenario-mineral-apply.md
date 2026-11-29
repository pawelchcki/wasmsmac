# Alien Crossfire Edit Minerals commit at physical 800×600

The pinned GOG Alien Crossfire original runs under Wine 11.20 on a private, unscaled 800×600 desktop. The opening uses the same synthetic arid map, seed 1, Gaian Citizen setup and map camera as the compact Scenario Editor capture. The route matches all 15 original checkpoints through the typed draft in the [cancellation trace](crossfire-scenario-editor-viewport.md).

The Edit Minerals field initially selects 9. Typing 12 changes the field while the city record still holds 9. The measured OK button at `[179,323,397,343]` commits 12 at Gaia's Landing in MY2101. The recorder compares the complete seven-player snapshot before and immediately after OK. Only Gaia's Landing's mineral stock differs across the guarded world, treasuries, facility masks, seven production queues, and 64 Secret Project slots. Formers remains the current project.

The 16 measured production cells show nine stocked, then 12 stocked. The painted estimate falls from seven turns to four. Reopening Edit Minerals selects the committed 12. Cancel returns to the same 12-stock city. Ctrl+K deactivates the editor, sets the native flag word to `0x20` and preserves the editor-used bit. Returning to the same native city shows 12 stocked, four turns and 11 energy. Edit Base is absent.

Turn Complete then opens the actual Operations Director warning about the unmoved Scout. Cancel is selected initially. Down selects Yes, end the turn, and clicking the measured OK at y214–234 proceeds in the normal game. MY2102 shows 13 minerals, 12 treasury credits and the same Formers project. The stock city paints 13 filled cells and a three-turn estimate. The end-turn checkpoint also accounts for all seven available original faction research records, city/production states, units, and treasuries. Six opponents move and change their native production project ID from 2 to 0, while the human Scout and the camera hold their tile. University has acquired technology ID 3. The two state transitions have separate recorded snapshots.

Two fresh runs matched at all 27 checkpoints. The location index lists 811 physical viewport rectangles across the original field, selection, footer, city project, production cells, forecast, warning choices and map HUD. The case follows one seeded normal turn after the confirmed write, within the same original process. Original binaries, screenshots and runtime captures stay private.

[Case](cases/crossfire-scenario-mineral-apply.json), [original recorder](crossfire_scenario_mineral_apply_original.py), [normalized observations](observations/smacx-gog-2.0-crossfire-scenario-mineral-apply.json), [asset-free tests](../test_crossfire_scenario_mineral_apply.py).

```sh
python tools/behavior-tests/original_locations.py --case crossfire-scenario-mineral-apply-800 --viewport 800x600 --summary
python tools/behavior-tests/original_locations.py --case crossfire-scenario-mineral-apply-800 --checkpoint city-next-year --match 'Mineral cell 13'
```
