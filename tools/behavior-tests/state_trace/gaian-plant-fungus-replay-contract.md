# Original Fungicidal Fusion Formers plants fungus

Two fresh replays of the pinned GOG Alien Crossfire original under Wine 11.20 load the same 237,500-byte TRACE790.SAV through the original 1024×768 selector. The [fixture](cases/gaian-plant-fungus-replay.json) binds the save, campaign session and uninterrupted original checkpoints by SHA-256. The [observation](observations/smacx-gog-2.0-gaian-plant-fungus-replay.json) records 20 matching checkpoints, ending at the first new fungus in MY2897.

## Original unit activation and travel

The original World Map click (800,657) moves the camera to (3,39) and exposes Children of Earth at native tile (0,38). The measured source city is right-clicked at (384,288). The Activate Units Here row [385,309,638,329] receives (511,319). The original eight-row picker shows the Fungicidal Fusion Formers' icon at [220,465,255,495]. Clicking the icon at (237,484) moves the highlight from [211,224,261,262] to [211,464,261,502]. The native unit changes from Hold (order 2) to order 0 while the picker remains open and no native unit is selected. The actual OK at [211,559,508,579] receives (360,569) and the original selects the unit.

The selected Gaian unit is design 70, native slot 140, home city slot 44. Two original `KP_Up` inputs in MY2891 move it to (0,36) and (0,34) with 3 and 6 movement spent. The first ordinary turn leaves it at (0,34) selected with movement spent 0. A third `KP_Up` then puts it at (0,32) with movement spent 3. The four route tiles retain their original native addresses and geography in every sample.

## Plant Fungus and the replaced Farm

The original Menu opens at (60,539), and the Terraform heading [5,439,133,457] receives (27,447). The cascade displays Plant Fungus (6 Turns) at [140,221,491,241]. The actual click is (315,231). The Planetary Ecologist confirmation names the Farm. The default focus is Cancel Action. Clicking Continue at (313,373) changes focus, and clicking OK at (510,402) commits the original order. The painted control interiors are [272,340,749,360] for Cancel Action, [272,362,749,382] for Continue and [272,392,749,412] for OK. All UI bounds use top-left viewport pixels.

| Sample | Native clock | Order | Work | Movement spent | Tile (0,32) item word |
| --- | ---: | ---: | ---: | ---: | --- |
| Site arrival | 792 | 0 | 0 | 3 | `0x20108402` |
| Order assigned | 792 | 15 | 2 | 6 | `0x20108402` |
| Ordinary MY2893 | 793 | 15 | 4 | 6 | `0x20108402` |
| Ordinary MY2894 | 794 | 15 | 6 | 6 | `0x20108402` |
| Ordinary MY2895 | 795 | 15 | 8 | 6 | `0x20108402` |
| Ordinary MY2896 | 796 | 15 | 10 | 6 | `0x20108402` |
| First planted fungus | 797 | 0 | 0 | 6 | `0x20100422` |

The Farm bit `0x8000` remains set during work. At the first completed sample the Farm bit clears, the fungus bit `0x20` sets, and the original HUD paints XENOFUNGUS at [147,653,211,664]. The unit remains on (0,32) with its home unchanged. The replay ends at this first planted state.

The eight directly comparable stages in the uninterrupted original agree on actor tile, home, order, movement, work and the target's item word. The public evidence records the four route tiles, watched unit, original camera and controls, all seven research and treasury records, and original playable-actor counts. The owner-only artifacts preserve every native city, actor and terrain location and the original frames for each stage. The sample observes one successful replacement. Later movement, terrain removal, and the exact timing of writes within the sampled updates remain outside this case.
