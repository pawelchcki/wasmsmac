# Original Classic orbital attack at 800×600

The original Spartan Orbital Defense Pod destroyed a Gaian Sky Hydroponics Lab
during MY2170. The ordinary Satellite Summary changed the Gaian lab count from
`1` to `0` and the Spartan Defense Pod display from `1/1` to `0/1`. The
Spartan lab stayed at `1`. The other 26 cells in the seven-faction by
four-satellite-type matrix stayed fixed.

## Fixture and input

Each capture starts from its own original-generated private Conquer save and
matches all 33 checkpoints of the original Spartan Sky Hydroponics Lab launch.
After closing Bunker 118, the original `Ctrl+K` shortcut enters the Scenario
Editor. In the actual Satellite Summary, a right click in the Gaian Sky
Hydroponics cell sets the lab count to `1`. A separate right click in the
Spartan Defense Pod cell sets its count to `1/1`. Close returns to the map and
`Ctrl+K` deactivates the editor. The next report read verifies both counts
persist in the ordinary game.

In Orbital Attack View, the original initially offers the Gaians row with an
empty satellite target pane. Selecting Gaians exposes Sky Hydroponics Lab.
Selecting that row paints both choices selected and exposes the red Attack!
control. The recorder applies declared CRT and game random inputs of `1` at
this boundary and verifies them before clicking Attack! The separate launch
seed remains the input of the immutable predecessor. The original Operations
Director confirms the lab was destroyed. Acknowledging the notice clears both
target lists, then Satellite Summary verifies the final counts. Close restores
the map, still at MY2170 with displayed energy `90`.

[Case](cases/classic-orbital-attack-viewport.json) ·
[Frozen launch](classic-sky-hydroponics-launch-viewport.md) ·
[Recorder](classic_orbital_attack_viewport_original.py) ·
[Exact observation](observations/smac-gog-classic-orbital-attack-viewport.json)

## Locations and state

Thirteen checkpoints measure the original 800×600 framebuffer. Locations
include the report tabs, each of the 28 count glyphs, headings, footer buttons
and icons, globe viewport, faction and satellite selections, Attack!, and the
Operations Director title, message, illustration and acknowledgment. As the
success modal covers part of the globe pane, its checkpoint indexes the exposed
top slice. The returned map measures the Bunker 118 label, time and energy,
minimap camera and navigation controls.

| Original element | Measured viewport bounds |
| --- | --- |
| Gaian lab count, staged | `[344,104,349,113]` |
| Spartan Defense Pod count, staged | `[657,208,672,217]` |
| Gaian target row, selected | `[13,431,236,451]` |
| Sky Hydroponics Lab target row, selected | `[564,432,787,452]` |
| Attack! | `[153,309,647,329]` |
| Operations Director notice | `[140,202,657,399]` |
| Notice OK | `[152,369,646,389]` |
| Spartan Defense Pod count after attack | `[656,208,672,217]` |

The recorder compares six city slots, nine ground actors, all seven faction
rosters, selected native tile and waypoint fields, and eight facility bytes per
city to the post-launch state at every checkpoint. Native actor positions use
original map tiles independently from physical rectangles. The satellite
counts come from the original visible report, with separate palette glyph
counts for the two Defense Pod digits and slash. The saved source bytes remain
unchanged.

The sample covers one successful seeded attack on an editor-staged target.
Chance across seeds, attack failure, repeated-use denial, automatic defense,
ordinary Pod production, the moving globe and projectile's timing and audio,
and independent native satellite or closed-dialog relationship fields remain
unmeasured here. Private original saves, screenshots, and runtime logs stay
outside the normalized evidence.
