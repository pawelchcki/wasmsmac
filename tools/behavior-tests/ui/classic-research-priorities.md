# Original Classic Set Research Priorities

Two fresh stock Classic originals reach the [Gaian MY2101 landing](classic-landing-locations.md). The Headquarters **Set Research Priorities** row opens **Confirm Research Priorities**. Explore is checked by default. Discover, Build and Conquer are unchecked.

| Original action | Measured bounds in the 1024×768 viewport | Visible result |
| --- | --- | --- |
| Headquarters → Set Research Priorities | `[140,400,423,420]` | Four labelled choices and one OK button |
| Check Discover | Checkbox `[185,362,203,380]` | Discover gains a checkmark and highlight. Explore remains checked. |
| Click OK | `[182,436,839,456]` | Chooser and HQ cascade close. The top-level Menu remains visible on the map. |
| Use the still-visible HQ heading and reopen Research Priorities | HQ `[5,367,133,384]` | Explore and Discover both remain checked. |
| Uncheck Discover, click OK and reopen | Same measured checkbox and OK | Explore is once again the sole checked choice. |
| Click OK, then Menu | Menu `[11,531,117,545]` | The top-level Menu closes and the original map remains visible. |

The 14 matched checkpoints index the menu and HQ cascade, dialog and prompt paint, each checkbox and row, checked and highlighted state, the OK control, and acted-on pointer positions. The dialog offers one measured OK control. The inner frame is measured from its continuous original edges. A wider exploratory color sample also picked up map pixels, whose differing bounds are retained in the source receipts. Native priority bits, active research target, downstream research effects, and alternative keys are outside this trace.

Each original keeps the same seven native faction rosters, seven cities and units with their positions and sampled production and actor fields, and a digest over item and landmark fields from 3,200 map tiles. Gaia’s Landing and its Scout Patrol share tile `(36,30)` in the first run and `(26,58)` in the second. The evidence retains every faction’s native sites separately for the two stock maps. The trace uses no editor, Save Game, or turn advance.

[Declared case](cases/classic-research-priorities.json) · [Original observations](observations/smac-gog-classic-research-priorities.json) · [Asset-free verifier](../test_classic_research_priorities_reference.py)
