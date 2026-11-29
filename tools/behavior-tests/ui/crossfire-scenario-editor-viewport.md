# Alien Crossfire Scenario Editor and Edit Base at physical 800×600

The case traces the pinned GOG Alien Crossfire original, under Wine 11.20 on a private, unscaled X display with current and maximum size 800×600. Rectangles are half-open physical viewport pixels measured from original paint. Camera and actor tile coordinates have their own coordinate spaces. The seed-1 Gaia's Landing setup matches the [compact in-game menu capture](crossfire-ingame-menu-viewport.md).

## Observed route

- **Warning and consent.** Scenario → Activate Scenario Editor opens the original score warning. No is focused at `[200,164,597,183]` and Enter dismisses the warning while leaving the parent menu visible. Reopening keeps the same default. Down focuses Yes at `[200,186,597,205]`. Clicking the painted OK at `[200,214,597,234]` activates the editor. The complete observed native flag word goes from `0x00` to `0xE0`. The previously identified active and used bits are both set.
- **Editor map.** The activation notice paints at `[318,361,474,370]`. The editor replaces the center HUD with a measured five-by-five tool grid and M, T and I tabs. T is selected. With the camera and actors held, the editor paints U.N. Headquarters at `[142,67,243,78]`, joined to original base ID 6 and tile `[14,60]`. Gaia's Landing remains at `[392,235,473,246]`. The Gaian visibility bits at the guarded actor tiles retain their baseline values during this rendered reveal.
- **Edit Base.** Return opens Gaia's Landing and the initial Base Control tutorial. Its measured Close exposes the active-editor city's Edit Base button at `[606,231,730,251]`. The 19 measured menu slots contain 14 labeled commands and five separators. Edit Minerals opens with the stock value 9 selected at the input. Typing 12 changes the painted draft. Cancel returns to the same city. Reopening the form selects 9 again, in agreement with the original city record.
- **Secret Projects.** Edit Secret Projects opens a chooser with 12 visible names and statuses. The list starts on The Human Genome Project. Two Down inputs select The Command Nexus and then The Weather Paradigm, the only visible entry labeled Available. The capture records each visible row, name, status, focused face, scroll arrows and thumb, and both footer controls. Cancel returns to the same city without installing a project.
- **Deactivate and return.** The city OK returns to the editor map. Ctrl+K displays the measured deactivation notice at `[310,347,481,356]`. The native word becomes `0x20`. Active is cleared and editor-used remains set. The foreign map label disappears. Reopening Gaia's Landing shows Formers and 11 energy as before, with the Edit Base control absent. The last city OK restores the normal map.

Each of the 28 checkpoints reads the original state of all seven players, their seven bases, seven units, seven treasuries, base facility bits and production queues, and all 64 native Secret Project assignment slots. These values and the native camera stay unchanged. The Gaian Scout stays selected, and city views identify the original city as native ID zero. The capture verifies Cancel and the original score-warning flag lifecycle. Mineral commit, project installation, scrollbar motion, editor persistence on disk, score computation, tooltip timing, and audio content are outside this case.

Two fresh original runs matched exactly at all 28 checkpoints. The location index lists 857 viewport rectangles. Raw game frames and installed assets stay in private capture directories. [Case](cases/crossfire-scenario-editor-viewport.json), [original-only recorder](crossfire_scenario_editor_viewport_original.py), [observation pack](observations/smacx-gog-2.0-crossfire-scenario-editor-viewport.json), [asset-free tests](../test_crossfire_scenario_editor_viewport.py).

From the repository root, inspect the compact rectangles and the paired base label and tile.

```sh
python tools/behavior-tests/original_locations.py --case crossfire-scenario-editor-viewport-800 --viewport 800x600 --summary
python tools/behavior-tests/original_locations.py --case crossfire-scenario-editor-viewport-800 --checkpoint editor-map --match 'U.N. Headquarters' --kind all
```
