# Original stock Classic opponent opening turns

Two fresh stock Classic originals start as the Gaians under Standard Rules and match the [prior MY2101 landing](classic-landing-locations.md). Each independently generated 80×80 world advances three ordinary turns through MY2104. The player leaves the starting Scout in place and uses only the original Turn Complete, Yes and OK controls. The Operations Director starts with Cancel selected on every turn in this trace.

| Original control | Measured bounds at 1024×768 | Result |
| --- | --- | --- |
| Turn Complete | `[783,572,1016,595]` | Operations Director warning opens |
| Yes, end the turn | `[272,362,749,382]` | Yes takes focus |
| OK | `[272,392,749,412]` | New year settles with the sampled rival production and unit changes |

The scope includes ten matched presentation checkpoints and nine physical input receipts. The runs contribute eight settled native world snapshots in total, with all cities, actors, seven faction slots and any neutral units. Native positions use staggered map tiles. Title, warning text, selectable rows, focus, footer and HUD controls use half-open viewport rectangles. The native roster, production fields and item and landmark signature over 3,200 tiles match each run’s same-year baseline at the warning and Yes-only checkpoints.

All six rivals switch from Scout Patrol (design 2) to Colony Pod (0) by MY2102. Their starting mineral stocks are six and their new values are eight or nine. At MY2103 both Morgan Industries cities switch to Synthmetal Sentinels (256), and both Sparta Command cities switch to Scout Rover (320). The Peacekeeper base keeps Colony Pod in the first run and returns to Scout Patrol in the second. Both worlds still have seven city sites at MY2104. Neither run observes a newly founded rival base in this window.

| Native observation | First original | Second original |
| --- | --- | --- |
| Gaia’s Landing and player Scout tile | `(61,57)` | `(77,43)` |
| Actor counts including neutrals, MY2101→MY2104 | `7 → 8 → 8 → 8` | `8 → 11 → 12 → 12` |
| First-round movement of the six initial rival designs | Five move. The Peacekeeper Scout remains at `(24,6)`. | All six move. |
| Actors first visible at MY2102 | Neutral Mind Worms at `(14,66)` | Morgan Alien Artifact at `(69,17)`, Peacekeeper Unity Rover at `(8,36)`, and another neutral Mind Worms at `(10,38)` |

The per-run checkpoints retain both sets of outcomes. They show the actual change of project and resulting measured stock and roster, with the cause of additional actors, exact AI action order, hidden research, RNG and any unobserved between-turn activity outside the scope. Native roster slots describe each checkpoint and may change at roster compaction. There are no saves, editor inputs or injected fixtures. The earlier Classic warning trace covers the original default refusal separately. [First-turn warning](classic-first-turn-warning.md)

[Declared case](cases/classic-opponent-opening.json) · [Original observations](observations/smac-gog-classic-opponent-opening.json) · [Asset-free verifier](../test_classic_opponent_opening_reference.py)
