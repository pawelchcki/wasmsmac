# Original Heavy Artillery design reuse, production and first fire

This case traces one installed GOG Alien Crossfire session at physical
1024×768. The original starts a Citizen game as the Gaians with seed 1 on the
existing flat arid 40×80 fixture. The private Gaian source adds `Physic`
and `Poly` to the starting technologies and adds 100 starting energy credits.
All subsequent inputs use original game controls. The initial original native
technology IDs are 3, 6 and 22. The recording includes the executable, map,
unmodified faction file and effective faction file fingerprints.

The original starts with a prototyped Laser Battery in design slot 64.
The Workshop opens a Laser Squad draft in slot 65. The original Special
Ability picker exposes No Special Ability and Heavy Artillery. The latter
shows a zero add-on cost for this recipe, and the Workshop quote remains
16 minerals. The paint shows the formula through `Defense+Speed-2`.
The current sample ends there at the right side of the choice row.

The original Rename dialog selects the default Laser Battery. Typing the
first letter replaces that selection and subsequent keys enter Field Gun.
The insertion caret is measured in both edited states. Accepting Rename
only updates the draft. Applying the same recipe changes the existing
slot-64 name to Field Gun and moves the selected draft to that slot. Slot 65
remains unallocated, and the reactor, components, ability bit, stored
cost and prototyped/obsolete fields of slot 64 retain their original values.

Gaia's Landing offers Field Gun at seven turns with nine stored minerals.
Selecting and confirming it changes the live project. The original Hurry quote
offers completion for 32 of 111 credits. The city spends the 32 credits and
sets mineral stock to 16. An ordinary Turn Complete builds runtime unit 7
at the city at map tile (19,67) in MY 2102. Its home is base 0 and prototype
is the renamed slot 64. The city still has that project and one stored
mineral. The source city's garrison consists of the starting Scout and the
new gun. Each checkpoint retains all seven factions, their credits and
observable bases and units.

The original Action menu enables Long Range Fire and displays the F shortcut.
Clicking that row shows a blocked red targeting pointer above the map. Moving
the pointer to the sampled ground east of the city shows the live aim reticle.
Clicking the sampled position makes the original display “Artillery
bombardment failed.” and “ALREADY MOVED”. The Field Gun remains at (19,67),
movement spent increases from 0 to 3 in raw original units, and active map
selection clears. No observed unit's position or damage changes when firing.
The target reticle has physical viewport bounds. Native tile observations
cover the city and its empty east neighbor; the game did not separately report
the shot target's tile coordinates. This case observes the failed shot only.
Successful bombardment and its effects remain separate research.

Across the 26 checkpoints, the location index contains 767 viewport
rectangles and 422 native map points. Each viewport record places the origin
at the upper left and uses exclusive right and bottom edges. Live native Workshop
rectangles are checked against original paint. Labels, focus, carets and cursor
bounds use original screenshot pixels. Moving sprites, the firing animation,
and audio are outside this capture.

Generate the record using `compare.py record --repeat 2 --jobs 1` and the
`workshop_heavy_artillery_original.py` original adapter with the declared case.
The adapter needs private installed original assets, the verified Wine and
Windows Python runtime, and a private artifact directory. Raw screenshots,
original files and process artifacts stay private. The focused
`test_workshop_heavy_artillery.py` suite runs against the accepted observations
with no original game dependencies.
