# Original TRACE920 Workshop and Photon Evasive art

The case uses two separately started stock GOG Alien Crossfire processes
at 1024×768. It pins the existing TRACE920 Workshop and production routes.
The original loads MY3021, selects Recon Tank, changes its armor from
No Armor to Photon Wall, and applies Photon Evasive in design slot 72.
Resplendent Oak's actual chooser offers both designs. Confirming the
original production choice and advancing one ordinary turn produces the
new unit at `(4, 38)`, native slot 302 and home city slot 40. An original
east move sends it to `(6, 38)`. The older native design and standing
Recon Tank remain present. The recorder requires the existing whole-world
production observations to agree at every checkpoint.

Each art observation measures original X11 framebuffer pixels during a
2.4-second window with no input. The poll loop pauses for 12 ms after each
sample and requires an average of at least 45 samples per second. It
requires the original measured draft and complete native world to remain
unchanged throughout the sampled stage. Current captions and relevant
controls also keep their painted pixels during the window. Raw frames,
per-pose locations, exact timestamps and original saves stay private.

Workshop geometry separates the central preview, armor component art,
and the old and new roster positions. Both source designs paint closed
silhouettes that cover the same original preview orbit center. The new
roster position has no unit-art pixels before Apply. Apply brings the
newly registered Photon unit icon into that position. The older Recon
icon remains present after selection moves away from it. Both production
cards paint their own unit art. Card caption, selection, and surrounding
fill are excluded from the measured art. Bounds and hashes use observed
original pixel colors after masking the local interface palette.

The active-unit HUD paints a stationary sampled portrait at the original
birth and after the first east move, and the two poses differ. During each
quiet window a local part of the selected actor's map patch alternates
between two states. Its recurring changed pixels occupy `[499, 268, 524, 294]` at birth
and `[595, 268, 620, 294]` at the east tile. These rectangles move 96
pixels with the selected actor's projected tile. The recorder retains both
state fingerprints and verifies recurring changes within that exact
rectangle in the captured sequence. An exploratory run also shows one
brief changed rectangle below the blink. The private evidence retains it
with scope outside the repeating geometry. The blink is a map paint
observation tied to a known selected actor, with
separate native identity and position. Exact sprite frame timing, moving
frames between the two map sites and exact Photon preview phase order
remain open. Private exploratory windows of the same original Recon Tank
draft included both an unchanged pose and 61 distinct paints. The opening
Photon draft also changed poses in a private pilot. The repeat-backed
preview result covers the painted orbit and bounded sprite placement.

Bounds use physical top-left viewport pixels with exclusive right and
bottom edges. Native unit coordinates use original map tiles. An explicit
invisible icon entry describes the measured empty region before Apply.
No original artwork, save data or other raw game materials are published.

## Re-record

Run `compare.py record` with `--repeat 2 --jobs 1` from this case. Each
recorder invocation needs a fresh isolated Wine namespace containing the
owner-only original `TRACE920.SAV`, the source receipts required by the
existing Photon production contract, and an isolated X11 window. Pass
`--assets`, `--wine`, `--inputs`, and `--artifacts` to
`workshop_t920_photon_art_original.py`. Keep both raw runs private.
