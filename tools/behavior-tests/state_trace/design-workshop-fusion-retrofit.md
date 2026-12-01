# Original damaged Scout Fission-to-Fusion retrofit

The pinned Alien Crossfire executable starts the Gaians at Gaia's Landing on the seed-1 flat arid map, at full 1024×768. The private copy of the Gaian source adds `Fusion` and 100 starting energy credits to the opening fixture. The original shows Centauri Ecology and Fusion Power as technology IDs 6 and 10 and 111 credits. Unit 0 begins at tile `(19, 67)` as the independent stock Scout Patrol, prototype 2, with a Fission Plant.

| Original action | Observed result |
| --- | --- |
| Request Ctrl+U before creating a target | The map footer says that no upgrade is possible because there is no superior prototype. The Fission Scout and treasury retain their original values. |
| Inspect the Reactor picker, close it and Apply the Fusion draft | Workshop commits Scout Infantry in slot 64 with reactor ID 2, prototype complete and a 24-mineral design quote. Chassis, weapon, armor and abilities match the stock Scout Patrol. |
| Set Damage Incurred through original Scenario Editor → Edit Unit → Data | Entering 5 shows the `05` draft with native damage still 0. OK stores damage 5. Leaving the editor exposes `Damaged: 50%` on the Fission Scout. The fixture uses the original controls for the damage input. |
| Request the retrofit, decline, then reopen | Operations Director quotes 30 energy credits with 111 available. The default Never mind choice preserves the five native damage points, Fission recipe, movement and treasury. Down focuses Very well. |
| Confirm and inspect the same unit's stack card | The Gaians pay 30 credits and runtime unit 0 changes to Fusion Scout Infantry without changing tile or independent home. Its movement spent becomes 3 thirds and stored damage remains 5. The HUD displays `(1-1-1*2)`, `Already Moved` and `Damaged: 25%`. |

Each transition verifies seven native factions, all original units and bases, the original project and mineral fields, all treasuries and the complete tracked prototype roster. The two checkpoints after confirming retain the same map world and select no ready unit. The stack card click exposes the spent unit's readout. The rendered percentages describe the original readout at the same native damage value. Combat, ordinary healing, higher reactor tiers and retrofits beyond this base are separate scenarios.

The recorder measures the Workshop controls and Reactor cells, original editor fields and their focus, refusal and quote glyphs, both quote choices, and the original map and damage indicators. Rectangles use half-open viewport pixels, with an upper-left origin. Camera-projected tile points retain the recorded viewport dimensions. Raw screenshots, logs and disposable game copies remain in private directories.
