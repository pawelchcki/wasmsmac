# Original Classic rival colonies and save cadence through turn 70

Two original Classic `terran.exe` processes load the same protected [turn-50 RIVALEMU.SAV](classic-rival-colony-cadence-turn-050.md). Both original Load confirmations paint MY2151. The source matches each loaded world across all seven native faction rosters, 12 cities, 37 actors including neutral units and the sampled fields for 3,200 map tiles. Wine 11.20 wow64 renders each original at 1024×768. The routes use measured ordinary Turn Complete warnings and genuine informational controls, and leave player unit orders and game rules untouched.

## Observed rival outcomes

The first resumed world stops at the turn-60 Save selector. The second runs for 20 ordinary advances and saves at turns 60 and 70. The sampled native worlds first differ at MY2152. Both first observe Morgan Studios, owner slot 4 and city slot 12 at `(46,38)` on MY2159, with population 1, 10 minerals and an empty waiting queue. The stopped original selects Plasma Garrison 258. The completed original selects Synthmetal Sentinels 256. At MY2161, Morgan Studios has 19 minerals in both worlds and each retains its own project. Total actor counts are 44 and 45, respectively.

The completed original samples these new cities:

| First observed city | Settled year | Owner slot and native tile | Population | Project and minerals on first sample |
| --- | --- | --- | --- | --- |
| Morgan Studios | MY2159 | Morgan 4, `(46,38)` | 1 | Synthmetal Sentinels 256, 10 |
| The Hand of God | MY2165 | Believers 6, `(78,60)` | 1 | Scout Patrol 2, 10 |
| Fecundity Tower | MY2167 | Hive 2, `(70,30)` | 1 | Plasma Garrison 130, 10 |

Morgan Studios changes from project 256 and 24 minerals at MY2163 to project −3 and zero minerals at MY2164. The MY2164 native roster includes a Morgan design-256 Synthmetal Sentinels at `(46,38)` and a Morgan Formers at `(42,44)`, both with native home 12. The MY2169 native roster instead has a design-258 Plasma Garrison at `(46,38)` with home 12. The final city retains owner 4 and population 1, with project −3, 4 minerals and an empty waiting queue. The records show sampled roster and location changes. Exact production instructions and an intervening upgrade command remain unobserved.

The earlier Believer From On High at `(9,51)` grows from population 2 to 3 at MY2160, with Recon Rover design 385 selected and 39 minerals. The next settled year first shows a Believer design-385 Recon Rover with native home 7 at `(10,48)`, and its city stock is 16. At MY2171, From On High remains population 3 with Colony Pod project 0, 21 minerals and an empty waiting queue. The final original has 15 cities and 46 actors.

## Original controls and Save receipts

On MY2163 the Operations Director reports Recycling Tanks at Gaia's Landing. The original shows Zoom to Base Control selected. Actual Proceed `[183,442,838,462]` changes focus, then OK `[514,472,838,492]` returns to settled MY2163. At MY2168 the original displays a Doctrine: Mobility breakthrough, with technology text `[382,136,645,175]` and OK `[252,649,772,669]`. The engineers’ proposal follows, with No already focused `[182,340,839,360]`, and original OK `[182,392,839,412]` returns to the game. The trace covers the rendered award and decision. Native Classic technology and negotiation state remain outside its measured scope.

| Ordinary turn | Painted year | Original file | Bytes |
| --- | --- | --- | --- |
| 60 | MY2161 | `RIVALFOX.SAV` | 290,528 |
| 70 | MY2171 | `RIVALGNU.SAV` | 291,204 |

In the stopped original, the prior `RIVALEMU.SAV` is correctly selected in the turn-60 Save field. Its independently sampled pretyping check differs only in the single blinking caret column within the selected rectangle. The recorder stops before typing or confirming. The fresh completed process excludes that measured caret column when checking selected text. In that process each Save records the real filename and OK, a unique protected file, and unchanged sampled native state through the returned same-year map. All earlier Save files remain byte-exact. The private namespace maps the embedded Save directory into its own game directory, with a different inode from the protected source. The raw original saves and frames remain owner-only.

The stopped and completed observations preserve their own original histories. The completed scope contains 21 settled map samples and 74 measured checkpoints, including the original Load controls. Neither scope establishes a general AI decision rule. Loading the turn-70 file is a separate unobserved step.

[Stopped turn-60 observation](original-campaign-observations/classic-rival-colony-cadence-reload-stopped-turn-060.json) · [Completed turn-70 observation](original-campaign-observations/classic-rival-colony-cadence-reload-turn-070.json) · [Asset-free verifier](../test_classic_rival_colony_turn_070_reference.py)
