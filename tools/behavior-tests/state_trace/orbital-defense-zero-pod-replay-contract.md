# Original TRACE920 Orbital Attack View zero-pod guard

Two fresh GOG Alien Crossfire processes under Wine 11.20 use the original 1024×768 Load selector to open the sealed 243,904-byte TRACE920.SAV at Mission Year 3021, native turn 921. The [fixture](cases/orbital-defense-zero-pod-replay.json) binds the save, its receipt, the date and source world, and the independent uninterrupted audit by SHA-256. The [recorded observation](observations/smacx-gog-2.0-orbital-defense-zero-pod-replay.json) covers 12 checkpoints in the original UI and native state.

Menu (60,539), HQ (27,375), and Orbital and Space Status (260,610) open the Satellite Summary. All seven faction rows and five satellite columns are measured. Gaian Sky Hydroponics and Orbital Power each read 1, Gaian Defense reads 0/0, and Hive Sky Hydroponics reads 5. All remaining counters read zero. The Summary and Attack View tab rectangles are [193,31,511,51] and [513,31,831,51]. Seven report icons and the footer emblem are measured along with Datalinks and Close.

| Original action | Pointer | Observed location and outcome |
| --- | --- | --- |
| Open Orbital Attack View | (670,40) | Hive is the only visible faction row at [13,599,236,619]. The satellite target area is empty. |
| Select Hive | (124,609) | Hive highlights and Sky Hydroponics Lab appears at [788,599,1011,619]. |
| Select Sky Hydroponics Lab | (900,609) | The lab highlights and Attack! appears at [265,477,759,497]. |
| Press Attack! | (510,487) | Operations Director reports that there are no Orbital Defense Pods. The message occupies [388,325,843,337]. The modal value goes from 1 to 2. |
| Acknowledge | (511,464) | OK occupies [182,454,840,474]. The modal returns to 1, both targets stay selected, and Attack! is visible again. |
| Open Summary | (350,41) | All 35 measured satellite counters match their pre-attempt values. |
| Reopen Attack View | (670,40) | Both original target rows restore their focus and Attack! remains available. |
| Close report | (636,520) | Close occupies [513,510,759,530]. The original map controls and camera return at native turn 921, modal 0. |

The location index preserves all eleven original mouse coordinates and their source stages. The viewport uses top-left pixels. The rotating globe's outer frame is measured while fully visible, and its visible top edge is measured when the notice overlays it. Globe rotation and art timing remain outside equality. All sampled ground state holds across the route, including 7 faction slots, 41 cities, 300 units, 1,600 tiles, city queues and intakes, projects, prototypes, treasuries, directed relationships and selection. The camera target stays at (2,38) with its top-left tile at (31,25). The reloaded baseline differs from the uninterrupted source at tile (3,1), whose occupant slot reads 0 after Load and 2 in the source, and at the native diplomacy peer slot, which likewise reads 0 after Load and 2 in the source. These differences predate the attempt and remain stable during it. The record establishes the zero-pod guard and the sampled absence of satellite and ground effects. The final checkpoint is the original map restored after closing the report.
