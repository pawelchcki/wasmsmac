# Original Classic late queue insertion and next-turn persistence

A fresh pinned Classic original loaded the protected T420 `RIVALOAK.SAV`
through the genuine Load controls. The original MY2521 map reproduced the
saved census across all seven factions, 39 cities, 178 actors and the
sampled 80×80 map. The original Gaia's Landing center `[528,312]` located
native base slot 0 at `[67,57]`. All 42 source save digests stayed exact.

Gaia's Landing was building Rover Formers, native project 68, with an
empty waiting queue and no accumulated minerals. The original Queue
picker exposed 19 populated cards and one empty card. Two ordinary
Insert actions followed by OK established Perimeter Defense and Colony
Pod, in that order. Right-clicking occupied slot 1 opened the original
context with Select, Delete, Delete All Items, Save Current List to
Template, and Load Template into List. The measured context contains no
Move action. Other possible routes for reordering remain unverified.

**Select** opened slot 1 in the original picker. Choosing the **Network
Node** card at `[446,285,578,390]` changed the highlighted card and left
the waiting array unchanged. Clicking **Insert** at `[512,505,612,525]`
shifted the original items and produced native waiting values
`[-8,-4,0]`. The original focus moved from occupied slot 1 directly to
empty slot 4. **Cancel** at `[718,505,818,525]` restored `[-4,0]` and
the prior sampled base-record bytes. Repeating the insertion and clicking
**OK** at `[306,505,406,525]` preserved the new waiting order through city
close and reopen. The waiting row clips the Perimeter Defense name, which
is complete on its picker card.

The measured edit preserved the active project, zero minerals, all city
allocations, all actors, camera and the sampled terrain. Other base
records remained byte-exact. The capital's changed bytes included the
waiting count at 76, signed waiting entries starting at 84, and a raw
change from 3 to 131 at offset 51. The meaning of that additional byte
remains unverified. A resample guarded the native city reopen after
animation outside the city-center target changed the first comparison
frame. The failed observation check issued no game action.

On the one ordinary advance, the original presented a Miriam call on
Channel 6. Selecting **No, close the channel** and clicking original
**OK** returned to the settled MY2522 map. Pending and settled samples
both held q68, zero minerals and `[-8,-4,0]`. Reopening Base Control
confirmed all three painted waiting rows on the settled map; the final
close preserved the native world. The one-turn boundary was declared
before launch. Queue execution and later cadence were outside this
recorded route.

The [asset-free observation](original-campaign-observations/classic-rival-colony-cadence-capital-queue-insert-turn-421.json)
contains 34 checkpoints, 29 measured actions and two all-faction settled
states. Two byte-identical projections verify the recorded conversion
from one original game. Original screenshots, native captures and save
bytes remain private. See the [earlier stock waiting-slot Replace
trace](../ui/classic-queue-replace.md) for a separate interaction.
