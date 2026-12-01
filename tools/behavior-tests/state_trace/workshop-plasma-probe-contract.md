# Original Plasma infantry Probe Team

This original Alien Crossfire trace starts from the same sealed copy of
`TRACE580.SAV` used for the Maritime Control Center installation. The case
declares the save hash, known Rover Probe Team slot and Gaia's Landing site.
It uses the original Workshop and City Change controls, and advances one
ordinary turn. It adds no technology, credits or stock and uses no Hurry.

Gaia already owns High Energy Chemistry 13 and Planetary Networks 32. The
Workshop's actual `64. ROVER` row opens existing native slot 127, Rover Probe
Team. It uses Speeder chassis 1, Probe payload 21, Synthmetal armor 1 and
Fission reactor 1, with no abilities. Its current Workshop preview shows
48 minerals in red. Selecting Infantry in the original Chassis chooser
makes a new draft in free slot 68 and reduces the visible quote to 24.
The original Armor chooser highlights Synthmetal and offers Plasma Steel.
Selecting Plasma Steel armor 2 raises the quote to 32. Apply registers
`Probe Team` in slot 68 with native stored cost 4, flags 1 and no abilities.
Done returns to the map. The old Rover Probe design and all existing
actors, city plans and faction treasuries survive both steps.

The original base locator opens Gaia's Landing (native city 0 at (19,67)).
City Change lists the old Rover Probe Team at page index 8, stock design 6
at index 9 and the new Plasma infantry design at index 10. Native focus
and the white original outline move from Rover Formers at index 5 to
index 10. The city still has Rover Formers and 31 minerals while the chooser
is open. OK changes the city to project 68 while retaining all 31
minerals, an empty waiting queue and the Gaian balance of 352.

The ordinary Turn Complete leads to the Chief Planetologist's asteroid
notice while the native calendar already says turn 582. Gaia's Landing
still has 31 minerals queued for the new unprototyped design and no
matching actor. After the measured original OK, settled MY2682 has
original unit slot 121, design 68, owner 1, home city 0 and tile (19,67).
The design flags become 5 and the native prototyped flag is set. The city
keeps project 68 and has zero minerals. Its treasury is 355. The native
selected actor is undamaged and has spent zero movement. The painted HUD
shows Probe Team, (0-3-1), Hardened, Gaia's Landing and one move.

Published coordinates use either native map tiles or physical top-left
1024×768 viewport pixels with exclusive right and bottom edges. The
recording measures the actual exercised chooser, controls, foreground
glyphs and focus. Some visible cells carry geometry without OCR labels.
Five checkpoints publish all seven faction records and native unit and
city locations. Each original replay also retains the full private
checkpoints. The Load comparison excludes separately observed unit home
fields and discloses the idle diplomacy peer field. This trace bounds
the birth between the paused notice and settled map. It leaves the
allocation cycle inside that interval, any later Probe action and
rotating model frames unobserved.

## Re-record

Supply the pinned expansion runtime and the owner-only TRACE580 source
files declared in the Maritime case. The command creates two fresh
original instances.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/workshop-plasma-probe.json \
  --command "python3 tools/behavior-tests/state_trace/workshop_plasma_probe_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_MARITIME_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
