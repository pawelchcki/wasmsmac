# Original Classic waiting-slot Replace

Two fresh stock Classic originals reach the [Gaian MY2101 landing](classic-landing-locations.md). Gaia’s Landing is building Formers (native design 1) with 12 minerals and no waiting rows. In the actual Queue picker, the player inserts Scout Patrol (design 2) and Colony Pod (design 0), then confirms this initial queue with OK.

| Original action | Source bounds in the 1024×768 viewport | Observed waiting queue |
| --- | --- | --- |
| Left-click the occupied second waiting row | Colony Pod glyph `[149,615,223,626]` | Picker opens with slot 2 and Colony Pod focused |
| Select Formers | Card `[446,69,578,174]` | Scout Patrol, Colony Pod |
| Click Replace | Button `[409,505,509,525]` | Scout Patrol, Formers, also visible in native queue while the picker remains open |
| Click Cancel | Button `[718,505,818,525]` | Scout Patrol, Colony Pod, restored in the city and native queue |
| Open the second row, select Formers, and click Replace again | Same measured row, card, and button | Scout Patrol, Formers |
| Click picker OK | Button `[306,505,406,525]` | Scout Patrol, Formers persists through city close and reopen |

The 19 checkpoints agree on physical geometry, selection, and the scoped production state. The record includes all eight original waiting rows, the five populated production cards and their focus outlines, and the six picker controls. Formers stays the current project and the mineral stock stays at 12. Each capture checks all seven native faction rosters, seven cities and actors and their coordinates, and a digest over the 3,200 sampled map tiles. Sampled world fields within each run stay unchanged except the intended waiting queue. The original random maps differ between runs. Gaia’s Landing and its Scout Patrol share tile `(56,30)` in the first run and `(31,47)` in the second. The trace preserves every faction’s native sites separately for each run.

This scope covers one occupied waiting slot and in-session reopen. It uses no Save Game, editor, or turn advance. The [queue template and row deletion](classic-queue-template.md) and [Delete All and queue persistence](classic-queue-persistence.md) have separate original traces.

[Declared case](cases/classic-queue-replace.json) · [Original observations](observations/smac-gog-classic-queue-replace.json) · [Asset-free verifier](../test_classic_queue_replace_reference.py)
