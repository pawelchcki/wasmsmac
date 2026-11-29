# Original Alien Crossfire compact Workshop exit on a named Laser draft

The [case](cases/crossfire-workshop-named-done-cancel.json) uses the pinned
GOG original at physical 800×600. It reuses the
[funded compact Gaian opening](crossfire-workshop-upgrade.md) through
selection of Laser. The private faction copy supplies Applied Physics,
Industrial Base and a 100-credit opening bonus. Both exits start from the
same new infantry draft with Laser, no armor, Fission, and no special
abilities. The original quotes 16 minerals. Neither exit uses Apply.

| Original action | Observed result |
| --- | --- |
| Rename, type Ray Scout, and click OK | The editor initially selects “Laser Infantry.” The typed glyphs and caret appear in the name field. OK puts Ray Scout in draft slot 66. The active design table still lacks slot 66. |
| Workshop Cancel, then open City Change | Cancel closes the editor and discards the draft. City Change has six offers. Colony Pod starts focused at index 3. Ray Scout is absent. |
| Recreate the same draft and click Workshop Done | Done closes the editor and installs Ray Scout at native slot 66 with the same components. The row has native stored cost 2 and its prototyped flag is set. The original stays in MY2101. |
| Open City Change and focus Ray Scout | Ray Scout is the first of seven offers, with “3 turns” and “2-1-1.” Colony Pod initially remains focused at index 4. Clicking Ray Scout moves focus to index 0. Escape returns to the Colony Pod project. |
| Reopen Workshop and inspect Ray Scout | The original opens on empty draft slot 67. Clicking the occupied “3. RAY” column selects native slot 66 and renders the full “Ray Scout” preview. Cancel returns to the map with the installed design still present. |

The [recording](observations/smacx-gog-2.0-crossfire-workshop-named-done-cancel.json)
contains 27 checkpoints across two matching original runs. It preserves
all seven factions' observed world, actors, city queues and treasuries.
Gaia's Landing retains Colony Pod, 13 stored minerals and an empty waiting
queue throughout. Only the Done branch allocates the named prototype row.

| Measured element | Physical viewport bounds |
| --- | --- |
| Rename dialog | `[167, 249, 633, 353]` |
| Selected Laser Infantry name | `[226, 290, 308, 307]` |
| Typed Ray Scout glyphs | `[227, 293, 286, 307]` |
| Visible insertion caret | `[287, 290, 288, 307]` |
| Workshop Done | `[131, 347, 236, 367]` |
| Workshop Cancel | `[563, 347, 668, 367]` |
| Ray Scout production card and focus | `[64, 4, 196, 109]` and `[65, 5, 195, 108]` |
| Ray Scout roster card | `[223, 538, 270, 588]` |

Right and bottom edges are exclusive. The trace also measures all 15
visible City Change card frames, applicable title and detail glyphs, and
the four picker buttons. Caret samples record its visible position.
Caret timing, Save/Load and building the design are outside the case.
Raw screenshots and the private source copy stay local.

## Re-record

Use the original installation, Wine and Windows Python helper described
by the [stock Workshop case](design-workshop-trace.md).

```sh
PYTHONPATH=tools/behavior-tests \
GLSMAC_CONTEXT_BOOTSTRAP_LOCK=/tmp/wasmsmac-original-capture-wine.lock \
  python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-workshop-named-done-cancel.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_workshop_named_done_cancel_original.py --assets /path/to/original --wine /path/to/wine --artifacts /tmp/smac-compact-workshop-named-raw' \
  --output /tmp/smac-compact-workshop-named.json --repeat 2 --jobs 1 --timeout 600
python3 -m unittest discover -s tools/behavior-tests -p 'test_crossfire_workshop_named_done_cancel.py'
```
