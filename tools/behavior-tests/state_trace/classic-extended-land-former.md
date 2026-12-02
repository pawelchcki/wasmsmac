# Original Classic land Former height, aquifer and installations

[Height and Aquifer cases](cases/classic-extended-land-former.json) ·
[Height and Aquifer observations](observations/smac-gog-classic-extended-land-former.json) ·
[Installation cases](cases/classic-land-former-installations.json) ·
[Installation observations](observations/smac-gog-classic-land-former-installations.json)

Each case starts the pinned original GOG Classic executable with Gaian Citizen
standard rules, all seven factions and both original RNG inputs seeded to 1.
The original loads a declared 40×80 arid map. The private Gaian source adds one
stock Former plus the listed prerequisite technologies. The height branches
also add a 250-credit bonus and load a contour-84 plateau with a Rocky work
tile. The Thermal Borehole branch loads one Farm on its original work tile.
The original rules, worker design and ordinary work rates are the installed
stock versions. The map, faction source and installed rule hashes are in each
case's fixture receipt.

The original Scout holds at Gaia's Landing `[36,52]`. The independent stock
Former is native slot 1, design 1, owner 1 and home −1. It moves to `[38,52]`
for the height commands or `[37,53]` for the other commands. The ready height
tile projects to `[624,312]`. One ordinary turn
prepares it to take the demonstrated order in MY2102. All observed commands
start with two native work units and three movement thirds spent, while the
terrain stays in its prior state. The original clears the order and work at
completion. The operator uses the original Terraform cascade and genuine Turn
Complete controls.

| Original command | Native order | Observed outcome |
| --- | ---: | --- |
| Terraform Up (12 turns), `[140,201,450,221]` | 20 | MY2113. Contour 84→114, climate 128→160 and displayed elevation 1,228→2,728 m. Rocky remains. |
| Terraform Down (12 turns), `[140,221,450,241]` | 21 | MY2113. Contour 84→74, climate 128→96 and displayed elevation 1,228→728 m. Rocky becomes Rolling. |
| Terraform Level (8 turns), `[140,241,450,261]` | 22 | MY2109. Rocky becomes Rolling at contour 84 and 1,228 m. |
| Drill to Aquifer (18 turns), `[140,281,491,301]` | 19 | MY2119. The worker's tile gains the native River bit and paints Flat & Moist. At the final advance, 29 tiles gain that bit and 67 change their climate byte. |
| Construct Bunker (5 turns), `[140,121,450,141]` | 11 | MY2106. Original Bunker bit `0x800` appears at the worker's tile. |
| Construct Airbase (10 turns), `[140,121,450,141]` | 12 | MY2111. Original Airbase bit `0x40000` appears at the worker's tile. |
| Construct Thermal Borehole (24 turns), `[140,241,491,261]` | 18 | MY2125. The Farm bit `0x8000` clears and the Borehole bit `0x1000000` appears at the worker's tile. |

Up and Down quote nine energy credits with 262 in reserve. The default Cancel
and selected Expend samples retain the same world and reserves. The actual OK
at `[510,402]` starts work and reduces reserves to 253. Level starts directly.
The paid routes have 20 work units at the MY2112 Social Psych notice and 22 on
the settled map after the actual discovery, research priorities, Monument Back
and Gallery Close. The longer Aquifer also records a pending MY2119 Biogenetics
discovery and the subsequent settled tile changes.

The Borehole confirmation labels the existing Farm and initially selects
Cancel Action at `[272,340,749,360]`. Clicking Continue at `[272,362,749,382]`
changes focus while the world, terrain and energy still match. The OK bounds
are `[272,392,749,412]`. Native order 18 starts with the Farm still installed.
The original MY2118 Psych Chaplain notice shows Gaia's Landing starvation.
The two focus samples preserve order 18 and work 32. Proceed at
`[183,442,838,462]` and OK at `[514,472,838,492]` return to settled work 34 in
the same year. MY2124 finishes with work 46 and the Farm still present.
At MY2125 the target climate byte changes from 97 to 98 and the raw item word
from `0x109002` to `0x1101002`.

All checkpoints collect all seven native faction slots and treasuries, all
city and actor locations, city queues and the world census hash. The archive
contains the full 1,600-tile projection at the ready and completed checkpoints.
Each intervening checkpoint keeps the work tile, its native camera projection,
and the observed changes to contour, climate, rockiness, items and landmark raw
fields. Original control bounds and glyph bounds are physical top-left pixels
at 1024×768 with exclusive right and bottom. Click receipts point to the
preceding sampled control and retain the actual coordinates.

## Compared original scopes

The paired Alien Crossfire stock height branches likewise charge nine credits
on Up and Down, use orders 20–22, and finish the respective actions on MY2113
and MY2109. Their different Rocky tile starts at 1,212 m with the same contour
84 and ends at 2,812 m for Up or 912 m for Down, with contours 116 and 78.
Level preserves the initial measured elevation in both routes. The observed
upward and downward distances are therefore different between the two tested
sites. Those measurements apply to the separately authored coordinates and
native starting worlds. [Alien Crossfire height observations](land-former-height.md)

Both recorded Aquifers use stock worker order 19 and create a River in MY2119.
The Alien Crossfire Scenario Editor places a home-bound worker at a different
site. Its 59 River additions and 124 changed climate bytes are measurements of
that fixture. The Bunker, Airbase and Borehole references from TRACE950 use a
Super Former on a Farm and begin at four work units, whereas these Classic
stock branches begin at two. The tested Classic and Alien Crossfire Borehole
menu rows begin at viewport y=241 and y=301 respectively. The two warnings
show the same three confirmation rows at the same bounds, including the
default Cancel and focused Continue. [Alien Crossfire Aquifer](gaian-former-work-and-routes.md) ·
[Alien Crossfire military installations](workshop-t950-advanced-improvements.md) ·
[Alien Crossfire Borehole](workshop-t950-thermal-borehole-contract.md)

## Reproduce

Configure the pinned original assets, Wine, Tesseract and the Windows Python
helper in `SMAC_UI_WINDOWS_PYTHON_ROOT`. Give each recorder an owner-only
artifact directory. To reproduce a single case within the bound, copy its exact
case from the named manifest into a private suite with the same version and
name. Each archived observation comes from `compare.py record --repeat 2` on
such a one-case suite. The combined archives retain the original case digests
and observation payloads in manifest order.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases /private/one-case.json \
  --command 'python3 tools/behavior-tests/state_trace/classic_extended_land_former_original.py --assets /path/to/game --wine /path/to/wine --artifacts /private/raw' \
  --output /private/classic-former-recorded.json --repeat 2 --jobs 1 --timeout 560
python3 -B -m unittest discover -s tools/behavior-tests -p test_classic_extended_land_former_reference.py
```
