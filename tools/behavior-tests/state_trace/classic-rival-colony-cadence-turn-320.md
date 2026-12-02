# Original Classic continuation through turn 320

The same original Classic process continues from the [post-save Solar Collector order at turn 310](classic-rival-colony-cadence-turn-310.md). This slice records 11 settled maps, 35 physical 1024×768 checkpoints and 34 actual inputs. The original observer follows both distinct Gaian Rover Formers and both native map tile rows while accounting for all seven faction and neutral actor and city locations at settlement.

## Original pending orders on two tiles

| Original stage | Older Rover at `(67,59)` | Newer Rover at `(68,58)` |
| --- | --- | --- |
| After original order at MY2411 | Order 4, spent 0, road set, farm clear | Order 7, spent 6, solar clear |
| MY2412–2421 settled maps | Order 4, spent 0, road set, farm clear | Order 7, spent 0, solar clear |
| Returned to map after MY2421 Save | Order 4, spent 0, road set, farm clear | Order 7, spent 0, solar clear |

Both actors retain owner 1, design 68, home 0 and damage 0. Their sampled array slots at the final Save are 21 and 85. The older tile retains main item word `1052678`. The newer tile retains main item word `1052674` at native byte offset 103576. The source preserves direct rows and full row digests at each sampled checkpoint. The original six-turn menu quote and the ten later settlements with a pending order are separate observations. Internal work counters were outside the verified reader.

Gaia’s Landing remains population 7, keeps active design 68 with an empty waiting queue, and advances from 9 to 19 minerals across the settled snapshots. The original received no further player unit orders in this interval.

## Original rival and saved boundaries

During the advance to MY2415, a genuine University NETFLASH announces The Command Nexus while the underlying HUD still paints MY2414. The trace preserves the measured original OK `[182,422,840,442]`, followed by the strict MY2415 map. Completion of The Command Nexus remains outside these observations.

Loaves and Fishes `(4,64)` remains a Believer city. Its sampled Plasma Garrison 391 changes to native project 387 with 1 mineral at MY2418 and reaches 7 minerals on MY2421. Morgan Mines `(44,56)` is still present on MY2420 and is absent on MY2421. The trace contains no notice or direct event explaining the disappearance.

At painted MY2421, the same original saves `RIVALDEW.SAV` through actual OK `[364,502,510,522]`. The protected output is 303,156 bytes with SHA-256 `3565ca2fa563fb910819d0be3fafc2c9eed725bf5d3fdc350296067688c71440`. All 31 entering files remain byte-identical. The measured native state is invariant across Save and the map returns with 37 cities and 140 actors including neutrals. Original frames and save bytes stay owner-private.

[Original observation](original-campaign-observations/classic-rival-colony-cadence-continue-turn-320.json) · [Asset-free verifier](../test_classic_rival_colony_turn_320_reference.py)
