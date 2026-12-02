# Original Classic Laboratory and contextual Datalinks

Two fresh stock Classic originals reach the [Gaian MY2101 landing](classic-landing-locations.md). The actual Headquarters **Laboratories Status** row opens Laboratory Summary with Technology selected and the Biogenetics graph visible. The Technology list shows Centauri Ecology. Clicking that row switches the graph to Centauri Ecology, which remains visible when Bases is selected.

| Original action | Measured bounds in the 1024×768 viewport | Visible result |
| --- | --- | --- |
| Headquarters → Laboratories Status | `[140,500,423,520]` | Technology tab, Biogenetics graph |
| Click Centauri Ecology | `[15,609,107,619]` | Centauri Ecology graph |
| Select Bases | `[125,576,236,596]` | Gaia’s Landing row, Centauri Ecology graph |
| Click Datalinks | `[265,510,511,530]` | Tech Advances and Centauri Ecology article selected |
| Follow Centauri Empathy | `[724,161,874,201]` | Centauri Empathy article and library selection |
| Click Back | `[264,502,510,522]` | Centauri Ecology article and library selection return |
| Click Exit | `[514,502,760,522]` | Laboratory returns to Technology with the Biogenetics graph |
| Close Laboratory, then reopen from Headquarters | Close `[513,510,759,530]` | The same Technology and Biogenetics view reopens |

Laboratory displays 13 tech cost and zero accumulated throughout. The per-turn value and forecast paint stay at each run’s own original baseline. The first run displays two labs per turn and the second displays one. The checked native world fields include all seven faction rosters, seven bases and units with their positions and sampled production and actor fields, and a digest over item and landmark fields from 3,200 map tiles. These fields remain unchanged throughout each route. The two stock maps are independently generated. Gaia’s Landing and its Scout Patrol share tile `(39,23)` in the first run and `(60,50)` in the second. The evidence retains the other faction sites separately as well.

The 15 checkpoints cover mouse input and in-session navigation at MY2101. Research values are painted readbacks. Hidden Classic research and technology ownership fields are unverified, and this route advances no turn or saves any game. The Headquarters menu paints F2 next to Laboratories Status. The accepted route uses the measured menu row.

[Declared case](cases/classic-laboratory-datalinks.json) · [Original observations](observations/smac-gog-classic-laboratory-datalinks.json) · [Asset-free verifier](../test_classic_laboratory_datalinks_reference.py)
