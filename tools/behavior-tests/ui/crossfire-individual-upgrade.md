# Original Alien Crossfire compact individual Upgrade

The [case](cases/crossfire-individual-upgrade.json) replays seven verified
opening and Workshop authoring checkpoints from the original
[800×600 funded setup](crossfire-workshop-upgrade.md). The copied Gaian
source grants Applied Physics, Industrial Base and a 100-credit opening
bonus. The original supplies Synthmetal Garrison and Laser Squad, and
the player uses Workshop Apply to author Laser Infantry. In MY2101,
stock Scout Patrol unit 0 is selected at Gaia's Landing on tile (19, 67).
Its home base ID is -1 and the city is producing Colony Pod with 13
minerals and an empty waiting queue.

| Original controls | Observation |
| --- | --- |
| MENU, Action, Upgrade Unit | The original Action row shows Ctrl+U. Operations Director proposes Synthmetal Garrison for 30 credits, Laser Squad for 50, and Laser Infantry for 30. Synthmetal Garrison starts focused. The chooser has separate OK and Cancel controls. |
| Click chooser Cancel, then Ctrl+U | Cancel preserves the Scout, city and all observed native state. Ctrl+U reopens the chooser on Synthmetal Garrison with the main menu closed. |
| Down and Return, then decline | Down focuses Laser Squad. Return opens the separate 50-credit quote with 111 available and “Never mind—too expensive” focused. Enter declines it and preserves the same unit, projects, designs, treasuries and other actors. |
| Ctrl+U, Down, Return, Down, Return | The chooser resets to Synthmetal Garrison again. Selecting Laser Squad and confirming its quote charges 50 credits in MY2101. Unit 0 becomes Laser Squad slot 65 in place, spends three thirds of movement, and clears from active selection. |
| Automatic advance and Close | The original advances to MY2102. The same unit returns to active selection with zero movement spent and the treasury reaches 62. A Laser Squad guide appears. Its Close button returns to the map showing 2-2-1 statistics, one available move and the same tile. Gaia's Landing keeps Colony Pod and its empty queue, with 14 minerals after the advance. |

The [recording](observations/smacx-gog-2.0-crossfire-individual-upgrade.json)
holds 16 checkpoints across two matching original runs. It measures the
Action cascade, three destination rows and prices, both quote responses
and focus, and the guide text and Close button. It also records the
selected-unit HUD, map coordinates, city project and treasury. The original
dialog outline is `[143, 87, 656, 358]`. Bounds are physical 800×600 viewport
pixels with exclusive right and bottom edges. The three selected-unit
confirmation samples record fields observed in both runs around the actual
Return input. In the first MY2102 sample with 61 credits and no selected
unit, one run read zero movement spent and the other read three. The sampler
reads those fields separately, so their update order remains unverified.
Full all-player native state is recorded before confirmation and after
the automatic advance, together with each settled UI checkpoint. Raw
timing samples and screenshots stay private.

The [1024×768 individual Upgrade case](design-workshop-individual-upgrade.md)
follows a built Laser Infantry and starts with its direct Laser Squad
quote. This compact case covers the opening Scout on an owned city tile
with one ready unit, the observed 111-credit balance and the two-stage
chooser. Later turns, away-from-city upgrades and timing intervals between
the sampled confirmation states remain outside this case.

## Re-record

Use the installed original assets, Wine and Windows Python helper described
by the [stock Workshop case](design-workshop-trace.md).

```sh
PYTHONPATH=tools/behavior-tests \
GLSMAC_CONTEXT_BOOTSTRAP_LOCK=/tmp/wasmsmac-original-capture-wine.lock \
  python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-individual-upgrade.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_individual_upgrade_original.py --assets /path/to/original --wine /path/to/wine --artifacts /tmp/smac-compact-individual-upgrade-raw' \
  --output /tmp/smac-compact-individual-upgrade.json --repeat 2 --jobs 1 --timeout 600
python3 -m unittest discover -s tools/behavior-tests -p 'test_crossfire_individual_upgrade.py'
```
