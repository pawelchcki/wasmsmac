# Alien Crossfire Secret Project assignment at physical 800×600

The pinned Alien Crossfire original runs under Wine 11.20 in a private, unscaled 800×600 display. It uses the synthetic arid seed-1 opening at Gaia's Landing, with the same setup and 23 measured checkpoints through the selected Weather Paradigm row as the [compact Scenario Editor cancellation case](crossfire-scenario-editor-viewport.md).

The Weather Paradigm is Available before confirmation. Its project picker OK opens the original Select Loc/Status of Project chooser. The chooser has two status rows and seven city rows. It paints each city's name and faction, joined in the trace to the original city ID, owner and map tile. Reset to unbuilt starts selected. Two Down inputs focus Set to destroyed, then Gaia's Landing at `[149,254,649,270]`. All 64 original project assignment slots remain unbuilt until the location OK click.

Clicking that OK at `[149,395,397,415]` assigns original project index 2 to native base slot zero, Gaia's Landing at tile `[19,67]` under the Gaians. Base Facilities immediately shows The Weather Paradigm at `[607,72,716,81]` beneath Headquarters. The trace compares the complete guarded world, all seven treasuries, city facility masks, all seven production queues and all 64 project assignment slots. The project slot is the only change in those records. The city retains Formers and 9 minerals, and the camera and all actors remain fixed.

Reopening the project picker shows Gaia's Landing in The Weather Paradigm's status cell. The reopened location chooser still initially focuses Reset to unbuilt, with the native assignment intact. The painted Cancel returns to the same city with the project still assigned. Ctrl+K disables the editor and retains the editor-used bit in native flag word `0x20`. Opening Gaia's Landing again shows the same project in Base Facilities and the ordinary city controls. Closing it restores the normal map.

Two fresh original runs matched at all 37 checkpoints. The location index lists 1,188 half-open physical viewport rectangles across the visible choices, statuses, text, focus, scroll controls, footer and city facilities. The case covers one positive assignment, same-session readback and cancellation from the default location. Original binaries, screenshots and runtime captures remain private.

[Case](cases/crossfire-scenario-project-apply.json), [original recorder](crossfire_scenario_project_apply_original.py), [normalized observations](observations/smacx-gog-2.0-crossfire-scenario-project-apply.json), [asset-free tests](../test_crossfire_scenario_project_apply.py).

```sh
python tools/behavior-tests/original_locations.py --case crossfire-scenario-project-apply-800 --viewport 800x600 --summary
python tools/behavior-tests/original_locations.py --case crossfire-scenario-project-apply-800 --checkpoint gaia-focused --match "Gaia's Landing" --kind all
```
