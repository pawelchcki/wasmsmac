# Original Farm restoration and second Fungicidal Fusion Formers

Two fresh replays of the pinned GOG Alien Crossfire original under Wine 11.20 load the same 237,812-byte TRACE800.SAV through the original 1024×768 selector. The [fixture](cases/gaian-restore-farm-replay.json) binds the save, campaign session, uninterrupted checkpoints and a 16-stage original terrain cycle by SHA-256. The [observation](observations/smacx-gog-2.0-gaian-restore-farm-replay.json) records eight matching checkpoints from original Load at MY2901 through the first restored Farm in MY2904.

## Cultivate Farm and original work

At native turn 801, the original selects Gaian Fungicidal Fusion Formers slot 136, design 70, home city slot 44, at (0,32). The target has item word `0x20100402`. The real Menu click (60,539) opens the root, and the Terraform heading [5,439,133,457] receives (27,447). The cascade displays Cultivate Farm (4 Turns) at [140,1,491,21]. Clicking (315,11) directly starts the job. The original switches to order 4, work 2 and movement spent 6. The target item word is unchanged at assignment.

| Sample | Native clock | Worker order | Work | Movement spent | Tile (0,32) item word |
| --- | ---: | ---: | ---: | ---: | --- |
| Cultivate Farm assigned | 801 | 4 | 2 | 6 | `0x20100402` |
| Second Formers born | 802 | 4 | 4 | 6 | `0x20100402` |
| Next ordinary turn | 803 | 4 | 6 | 6 | `0x20100402` |
| First restored Farm | 804 | 0 | 0 | 6 | `0x20108402` |

The completion sample sets the Farm bit `0x8000`. The entire native target row matches the uninterrupted restoration and the original terrain cycle's sample just before Plant Fungus. This comparison includes address, coordinates, climate, contour, region, visibility, owners, item word and landmarks. The original HUD paints FARM at [147,667,174,676]. Bounds use top-left viewport pixels.

## Second Formers birth and original selection

Children of Earth, city slot 44 at (0,38), holds project 70 with minerals 30 while the first unit starts farming. At native turn 802 its stock reads 0 and the original selects a second Fungicidal Fusion Formers, slot 155, at the city. Both actors have design 70 and home city slot 44. The first is still working at (0,32). The new unit paints its own name, home, two moves and No Orders in the original HUD. A genuine `h` changes the new actor to Hold on the same tile, then ordinary Turn Complete inputs advance to the first Farm. By MY2904 the city has stock 2 in project 70.

The Formers roster and complete target row agree with the uninterrupted run at all four direct comparison checkpoints. Each unit’s home agrees from its first appearance. The public evidence records the two actor identities, four route tiles, original camera and controls, all seven research and treasury records, and original playable-actor counts. Owner-only artifacts retain every native city, actor and terrain location and original paint. The trace ends with first restoration. Later turns and the timing within a sampled turn remain outside the case.
