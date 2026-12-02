# Original land Former Terraform Up, Down and Level

Each case starts a private GOG Alien Crossfire original with Gaian Citizen
standard rules, all seven factions and reference seed 1. The declared 40×80
map is arid land at contour 84, with a Rocky tile at `(21,67)`. The Gaian
starting inputs add one stock Former, Environmental Economics and a 250-credit
bonus through the faction file. The recorder verifies the original executable
and unchanged expansion rules, and records the synthesized map and faction
digests alongside the evidence. The original creates the native world and
executes the work through its own controls.

The original Scout holds at Gaia's Landing `(19,67)`. The independent stock
Former, native slot 1, moves one tile east and spends six native movement
thirds. After one ordinary turn it has movement available on the Rocky & Arid
tile at 1,212 m. The recorder clicks the visibly enabled command in the
original Terraform cascade. The target's camera projection is `[624,312]`
in the 1024 × 768 original viewport.

The Up and Down branches show the Planetary Ecologist quote with nine credits
due and 262 in reserve. The Cancel row has default focus and selecting Expend
preserves the balance and native world. Original OK at `[510,402]` subtracts
nine credits and starts work. The separate Level branch starts directly and
keeps 262 credits. All three settle at two initial work units and three
movement thirds spent, with the terrain unchanged at assignment.

| Original command and measured row | Native order | Observed original completion at `(21,67)` |
| --- | --- | --- |
| Terraform Up (12 turns), `[140,201,450,221]` | 20 | MY2113, contour 84→116, elevation 1,212→2,812 m. The surface remains Rocky & Arid. |
| Terraform Down (12 turns), `[140,221,450,241]` | 21 | MY2113, contour 84→78, elevation 1,212→912 m, and Rocky & Arid becomes Rolling & Arid. |
| Terraform Level (8 turns), `[140,241,450,261]` | 22 | MY2109, contour 84 and elevation 1,212 m remain. Rocky & Arid becomes Rolling & Arid. |

The original clears each completed order and work counter. The same worker
stays at the target, with three movement thirds spent at the settled boundary.
In both height cases the target is the only changed contour in the paired
ready and completed whole-map reads. Up also records climate-byte changes at
the target and `(17,67)` and `(19,67)`. Down records a climate-byte change
at the target alone. Level preserves all recorded contours and climate bytes.

On the longer height branches, the original pauses at MY2112 for the Gaian
Biogenetics discovery. The trace records the breakthrough, unchanged
default research priorities, the first-discovery Monument and its gallery.
The observed OK, Back and Close controls return to the same turn. The native
work counter stays at 20 while the four original displays are open and reaches
22 on the settled map before the next ordinary Turn Complete action.

The 1,600-tile native terrain projection is present at the ready and completed
checkpoints. The work site's contour, climate, rockiness, occupant slot and
item bits are captured throughout. Every checkpoint retains all seven native
faction records and balances, all city and unit locations, queues and recorded
production fields. The original UI measurements use top-left viewport pixels
with exclusive right and bottom. They include the command, actual payment and
research controls where shown and observed map HUD glyphs. Native map tiles
and the camera projection are separately labeled. The cases cover one
funded rocky inland site with a standard Former. Cost formulas, other terrain
eligibility, different workers and coastal interactions require separate cases.

## Reproduce

Configure the pinned original assets, Wine, Tesseract and the Windows Python
helper in `SMAC_UI_WINDOWS_PYTHON_ROOT`. Give each recorder an owner-only
artifact directory. Use `raise`, `lower` or `level` as `ACTION`.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases "tools/behavior-tests/state_trace/cases/land-former-height-$ACTION.json" \
  --command "python3 tools/behavior-tests/state_trace/land_former_height_original.py --action $ACTION --assets /path/to/game --wine /path/to/wine --artifacts /private/raw" \
  --output "/private/land-former-height-$ACTION.json" --repeat 2 --jobs 1 --timeout 540
python3 -B -m unittest discover -s tools/behavior-tests -p test_land_former_height_reference.py
```
