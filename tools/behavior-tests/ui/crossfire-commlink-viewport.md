# Alien Crossfire Hive Commlink and treaty refusal at physical 800×600

The pinned GOG Alien Crossfire original runs under Wine 11.20 on a private, unscaled 800×600 desktop. The seed-1 flat arid Gaia's Landing opening matches the existing wide native case. The extra opening checkpoint precedes the two declared Gaian–Hive contact writes from 0 to 8. The original game executes every subsequent action. [Wide native route](../state_trace/hive-commlink-negotiation.md), [wide location record](hive-diplomacy-locations.md).

- **Open and hail.** The Commlink button's original paint matches its registration at `[684,365,790,379]`. The contact panel reaches the right edge at `[662,202,800,358]`. The record measures Yang's row, the Council button and Votes 1 footer. World Map holds native focus while the contact panel is open. Clicking Yang opens the portrait.
- **Portrait and choices.** The registered portrait window is `[66,0,766,387]`, with a visible top stroke at y0. The record measures leader portrait and message frames, each displayed dialogue line, all visible original choice rows and their focus, and OK at `[99,337,699,357]`. It also measures the lower Bioscan, secondary inset, both faction/status panes, the Hive HQ pane, and all five observed HUD controls.
- **Refusal and return.** After declining the technology proposals, the treaty opens with acceptance selected. Down moves the painted and native row selection to refusal while Profile retains global focus. The registry retains a hidden dialog and its locally visible child at the treaty stages. Confirming refusal opens further business and paints Truce. Return closes the portrait and restores the same-year map and Commlink focus. The final directed Hive–Gaian words are both `0x8801000C`, with Truce set and Treaty of Friendship clear.

All nine corresponding native checkpoints match the 1024×768 reference, including all seven factions, research, bases, units and treasuries, and all 56 relationship slots. The camera and raw actor records stay fixed during the compact call. This replay starts with known contact. Portrait animation frames, BIOSCAN motion, secondary inset playback, audio and other leaders remain outside the sampled geometry. Game assets, dialogue text and raw frames stay in private captures.

Two fresh original runs matched at all ten checkpoints. The index lists 298 painted viewport rectangles, 88 registered viewport rectangles, and 38 native parent-local rectangles. [Case](cases/crossfire-commlink-viewport.json), [original recorder](crossfire_commlink_viewport_original.py), [observations](observations/smacx-gog-2.0-crossfire-commlink-viewport.json), [asset-free tests](../test_crossfire_commlink_viewport.py).

```sh
python tools/behavior-tests/original_locations.py --case crossfire-hive-commlink-refusal-800 --viewport 800x600 --summary
python tools/behavior-tests/original_locations.py --case crossfire-hive-commlink-refusal-800 --checkpoint treaty-refusal-highlight --match 'Refuse treaty'
```
