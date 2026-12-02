# Original Classic continuation through turn 150

The same original Classic process continues after the [verified turn-130 Save](classic-rival-colony-cadence-turn-130.md). The MY2231 map matches the previous all-seven-faction native city and actor census plus the digest of sampled fields from all 3,200 map tiles. A read-only observer change introduces no game input. The original runs under Wine 11.20 wow64 at 1024×768 through MY2251. The trace records 21 settled map samples, 70 viewport checkpoints and 69 original inputs.

## Rival city growth, production and owner change

A home-9 Peacekeeper Colony Pod occupies `(5,29)` in the MY2236 census. In MY2237 that tile first holds U.N. Humanity Base, owner 7, population 1, project 448 Synthmetal Garrison and 10 minerals. The Pod is absent at the site. Native samples do not establish persistent actor identity or the exact founding instruction.

| Settled year | Owner | Active project | Minerals | Sampled actor on the city tile |
| --- | --- | --- | ---: | --- |
| MY2237 | Peacekeepers 7 | Synthmetal Garrison 448 | 10 | None |
| MY2239 | Peacekeepers 7 | Synthmetal Garrison 448 | 22 | None |
| MY2240 | Peacekeepers 7 | Recon Rover 452 | 0 | Peacekeeper Synthmetal Garrison 448, home 22 |
| MY2250 | Peacekeepers 7 | Synthmetal Garrison 448 | 23 | None |
| MY2251 | Hive 2 | Plasma Garrison 130 | 0 | Hive Plasma Sentinels 131, home 1 |

The city keeps its name, location and population 1 at the owner change. These samples bound the transition to the MY2250–2251 turn. No original combat, capture order or capture announcement was witnessed at this site. The final MY2251 census contains 23 cities and 83 actors, including neutrals.

## Original research and Workshop offer

During the advance to MY2244, the original NETFLASH reports Provost Zakharov authorizing The Human Genome Project. The actual OK at `[182,422,840,442]` returns to the measured map. Over the same transition University Base `(55,31)` changes from project 201 and 2 minerals to `−39` and 6. The notice identifies the faction but supplies no city. Project location and completion are outside this trace.

During the advance to MY2248, the original announces Doctrine: Flexibility with OK `[252,649,772,669]`. The ensuing Operations Director prompt offers to view proposed designs. The original focuses `NO.` at `[182,340,839,360]`, shows `YES.` at `[182,362,839,382]` and accepts the displayed default through OK `[182,392,839,412]`. The cadence branch preserves ordinary play; the [separate protected turn-130 Workshop fork](classic-rival-colony-turn-130-rover-formers-authoring.md) verifies design authoring without changing this continuous branch. No Workshop queue, research priority or original faction settings were changed here.

## Original Save boundaries

| Ordinary turn | Painted year | Original file | Bytes | SHA-256 |
| --- | --- | --- | ---: | --- |
| 140 | MY2241 | `RIVALOWL.SAV` | 295,560 | `4261b1131765054a3fe89eb816a13929ba98a527c403639e443130413280dc33` |
| 150 | MY2251 | `RIVALYAK.SAV` | 295,680 | `b08722a1080302636171d70af267bdf945a500bc4cf4ec27d0e3af000c58f86c` |

Both tested original Save routes include the scrolled file list, focused previous alias, newly typed name and actual OK `[364,502,510,522]`. The 13 files entering the epoch and the new turn-140 file remain byte-exact. Both original Save boundaries return to the same-year map with all sampled native fields unchanged. Save bytes and raw original screens remain owner-private.

[Original observation](original-campaign-observations/classic-rival-colony-cadence-continue-turn-150.json) · [Asset-free verifier](../test_classic_rival_colony_turn_150_reference.py)
