# Original TRACE640 Chiron Preserve turn replay

[Case](cases/chiron-preserve-turn-replay.json) · [Observation](observations/smacx-gog-2.0-chiron-preserve-turn-replay.json)

The original Alien Crossfire save is `TRACE640.SAV`, a 237336-byte
save at native turn 641, MY2741. Its SHA-256 is
`cf1283a4b4e22ae4d1084cdb4f356dd7ad2d3b2e0b519da952035fa05be4e1be`.
The case binds the exact Save receipt, the campaign seal and the later
uninterrupted readback to those bytes. The two fresh original sessions
use Wine 11.20 at a physical 1024×768 display. The campaign's declared
map and seed are used to bootstrap the original Load UI in each session.
Both original sessions then load the unmodified save and submit one
ordinary Turn Complete input. The replay makes no RNG change after Load.

## Original input and measurements

The original Load selector selects the only save file. The recorder
reads the painted `TRACE640` stem, whose extension has inconsistent OCR,
and binds the row to the sole owner-only, SHA-checked `.SAV` file. It
measures the selected row, visible dialog outline, OK and Cancel, and
the original MY2741 Load confirmation. The native loaded world restores
Chiron Preserve in city slot 45 at tile (5,29) with eight Gaian units on
that tile. The loaded camera targets (14,24). No unit is active.

The recorder clicks the measured Turn Complete label at (890,584),
inside `[839,579,957,589]`. It saves each distinct paint sampled until
two consecutive native reads agree at 642, with the original modal flag
clear. It samples the native state without acknowledging any in-turn
prompt. The trace measures the settled MY2742 year and the actual
Chiron Preserve map label. The city label measures `[53,451,140,460]`
in both fresh map views.

## Fresh and uninterrupted native outcomes

In the repeated fresh projection, Chiron Preserve is still at (5,29)
and the Gaian roster remains two Colony Pods, one Formers and five
Recon Rovers on the same tile. The runtime unit slots change over the
turn. The city stays at population 5 and has three workers, two
specialists and Recon Rover as its current project. Its mineral stock
increases from 8 to 10 and nutrient stock from 16 to 20.

The uninterrupted source has the same Gaian baseline and reaches a
separate settled MY2742 without a Gaian city. Its nine Gaian units are
at (39,37). The recorded checkpoints establish the two original
outcomes. Neither trace observes the cause of the city disappearance
or the relocation. The sampling cadence also leaves brief unsampled
paint and internal event order open.

The normalized output carries all seven faction slots and the scoped
Gaian cities, units, selections and physical locations. The location
index yields 40 native map points, two camera origins and 27 viewport
rectangles. The full private worlds and all faction treasuries also
match across the two fresh sessions at both checkpoints. Both fresh
sessions settle with 46 cities and 144 units, versus 45 cities and 145
units in the uninterrupted comparison. Both fresh runs retained two
post-click paint samples, all already at native 642 with modal 0.
Full research and relationship rows, tile data, home slots and sampled
frames remain in the private evidence. The later primary world is
read-only.

```sh
python3 tools/behavior-tests/original_locations.py --match chiron-preserve-turn-replay --kind all
```
