# Original Classic rival cities and save cadence through turn 110

A fresh stock Classic `terran.exe` process loads the protected [turn-90 `RIVALJAY.SAV`](classic-rival-colony-cadence-turn-090.md). The measured Load selection and confirmation show Citizen, Lady Deirdre and MY2191. The 18 cities, 49 actors, seven faction rosters and digest of sampled fields from all 3,200 tiles exactly match the protected source. The original runs under Wine 11.20 wow64 at 1024×768. It advances 20 ordinary turns in that process.

## Production and rival expansion

At Gaia’s Landing `(67,57)`, project `−27` has 39 minerals in MY2196 and 2 at the MY2197 Operations Director notice that the governor builds a Command Center. The original defaults to Zoom to Base Control. Selecting Proceed at `[183,442,838,462]` and then OK at `[514,472,838,492]` returns to the map. The settled project is Scout Rover design 64 with 2 minerals. In MY2202 the project has 17 minerals and no living Gaian design-64 actor. In MY2203 the first sampled design-64 actor occupies the city tile as owner 1, home 0, native slot 57. The city still selects design 64 and carries 0 minerals. At MY2211 the sampled Rover at that site is in slot 47 and the city has 16 minerals. Slot numbers are sampled positions in the native array. The allocation call, birth timestamp and persistent identity across compaction remain unobserved.

| First sampled rival city | Settled year | Owner slot and native tile | First project and minerals |
| --- | --- | --- | --- |
| Bunker 118 | MY2204 | Spartans 5, `(11,65)` | Plasma Sentinels 324, 10 |
| Relativity School | MY2205 | University 3, `(48,18)` | Synthmetal Garrison 192, 0 |
| U.N. Education Agency | MY2205 | Peacekeepers 7, `(7,45)` | Synthmetal Garrison 448, 10 |

All three start at population 1. U.N. Education Agency switches to Colony Pod project 0 with 0 minerals on MY2208 and has 7 by MY2211. Relativity School has 23 minerals and Bunker 118 has 29 at the final settlement, both on their first sampled projects. The final state comprises 21 cities and 59 actors across all factions and the neutral roster.

The original NETFLASH during the advance to MY2204 reports Sister Miriam’s authorization of the Human Genome Project. New Jerusalem `(74,50)` independently changes its signed project field `−6` to `−39` and mineral stock 49 to 3 across that boundary. The notice supplies no named city, and the sampled native fields do not establish which city holds the authorized project. The Chief Planetologist reports that Hercules has receded from perihelion during the advance to MY2210. Both notices use the actual sole OK at `[182,422,840,442]`. The samples show the notice text and timing. A native climate countdown or change in encounter odds remains unmeasured. No incoming commlink or research chooser appears on this route.

## Original Save and Workshop inspection

| Ordinary turn | Painted year | Original file | Bytes | SHA-256 |
| --- | --- | --- | --- | --- |
| 100 | MY2201 | `RIVALPIG.SAV` | 292,588 | `49436ebcf8d4cb57123fd14f8ddff9a3f4edf9bd14daa54b99e48c601d740748` |
| 110 | MY2211 | `RIVALRAM.SAV` | 293,784 | `11de27d0457d6f7a0fa80c53a37609d9ab9acff116dd7bcfb76b110dce5cf313` |

The original Save selector painted its prior filename, the typed new name and the confirming OK at `[364,502,510,522]` at both boundaries. The default-name OCR disagreed at turn 100, so a separate observer verified the real selected filename glyphs, focus and written bytes, then handed the unchanged MY2201 world to a continuation observer in the same original game process. No game input occurred at the observer handoff. Both saves are unique private originals, and all earlier original saves remained byte-identical. Both same-year Save returns match the measured pre-save native world. The private mount namespace shadows the original embedded save directory in its own owned game directory.

After the turn-110 save, `u` directly opens the original Scout Rover preview. The original shows `SCOUT ROVER`, `COST: 20`, `PROTOTYPE COMPLETE` and `1-1-2`. The first-use guide exposes Continue at `[327,725,624,745]`, and the revealed Workshop exposes Done at `[243,515,348,535]`. The original returned to MY2211 with the same measured world, the same native design-64 record and all 11 save files byte-identical. The scope covers the built design’s inspection. No authoring, upgrade, retirement, subsequent save or turn was performed during it.

The asset-free trace covers one continuous original run with 21 settled map samples, 79 measured checkpoints and 73 inputs after Load. Raw frames, game files, and save bytes remain private.

[Original observation](original-campaign-observations/classic-rival-colony-cadence-reload-turn-110.json) · [Asset-free verifier](../test_classic_rival_colony_turn_110_reference.py)
