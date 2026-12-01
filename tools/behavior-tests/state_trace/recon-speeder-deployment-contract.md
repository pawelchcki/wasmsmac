# Original TRACE710 Recon Speeder activation and deployment

[Case](cases/recon-speeder-deployment.json) · [Observation](observations/smacx-gog-2.0-recon-speeder-deployment.json)

The original Alien Crossfire save is `TRACE710.SAV`, a 235668-byte
save at native turn 711, MY2811. Its SHA-256 is
`94f8be9b1aa983dbc684a339b90dfc47d1a362097d9c0561bdddbafce8cd715b`.
The recording binds the unmodified bytes to the sealed original Save
receipt and native world. Both fresh Wine 11.20 sessions use the
original 1024×768 Load selector and summary. The selected filename's
painted stem is read as `TRACE` and `710` in separate glyph regions.

## Original activation and move

The fresh camera targets (4,38), with top-left tile (33,25), pixel
origin (0,0), and half-tile pitch (48,24). The original map shows
Resplendent Oak's label at `[482,331,577,342]` and the Recycling Tanks
governor tag at `[466,345,595,356]`. The named city is Gaian native
slot 46 at (4,38), with current project −3 and 4 minerals.

The original right-click at (528,312) opens the city context menu.
Its singular **Activate Unit Here** row measures `[529,333,782,353]`.
The click at (620,343) directly selects the Recon Speeder, owner 1,
design 64, native slot 94, and home base slot 46. Native order changes
from 2 to 0 with zero movement spent. The original shows the unit name
and terrain readout on the map in the activation checkpoint.

The original `KP_Right` moves this actor to (6,38) in the same year.
It remains selected in mode 1 with native spent movement 3 and order
0. The game paints **Recon Speeder** at `[29,642,115,653]`,
**Resplendent Oak** at `[15,684,110,695]`, and **Moves: 1** at
`[15,698,61,707]`. The status readout also shows the stats string,
Very Green (+), No Orders, elevation, terrain, the nutrient bonus and
Farm. Those glyph bounds are recorded separately.

The native tile records change at (4,38) and (6,38). At the destination,
territory remains Gaian and the occupant field changes from slot 7 to
slot 1. The native actor table identifies the Speeder as the single
changed unit row across the original route. All 47 cities and 107
units remain, including five Recon Rovers at (0,38).

## Market context and replay boundary

The observed native initiative fields show only Hive slot 2 with
market deadline 726 and stake 1000. The original installed
headquarters readback locates The Hive at (1,3) and Children of Earth
at (0,38). The Gaian and Hive treasury reads are 368 and 478. Those
values and all seven faction balances are stable throughout the
activation, move, and measured endpoint. The case ends at native 711
immediately after the single move. Market progress after the move
remains outside the case.

Both fresh runs match at all four checkpoints, including their
complete private native worlds and all market and treasury reads.
Native players, bases, units and tiles also match the sealed
uninterrupted route at the corresponding stages. The location index
yields 37 tile points, 4 camera origins, 1 viewport input point and
79 viewport rectangles.

```sh
python3 tools/behavior-tests/original_locations.py --match recon-speeder-deployment --kind all
```
