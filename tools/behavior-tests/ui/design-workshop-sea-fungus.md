# Original Sea Former Plant and Remove Sea Fungus

[Case](cases/design-workshop-sea-fungus.json) · [Observations](observations/smacx-gog-2.0-design-workshop-sea-fungus.json)

The original GOG Alien Crossfire Workshop builds the armored Sea Former
from the accepted coastal fixture. It uses Citizen difficulty and the
40×80 seed 1 map. The trace adds Ecological Engineering to the isolated
Gaian starting source and keeps the originally measured coastal terrain,
production controls and starting credit bonus. The adapter verifies its
native technology ownership and the stock `alphax.txt` sea actions.
The original Scenario Editor stays inactive and no tile is changed by the
fixture after the original game begins.

The armored Foil design has original slot 68, is built in Gaia's Landing
at `(19, 67)`, and sails east to the Ocean Shelf at `(21, 67)`. The work
route issues the original Terraform commands through measured controls
and advances ordinary turns. It retains all seven native faction slots,
city and unit positions, the original project and queue, native work
and movement, and the original local tile reads. Physical viewport
bounds use a top-left origin and exclusive right and bottom edges at
1024×768. Native terrain tiles retain their own coordinate space.
Private proof includes source bytes, screenshots and runtime artifacts.

Both actions display six turns in the original Terraform cascade. The
cascade spans `[140, 452, 450, 752]`, with Plant at `[140, 552, 450, 572]`
and Remove at `[140, 532, 450, 552]`. Remove is also offered on the bare
shelf. The executed Remove command targets the fungus previously planted
by the same unit.

| Original action | Start | Completion | Tile items |
| --- | --- | --- | --- |
| Plant Sea Fungus, native order 15 | MY2102 | MY2107 | `0x101002` → `0x101022` |
| Remove Sea Fungus, native order 14 | MY2108 | MY2113 | `0x101022` → `0x101002` |

Each order starts with native work 2 and movement spent 12. Work advances
in increments of two at settled checkpoints until the completed order
clears and work returns to zero. The first turn after planting restores
the original selection and displays `MOVES:4`. The shelf HUD displays
`SEA FUNGUS` after planting and drops that line after removal. The
replay includes the measured MY2105 research-priorities notice and the
MY2112 Biogenetics notice, research priorities, monument and gallery.

Run the case using `compare.py record` with the original
`ui/workshop_sea_fungus_original.py` adapter, the pinned Wine and
original executable, an owner-only artifact directory, and two fresh
sequential original runs. The archived contract can be checked with
`python3 -m unittest test_workshop_sea_fungus` in `tools/behavior-tests`.
The contract observes the single direct shelf lifecycle and leaves
fungus automation, deep-ocean behavior, and removal on a bare tile open.
