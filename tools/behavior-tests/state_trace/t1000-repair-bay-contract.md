# Original TRACE1000 Repair Bay Workshop

The fixture uses the owner-sealed 260,920-byte `TRACE1000.SAV` at
native 1001, MY3101. Each fresh pinned GOG Alien Crossfire process under
Wine 11.20 loads a separate read-only source copy through the measured
original selector and summary at 1024×768. The native loaded world matches
the sealed source, including all seven factions, 40 bases and 633 units.
The earlier original MY3098 Nanometallurgy award lists Repair Bay, Carrier
Deck and Deep Pressure Hull. The MY3101 original replay starts with native
Gaian technology 15 already owned.
[Source fixture](cases/t1000-repair-bay.json)

The original Workshop opens a draft in vacant Gaian slot 72. Its chassis
picker Foil card occupies [567,172,672,263]. The equipment picker Troop
Transport card occupies [675,454,780,545]. The resulting native draft has
chassis 3, equipment 19, armour 1 and reactor 2, with no special abilities.
The original preview names it Fusion Transport and displays 24 minerals
and Prototype Complete.

The selected draft opens the original Select Special Ability dialog. Its
measured rows and painted costs are below. Bounds use exclusive right and
bottom edges in physical viewport pixels.

| Original option | Row bounds | Painted cost |
| --- | --- | --- |
| No Special Ability | [211,327,811,343] | No cost text |
| Deep Radar | [211,346,811,362] | 0 (Sea) |
| Deep Pressure Hull | [211,365,811,381] | 1 |
| Carrier Deck | [211,384,811,400] | 1 |
| Polymorphic Encryption | [211,403,811,419] | 1 |
| Repair Bay | [211,422,811,438] | 1 |

No Special Ability starts highlighted. Original Down input moves the
highlight through the next five rows while the native draft remains
unchanged. The actual OK control [211,453,508,473] confirms the focused
Repair Bay row. Cancel [514,453,811,473] is also visible. The confirmed
choice sets native ability `0x200000`. The original wrapped name reads
Repair Fusion Transport, and the original mineral display reads 32 and
Prototype Complete.

The original Apply rectangle [243,489,348,509] is enabled for the vacant
slot and becomes disabled after confirmation. The native registry grows
from 183 to 184 active entries. Slot 72 is the sole addition. It contains
Repair Fusion Transport with capacity 4, stored cost field 4, active
flags 261 and prototyped true. Native components and the special ability
match the selected draft. All existing designs remain byte-for-byte equal
in the observed native registry fields, including occupied Gaian slot 127.
The original Done control [243,515,348,535] returns to the map with the new
design still registered at MY3101.

Two independent originals match 15 native and viewport checkpoints plus
the measured Load selector and summary. The underlying all-faction world
has only the observed registry addition, apart from the transient modal
field. Both Gaian cities and their production, support, facilities and
minerals stay fixed. All complete native world records and raw frames stay
in separately hashed owner-only private artifacts. Turning, purchasing,
building, and unit repair are outside this same-year observation.
[Original observation](observations/smacx-gog-2.0-t1000-repair-bay.json)
