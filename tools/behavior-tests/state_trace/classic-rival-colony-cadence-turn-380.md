# Original Classic continuation through turn 380

The same isolated original game continues from the [verified turn-370 save](classic-rival-colony-cadence-turn-370.md). This slice records 11 settled native maps, 34 physical 1024×768 checkpoints and 33 original inputs. It preserves all seven faction slots, neutral actors and sampled city, actor and terrain locations.

## Production and population

Morgan Distribution `(57,41)` retains project −44 throughout the interval. Its stored minerals rise from 184 to 360, with no sampled completion or new project notice in this slice. Morgan Solarfex `(44,56)` remains population 1 and project 265, with 7 minerals at MY2471 and 37 at MY2481. Hole of Aspiration `(70,20)` remains under Believer ownership and grows from population 1 to 2 on MY2472. At MY2479 it has project 391 and 23 minerals. At MY2480 it has project 395 and 1 mineral. A native owner-6 Plasma Garrison, design 391 with home 31, is now at the city. The trace measures the city transition and actor census. It has no direct production allocator receipt.

Gaia’s Landing `(67,57)` grows from population 5 to 6 at MY2472. Its measured worked-tile mask changes from 16477 to 16605, and the specialist count stays zero. Nutrients go from intake 11 and surplus 1 to intake 12 and surplus 0. Minerals go from intake 5 and surplus 0 to intake 6 and surplus 1. Its existing project 68 stocks grow from 19 to 28 by MY2481. Both Gaian Rover Formers keep their original native orders and unchanged target tile item words. The older Rover’s earlier damage stays at 2 through the final settlement.

## Original Save and receipt recovery

At painted MY2481 the original creates `RIVALJUN.SAV` via actual OK `[364,502,510,522]` and returns to the strict map. The protected output is 304,372 bytes with SHA-256 `513219b04cfee3df613ab13e7a2b682293af92046057466b3487d38e8de7525e`. All 37 prior files retain exact bytes. The measured native Save seam is invariant, with 38 cities and 156 actors including neutrals.

A local observer bug interrupted the aggregate writer after original Save and strict map return had both been recorded. The recovery uses the already recorded ordered frames, per-stage native readbacks, original guarded control crops, recorder inputs and genuine Save receipt. A read-only check independently matched the still-parked process, final native world, two watched tiles, all-city allocation table and all 38 original live and protected file checksums. Recovery issued zero new game inputs. Original raw frames and save bytes stay owner-private.

[Original observation](original-campaign-observations/classic-rival-colony-cadence-continue-turn-380.json) · [Asset-free verifier](../test_classic_rival_colony_turn_380_reference.py)
