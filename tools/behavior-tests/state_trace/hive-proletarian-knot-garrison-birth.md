# Original Proletarian Knot Garrison production

Two fresh GOG Alien Crossfire originals loaded independent read-only copies of `TRACE1010.SAV` at MY3111. The source is 268,148 bytes, SHA-256 `b93b80c1ea3c1b2077551e5bb7fa88eb42bf3b4ebc22c8122bdcc4d9d6ff9bef`. Each replay used one genuine Turn Complete and the measured original acknowledgments. The recorder used no save inputs or game-state writes. Both isolated runtimes hid the primary game.

The original production entry resolves the current base pointer to Hive Proletarian Knot, faction 2, city slot 7, tile `(31,1)`. It enters with project 131 and 1,665 minerals. The allocator request is design 131, owner 2, tile `(31,1)`. Registry readback on both allocator edges reports the active, prototyped **ECM Stasis Garrison**. The allocator increases the native unit count from 777 to 778 and returns slot 777. The new native row reads owner 2, design 131, home city 7, `(31,1)`, order 0 and movement spent 0.

Inside the same production frame, the selector returns project `−69`. The original commit receives that exact value and changes the project to `−69`. Production returns with the same allocated actor and 1,744 minerals. Three later selector-and-commit pairs leave project `−69`, briefly choose 131, then restore `−69`, all while native turn 1011 is still active. The trace records those decisions without assigning an AI scoring rule.

The settled MY3112 census counts 28 Hive design-131 actors at the city tile, up from 27 before the turn. Slot 777 reads `(17,1)` at settlement. The allocator-linked identity is observed through production return. The later slot readback stands on its own because a sampled slot can hold a different unit after the intervening roster changes.

Both replays match at 20 hardware events, six full sampled native worlds, and eight measured 1024×768 stages. Actual controls include the Turn Complete label `[839,579,957,589]`, the two notice OK buttons `[182,422,840,442]`, and the Riot choice **Proceed** `[183,442,838,462]` and the separate OK `[514,472,838,492]`. Relative to the uninterrupted original chronology, fresh Load changes a transient diplomacy peer slot. At settlement the two fresh worlds agree with the uninterrupted city, player, queue and prototype observations. The uninterrupted unit, tile and entity-location observations remain separately recorded. Raw saves, full worlds, native watcher events and frames remain owner-only.

[Normalized original evidence](original-campaign-observations/hive-proletarian-knot-original-garrison-birth.json) · [Asset-free verifier](../test_hive_proletarian_knot_garrison_birth_reference.py)

The location index includes all 4,949 native unit and city tile observations
from the six independently matched snapshots, including the neutral units.
It also retains the two separately grounded actor locations at allocator
return and production return and five actual inputs. The settled slot 777
readback remains a separate observation at `[17,1]`.
