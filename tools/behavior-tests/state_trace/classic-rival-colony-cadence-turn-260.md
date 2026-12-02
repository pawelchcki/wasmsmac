# Original Classic continuation through turn 260

The same original Classic process starts with the [verified post-save farm order on MY2351](classic-rival-colony-cadence-turn-250.md). The handoff has an identical native state and no intervening input. The slice records 11 settled maps, 35 physical 1024×768 checkpoints and 34 actual inputs. Each settled map contains the complete sampled seven-faction and neutral location rosters.

## The original farm order stays pending

| Original stage | Tile `(67,59)` item word | Road | Farm | Rover order | Movement spent |
| --- | ---: | --- | --- | ---: | ---: |
| MY2351 immediately after issuing Cultivate Farm | 1052678 | Set | Clear | 4 | 6 |
| Settled MY2352 through MY2361 | 1052678 | Set | Clear | 4 | 0 |
| MY2361 after the original Save | 1052678 | Set | Clear | 4 | 0 |

The same owner-1 design 68 Rover Formers stays at `(67,59)`, home 0 and damage 0. The native runtime slot changes from 45 at the handoff to 36 at the close. These are sampled array positions. Contour, the main item and landmark words, and all seven faction item words remain fixed across the observed post-order window. The full 44-byte row digest changes on settled MY2354–2357 and returns to the initial value on MY2358. The record preserves these digests separately from decoded fields. Internal work progress and the meaning of the unclassified tile-byte changes remain unmeasured. The menu’s four-turn label and the ten observed turns with a pending order are distinct observations.

Gaia’s Landing `(67,57)` remains population 6, keeps design 68 active with an empty waiting queue, and accumulates minerals from 17 at the handoff to 27 on MY2361. Its sampled city project remains separate from the existing unit’s order.

## Original market notice and rival positions

During the advance to MY2353, the original Chief Economist reports Morgan’s plan to corner the Global Energy Market. The map HUD at the pending checkpoint paints MY2352. Its text states the separate deadline MY2372 and the actual sole OK at `[182,422,840,442]` is acknowledged at `[511,432]`. This record states the painted original deadline and sampled world. Native market stake, timers and a later outcome remain outside this interval.

Morgan Transport `(51,41)` and The Lord’s Grace `(26,34)` first appear at settled MY2358. The former starts at owner 4, population 1, ECM Plasma Garrison 265 and zero minerals. The latter starts at owner 6, population 1, Plasma Garrison 391 and 10 minerals. Hive Hole of Aspiration `(70,20)` first appears at settled MY2360, owner 2, population 1, Plasma Garrison 130 and 10 minerals. The settled snapshots establish the first observed city sites and transitions. Founding unit identity and internal AI selection remain unmeasured.

At painted MY2361, the same original saves `RIVALZAC.SAV` through actual OK `[364,502,510,522]`. The output is 300,224 bytes with SHA-256 `a1ccf68afdae27e608ebda8268b2ef4bba9d609b95c0c845f5d4d80e983044a8`. All 25 entering saves remain byte-identical. The measured native state is invariant across Save and the map returns with 33 cities and 109 actors including neutrals. Raw frames and save bytes remain owner-private.

[Original observation](original-campaign-observations/classic-rival-colony-cadence-continue-turn-260.json) · [Asset-free verifier](../test_classic_rival_colony_turn_260_reference.py)
