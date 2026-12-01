# Original TRACE970 zero-reserve facility sale at Resplendent Oak

The fixture uses the owner-sealed 254,680-byte `TRACE970.SAV` from the
uninterrupted original at native 971, MY3071. It pins the save, campaign session,
and native source snapshot. Each replay opens a disposable verified copy of the read-only
source through the visible selector in a fresh 1024×768 pinned GOG Alien Crossfire
process under Wine 11.20. Both fresh loads match all 40 cities and 513 actors in
the sealed native load snapshot. The route then uses ordinary in-game controls.
[Source fixture](cases/t970-oak-sale.json)

Resplendent Oak is native city slot 39, tile (4,38). Its map glyph occupies
[530,307,625,317] after focus through the original World Map. The camera-derived
tile center is (576,288). City Control displays the installed Robotic Assembly
row at [720,168,818,179], with native facility ID 19. The original facility
menu offers Never Mind, Consult Datalinks, a single-base Scrap and Recycle
action [183,443,838,463], and a separate all-bases action [183,465,838,485].

The single-base quote offers 100 energy with Never Mind selected by default.
Activating the separate OK [183,479,838,499] on that default returns to City
Control with the same native world, all-city facility census, and Gaian
treasury of 0. Reopening offers the same 100. Selecting Scrap and Recycle
[183,449,838,469] focuses the action, and only the subsequent OK commits it.
The all-bases action remains unexercised.

| Sampled original boundary | Painted reserves | Painted total income | Painted total maintenance | Painted Oak cost | Native Gaian maintenance counter |
| --- | ---: | ---: | ---: | ---: | ---: |
| MY3071 before sale | 0 | 9 | −16 | 10 | 16 |
| MY3071 after sale | 100 | 9 | −12 | 6 | 16 |
| MY3072 after one ordinary turn | 99 | 11 | −12 | 6 | 12 |

On confirmation, Oak loses facility 19 and retains the other four installed
facilities. Raw mineral intake stays 2 and the active Stockpile Energy project
stays at one stored mineral, with an empty waiting queue. Adjusted intake
changes from 3 to 2, the displayed use stays 1, and surplus changes from 2 to
1. The capital, all support assignments sampled at Oak and the capital, and
four nearby units at (2,38), (4,38), and (6,38) match across confirmation.
A full same-year comparison finds only the Gaian credit change in the core
world and only Oak’s facility removal in the separate 40-city energy and
facility census. The capital’s painted maintenance cost stays at 6.

One Turn Complete leads to genuine Hive build notices at The Drone Mound
(23,5) and Society Grid (17,13), then an original Children of Earth riot with
separate Proceed and OK actions. The native maintenance counter reads 0 while
the riot dialog is pending, then settles at 12. Oak still lacks the plant and
keeps the same direct mineral counters. The replay stops after reopening Energy
Banks in MY3072. It establishes one ordinary settlement after the sale.

Both complete original recordings compare across 33 checkpoints, plus the
load selector and summary. Each state includes a digest of the complete original
native world, all seven faction research and treasury rows, both Gaian city
mineral counters and support rosters, and nearby actors with original positions.
Raw screenshots, game saves, and full native states are preserved outside the
repository in owner-only evidence. The checked-in record contains normalized
measurements and no original game assets.
[Original observation](observations/smacx-gog-2.0-t970-oak-sale.json)
