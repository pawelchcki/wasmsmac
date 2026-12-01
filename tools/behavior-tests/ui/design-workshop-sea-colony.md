# Original armored Sea Colony refusal and offshore founding

The pinned GOG Alien Crossfire 2.0 executable uses the established 40×80
Gaian Citizen coastal fixture with seed 1. Its private Gaian source adds
Doctrine: Flexibility and Industrial Base to the starting Ecology. The
observer verifies 31 shelf tiles and native technologies `[1,6,36]`.
[Original coastal fixture](design-workshop-coastal-foil.md).

The original Workshop starts on the new Foil and Colony Module draft.
Selecting Synthmetal Armor raises the quoted cost from 56 to 64 minerals.
Apply creates native slot 68 with armor 1, stored cost 8 and the prototyped
flag. Its visible name is Sea Colony Pod, also used by the unarmored slot 67.
The original unit creation chooser paints two same-named rows. The recorder
selects the second one and verifies that the editor places the authored slot
68 as unit 7 at Gaia's Landing `(19,67)`, with home city 0. The ordinary
movement and founding inputs follow editor deactivation.

The first eastward input moves the pod to shelf `(21,67)` and spends three
native movement units. Build Base paints the adjacent-base refusal and leaves
that actor on the tile with its movement and the seven existing cities
intact. The next eastward input reaches `(23,67)` at six movement spent.
Build Base opens the original name field. Cancel returns to the selected pod.
Reopening offers Garden of the Deep again. OK consumes the pod and appends
Gaian city 7 on the shelf at `(23,67)` in MY2101.

The original Monument displays its first-founding caption and Back. The
following gallery has Close. Closing it exposes the Chief Librarian report
that Garden of the Deep was founded in 2101. Acknowledgment opens the new
city. The Facilities panel displays Pressure Dome, matching native facility
bit 26. The new city has population one, one worker, ten minerals in both
observed fields, Synthmetal Garrison active, and an empty waiting queue.
The seven pre-existing cities, all other units, all seven research records,
treasuries and observed diplomatic relationships remain as recorded at opening.

| Original element | Measured physical viewport bounds |
| --- | --- |
| Synthmetal Armor option | `[351,172,456,263]` |
| Authored Sea Colony Pod Create Unit row | `[171,365,831,381]` |
| Adjacent-base refusal text | `[385,528,638,539]` |
| Name selection | `[323,294,454,314]` |
| Name OK and Cancel | `[271,334,508,354]` and `[514,334,751,354]` |
| Monument founding headline | `[257,132,744,143]` |
| Monument Back and Close | `[824,748,1024,767]` |
| Chief Librarian OK | `[182,422,840,442]` |
| New city title | `[356,590,667,614]` |
| Pressure Dome | `[720,126,806,135]` |
| Garden of the Deep map label | `[668,331,773,342]` |

Two fresh original sessions agree exactly at 30 checkpoints. The trace
indexes 621 viewport rectangles, 618 map points, 30 native camera origins
and 90 viewport projections. Bounds use a top-left origin and exclude the
right and bottom edges. The native map camera projects the capital, refusal
site and founding site to
`(528,312)`, `(624,312)` and `(720,312)` respectively. The trace measures
shelf labels and visible pod hull and flag at the exercised movement stages.
The selected flag can blink after Cancel. That checkpoint measures the hull
and HUD. The first valid refusal sample preserves the transient status text.
The name form bounds cover the measured interior controls. The naming font's
ambiguous final glyph is checked against the actual founded city's native name
and the separately painted report. Original artwork frames and preparation
screenshots stay private. Artwork timing and stock land, deep ocean and
foreign territorial eligibility are separate cases.

Configure the Windows helper with `SMAC_UI_WINDOWS_PYTHON_ROOT` and prepare
owner-only artifact and output directories. The focused tests are asset-free.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/design-workshop-sea-colony.json \
  --command 'python3 tools/behavior-tests/ui/workshop_sea_colony_original.py --assets /path/to/game --wine /path/to/wine --artifacts /private/raw' \
  --output /private/sea-colony.json --repeat 2 --jobs 1 --timeout 450
python3 -m unittest discover -s tools/behavior-tests -p test_workshop_sea_colony.py
```
