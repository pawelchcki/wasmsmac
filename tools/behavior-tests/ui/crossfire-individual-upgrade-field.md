# Original Alien Crossfire compact individual Upgrade outside a base

The [case](cases/crossfire-individual-upgrade-field.json) uses the same
original, physical 800×600 display, seed-1 arid map and private Gaian source
as the [funded in-base Scout case](crossfire-individual-upgrade.md).
Applied Physics, Industrial Base and the 100-credit opening bonus are
identical. The first seven opening and Workshop checkpoints match that
setup through Done after the original applies Laser Infantry.

| Original action | Observed result |
| --- | --- |
| Ctrl+U and Cancel at Gaia's Landing | Scout Patrol unit 0 initially stands on the city tile (19, 67) in MY2101, with one move and 111 credits. Ctrl+U opens the destination chooser. Cancel preserves the unit and world. |
| Keypad Right | The Scout moves east to (21, 67). There is no base on that tile. Its HUD shows flat arid terrain and 212m elevation. The original advances to MY2102 with 112 credits. The same Scout becomes active with one move. |
| Ctrl+U and Cancel outside the base | The field chooser offers the same three designs as in the city. It starts on Synthmetal Garrison and Cancel preserves the observed world. |
| MENU, Action, Upgrade Unit | The original Action cascade omits Obliterate Base on the field tile. The Upgrade Unit row moves up one row and still paints light glyphs with Ctrl+U. Clicking the moved row opens the same destination chooser. |
| Choose Laser Squad and confirm | Operations Director quotes 50 credits with 112 available. Down focuses the confirmation. Return charges 50 credits and spends three movement thirds while still in MY2102. The same unit becomes Laser Squad slot 65 and stays on (21, 67). |
| Automatic advance and guide Close | In MY2103 the same unit is active with one move and the treasury reads 63. The original positions the guide on the lower right with a leader from the unit. Close dismisses it and preserves the observed world. |

The [recording](observations/smacx-gog-2.0-crossfire-individual-upgrade-field.json)
preserves 14 checkpoints from two matching original games. Each snapshot
retains all seven players, units, city projects, queues and treasuries.
Gaia's Landing stays on (19, 67), keeps Colony Pod and an empty waiting
queue, and accumulates 13, then 14 and 15 minerals across the two advances.
The source Scout has an independent home-base ID of −1 throughout. The
rendered source-city caption, field Scout highlight, selected-tile HUD,
menu cascade, chooser, quote and guide have measured viewport locations.

Bounds use physical 800×600 viewport pixels with exclusive right and
bottom edges. The field Upgrade Unit row measures `[139, 462, 361, 476]`
and the guide's Close control measures `[374, 557, 774, 577]`. Its leader
measures `[527, 215, 576, 439]`. The guide covers the lower-right year and
treasury readouts until Close. The read-only confirmation sampler records
three matching native tuples around the actual Return input, with full
native state before and after. One private sample stream also read the
new design and spent movement alongside the old 112-credit balance.
The sampler reads the fields separately, so their internal update order
and the timing between tuples remain unverified.

The field result covers this ready Scout on the adjacent empty tile.
Farther tiles, ownership boundaries, damaged or spent units, and other
source designs remain outside the case. Raw captures stay private.

## Re-record

Use the installed assets, Wine and Windows Python helper described by the
[stock Workshop case](design-workshop-trace.md).

```sh
PYTHONPATH=tools/behavior-tests \
GLSMAC_CONTEXT_BOOTSTRAP_LOCK=/tmp/wasmsmac-original-capture-wine.lock \
  python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-individual-upgrade-field.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_individual_upgrade_field_original.py --assets /path/to/original --wine /path/to/wine --artifacts /tmp/smac-compact-individual-field-raw' \
  --output /tmp/smac-compact-individual-field.json --repeat 2 --jobs 1 --timeout 600
python3 -m unittest discover -s tools/behavior-tests -p 'test_crossfire_individual_upgrade*.py'
```
