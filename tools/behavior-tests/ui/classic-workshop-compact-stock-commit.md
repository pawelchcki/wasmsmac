# Original Classic compact Workshop stock Apply and city production

[Case](cases/classic-workshop-compact-stock-commit.json) · [Original observations](observations/smac-gog-classic-workshop-compact-stock-commit.json)

This trace covers the GOG Classic `terran.exe` at physical 800×600 in the
installed Conquer scenario on mission year 2169. Each repetition creates a
fresh private original save through the five
[Conquer save checkpoints](observations/smac-gog-classic-conquer-save-resume.json)
and opens its byte-identical copy in a separate original process using the
title menu and original file selector. The scenario, faction, rules, and
starting resources use the installed values.

- Bunker 118 initially produces Scout Patrol with nine displayed turns
  remaining. Its City Change Workshop button opens the built-in Scout Patrol
  at a nine-mineral quote.
- The 20-cell Weapon picker shows labeled Hand Weapons, Laser, Particle
  Impactor and Colony Module. Selecting Colony Module shows a 27-mineral
  Colony Pod draft with the Scout still selected in the roster. Workshop
  Cancel returns to the same production choice and native project. Reopening
  Workshop again examines the built-in Scout.
- Applying that same draft selects the visible built-in Colony Pod roster
  entry and changes the footer from “New Design Based on Old” to “Examining
  Basic Unit.” Done returns to the production picker with Scout Patrol still
  focused and active. Selecting Colony Pod and clicking City Change Cancel
  preserves Scout Patrol. Reopening the picker again focuses Scout Patrol.
- Clicking City Change OK with Colony Pod focused commits it. Bunker 118's
  native project changes from slot 2 to slot 0, and the city shows 27 turns.
  The queue remains empty with zero stored minerals. Reopening City Change
  focuses Colony Pod and closing the city returns to the map with
  “(Gov: Colony Pod)” and 91 displayed energy.

The recorder checks every exported field for all six bases and nine units and
the actor rosters for all seven factions against the fresh source at each
gameplay checkpoint. Only Bunker 118's native project index and resolved name
change. The original save and its load copy retain their original bytes.
Workshop preview, quote, status, and selected roster entry come from painted
evidence. Classic design allocation and individual opponent treasuries
remain unmeasured. The route ends before unit construction.

Coordinates are original viewport pixels from the upper-left, with exclusive
right and bottom edges. Native actor locations use map tiles. The Workshop
capture measures the static preview frame and component controls. The rotating
central preview illustration remains unmeasured. The
Hand Weapons and Colony Module picker labels were confirmed visually in a
private pilot, and the recorded rectangles follow the actual glyph ink. The
pilot also showed “Cancel unit design” and “Accept this unit design” tooltips
briefly overlaying the chooser during the return. The declared pointer moves
after those buttons clear the overlay for the settled production-picker
record. Tooltip position, lifetime, and audio remain unmeasured.

The recorder runs through `compare.py record --repeat 2 --jobs 1` with private
Wine prefixes and original installation assets. Two fresh originals matched
across three title and Load checkpoints and 20 gameplay checkpoints,
yielding 1,485 indexed viewport rectangles and 360 native map-tile points.
Offline checks validate the record and locations without the original
binaries or screenshots.
