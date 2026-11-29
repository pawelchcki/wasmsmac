# Alien Crossfire original first contact at physical 800×600

The pinned GOG Alien Crossfire original runs under Wine 11.20 on a private, unscaled 800×600 desktop. It starts from the established seed-1 Gaian Citizen arid map. The declared fixture relocates only the Hive Scout from `(1,3)` to fogged `(19,71)` and updates the linked occupancy. Both directed contact words are still zero. [1024×768 first-contact record](../state_trace/first-contact.md).

- **Discovery.** A real `KP_Down` input moves the Gaian Scout from `(19,67)` to `(19,69)` and uses three movement thirds. The original reveals the Hive Scout and opens Communications Officer on Channel 4. The native notice is `[120,68,711,387]`. The trace measures the portrait, message and all three rows. Down moves the native and painted focus from Switch to Main Viewscreen to Close the Channel. The relationship words remain zero while the notice is open.
- **Closing boundary.** Return confirms Close the Channel. Both compact originals settle in MY2102 with pair `0xC801000C`, contact and Truce. The Gaian Scout remains at `(19,69)` and has its move back. The Hive Scout moves to `(17,71)` during the observed intervening turn. The recorder preserves all seven original factions, actors, research and relationship states. A separate private pointer-OK pilot reached the same settled native state. The capture leaves the cause of the difference from the wider same-year result open.
- **Commlink.** Clicking the actual button at `[684,365,790,379]` opens the original contact list. Yang and Truce both paint, and the native list reaches the viewport's right edge. A second click closes the list without further observed world changes. The final camera target is `(19,71)` and the selected-tile HUD reads `(19,69)`. The city caption moves from `[392,235,473,246]` to `[392,139,473,150]` across the recorded view change.

The four checkpoints through Close the Channel focus match the complete wider native state after excluding the wider painted UI, Commlink rectangle and debugger event stream. The final three retain the original compact MY2102 states and explicit native difference fields. The wider reference reports Channel 10 and stays in MY2101. The reason for either difference remains unobserved.

Two fresh original runs matched at all seven checkpoints. The location index lists 92 painted viewport rectangles, 36 native viewport rectangles and 15 parent-local rectangles. Original game assets and raw frames remain private. [Case](cases/crossfire-first-contact-viewport.json), [original recorder](crossfire_first_contact_viewport_original.py), [observations](observations/smacx-gog-2.0-crossfire-first-contact-viewport.json), [asset-free tests](../test_crossfire_first_contact_viewport.py).

```sh
python tools/behavior-tests/original_locations.py --case crossfire-hive-first-contact-close-800 --viewport 800x600 --summary
python tools/behavior-tests/original_locations.py --case crossfire-hive-first-contact-close-800 --checkpoint close-channel --actor-kind unit --owner-slot 2
```
