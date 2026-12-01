# Original TRACE930 Commlink Escape and default-No return

Two fresh GOG Alien Crossfire processes under Wine 11.20 use the original 1024×768 Load selector to open the sealed 244,580-byte TRACE930.SAV. All five [recorded checkpoints](observations/smacx-gog-2.0-sunspot-commlink-quit-replay.json) stay at native turn 931, Mission Year 3031. The [fixture](cases/sunspot-commlink-quit-replay.json) binds the save, its receipt, the pre-load original world and the historical Commlink audit.

| Original action | Observed location and outcome |
| --- | --- |
| Open Commlink | The original (961,539) click is inside the painted button [908,533,1014,547]. The registered list [886,357,1024,513] and Council control [896,474,1017,492] become visible. |
| Press Escape with Commlink open | Quit appears over the map with the contacts still visible. The question ink is [390,293,571,308] and the native modal counter goes from 0 to 1. |
| Acknowledge the default No | The highlighted “Oops, no, wait!” row is [183,420,838,440]. Yes remains unfocused at [183,442,838,462]. The original (510,482) click in OK [183,472,838,492] returns the counter to 0 and leaves the Commlink list open. |
| Close Commlink | The original (961,539) click hides the list and Council and restores the measured map controls. The camera target remains (35,1). |

The open list shows only Yang, with `TREATY` at [974,369,1015,376] and `VOTES: 17` at [927,500,983,507]. Commlink's painted button highlight and the contacts registry visibility are independent samples. All control rectangles use top-left viewport pixels. Escape is the only keyboard input after loading. Accepting Quit, calling Yang, and submitting Turn Complete are outside this route.

Native readbacks cover seven factions, their directed relationship records, 41 cities, 313 actors, 1,600 tiles, treasury and research, 64 project assignments, city queues and intakes, and selected unit and camera state. The fresh runs hold these values across the five observed checkpoints. The load already differs from the uninterrupted MY3031 witness at tile (3,1), whose occupant slot is 0 after Load and 2 in the source, and at the native diplomacy peer slot, which likewise reads 0 after Load and 2 in the source. Those differences predate opening Commlink. Native diplomacy session and Commlink call words remain zero during this UI-only route.

The earlier uninterrupted audit places the Sunspot notice and the original Escape/Quit at native 922, followed by the next ordinary settlement and pointer close at native 923. The fresh run measures the same controls at native 931 in the sealed late-game save. A live Sunspot countdown and the outcome of an attempted call at MY3031 remain unobserved.
