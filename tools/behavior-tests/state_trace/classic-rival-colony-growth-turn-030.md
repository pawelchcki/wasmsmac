# Original Classic rival colony and save cadence through turn 30

The stock GOG Classic `terran.exe` runs under Wine 11.20 wow64 at 1024×768. One new unseeded 80×80 Gaian world starts at MY2101. It receives ordinary Turn Complete and actual warning inputs with no player unit orders or game-rule edits. The recorder observes all seven playable factions, all native city and actor positions, city population, current projects, mineral stock and waiting queues, plus neutral units and a digest over the sampled fields of 3,200 map tiles.

## Observed original processes

| Original process | Observed boundary | Original Save outcome |
| --- | --- | --- |
| Stock start | 22 settled turns through MY2123. Believer Colony Pod home 5 at `(75,51)` MY2122 and `(75,53)` MY2123. Seven cities and no new rival site. The next original University `SECRETS OF THE HUMAN BRAIN` notice remains unanswered. | Turn 10 `RIVALEGA.SAV` and turn 20 `RIVALBEE.SAV` verified. |
| First fresh Load of turn 20 | Ten ordinary turns through MY2131. Hive Fecundity Tower appears on the final settled year. | Final filename typed and observed. No turn-30 confirmation or file. |
| Second fresh Load of turn 20 | Ten ordinary turns through MY2131. The seven original city sites remain and the Hive Pod is at `(3,37)`. | Turn 30 `RIVALCAT.SAV` verified. |

Both Load routes use the same protected, byte-exact `RIVALBEE.SAV`. Actual title Load Game `[684,494,971,528]`, selector OK `[373,511,519,531]`, and the separately painted Citizen/Deirdre/MY2121 confirmation OK `[206,468,508,488]` lead to the same MY2121 native world. All seven rosters, city fields, actor fields, neutral actors and sampled tile digest equal the live turn-20 source. That agreement holds at the Load seam. The two resumed worlds first differ at their MY2122 sampled states, which contain 24 and 23 total actors. Both show the University research notice, acknowledge its original OK `[181,342,841,362]`, and reach settled MY2124. The captured differences do not establish the source of the divergence.

The first resumed world’s sole preceding Hive Colony Pod samples home city 1 at `(79,39) → (0,38) → (1,37) → (3,37) → (4,38) → (4,40)` from MY2125 through MY2130. At MY2131 the Pod is absent from the Hive roster and Fecundity Tower appears at `(5,41)`, Hive owner 2 and native city slot 7, with population 1, Synthmetal Sentinels design 128, 10 minerals and an empty waiting queue. This is native before/after occupancy evidence. The exact founding instruction, persistent actor identity, and growth or production after the terminal sample remain unmeasured. The second resumed original retains one Hive Pod and has no Fecundity Tower in its saved world.

## Original Save receipts

| Ordinary turn | Painted year | Original file | Bytes |
| --- | --- | --- | --- |
| 10 | MY2111 | `RIVALEGA.SAV` | 286,836 |
| 20 | MY2121 | `RIVALBEE.SAV` | 287,356 |
| 30 | MY2131 | `RIVALCAT.SAV` | 287,668 |

Each completed Save verifies the actual filename field `[362,476,662,496]`, prior selected list row, OK `[364,502,510,522]`, and a unique newly written file under the owned original game’s `saves` directory. The receipt includes byte size, file SHA-256, unchanged earlier files and equal sampled native state through the returned same-year map. The original turn-20 bytes include the prior private Save path. Fresh Load uses an owner-only replacement destination in its own mount namespace, whose inode differs from the original source directory; the source files remain read-only and byte-exact.

The first resumed original stops when OCR misreads the final suffix. Its typed field is independently measurable against the palette glyphs of the escrowed turn-20 `.SAV` source. The second resumed original applies that same observed glyph check before confirmation. The complete turn-30 file belongs to the second resumed world. The record leaves absolute native Classic calendar offsets, mid-turn AI allocator instructions and city formulas outside this scope. The original painted dates and counted ordinary turn boundaries establish the years.

[Original stock start](original-campaign-observations/classic-rival-colony-cadence-origin-turn-020.json) · [First Load epoch](original-campaign-observations/classic-rival-colony-cadence-reload-founding-turn-030.json) · [Second Load epoch](original-campaign-observations/classic-rival-colony-cadence-reload-save-turn-030.json) · [Asset-free verifier](../test_classic_rival_colony_growth_reference.py) · [Independent first-founder pair](../ui/classic-rival-founding-cadence.md)
