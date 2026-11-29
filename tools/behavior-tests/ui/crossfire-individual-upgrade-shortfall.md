# Original Alien Crossfire compact individual Upgrade with 11 credits

The [case](cases/crossfire-individual-upgrade-shortfall.json) uses the
same original Alien Crossfire executable, physical 800×600 display, seed-1
arid map, Applied Physics and Industrial Base as the
[funded compact Scout Upgrade](crossfire-individual-upgrade.md). Its private
copied Gaian source omits the funded case's 100-credit opening bonus.
The seven original opening and Workshop authoring checkpoints match after
accounting for those 100 credits. The native records include the authored
Laser Infantry and the two original predesigned destinations.

| Original control | Observed result |
| --- | --- |
| MENU, Action, Upgrade Unit | Upgrade Unit has light glyphs and the Ctrl+U shortcut. The chooser shows Synthmetal Garrison for 30, Laser Squad for 50 and Laser Infantry for 30. Names and prices use black glyphs, with a blue fill marking the focused row. Synthmetal Garrison starts focused. |
| Chooser Cancel, then Ctrl+U | Cancel returns to the still-open map menu. Ctrl+U closes that menu and reopens the chooser with its original default focus. |
| Select Laser Squad and press Return | Operations Director reports a 50-credit price and only 11 in reserve. The notice presents one OK button. Down leaves its measured layout unchanged. Clicking OK returns to the map. |
| Reopen and try Synthmetal Garrison, then Laser Infantry | The default selection produces the 30-credit Garrison notice. Two Down presses on another reopen select Laser Infantry and produce its 30-credit notice. Return dismisses each notice. |

All attempts leave the original in MY2101 with 11 Gaian credits
and the same selected Scout Patrol at map tile (19, 67). The Scout
still has one move available. Gaia's Landing retains Colony Pod with
13 minerals and an empty waiting queue. The original native snapshots
guard all seven factions, city projects and queues, treasuries, designs
and actor state at each checkpoint.

The [recording](observations/smacx-gog-2.0-crossfire-individual-upgrade-shortfall.json)
contains 19 checkpoints from two matching original runs. It includes painted
chooser rows, names, prices, fills, focus, both chooser buttons, all four text
lines of each original notice, and the map HUD. In physical viewport pixels,
the chooser outline measures `[143, 87, 656, 358]`, the notice outline
`[142, 87, 658, 356]` and its OK button `[152, 252, 646, 272]`.
Right and bottom edges are exclusive. The OK button has no painted
selection highlight. The funded case's 111-credit Laser Squad quote instead
presents decline and confirmation responses for the same 50-credit price.
Exact-price reserves, other source units and Upgrade from the Workshop
are outside this case. Raw captures stay private.

## Re-record

Use the installed assets, Wine and Windows Python helper described by the
[stock Workshop case](design-workshop-trace.md).

```sh
PYTHONPATH=tools/behavior-tests \
GLSMAC_CONTEXT_BOOTSTRAP_LOCK=/tmp/wasmsmac-original-capture-wine.lock \
  python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-individual-upgrade-shortfall.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_individual_upgrade_shortfall_original.py --assets /path/to/original --wine /path/to/wine --artifacts /tmp/smac-compact-individual-shortfall-raw' \
  --output /tmp/smac-compact-individual-shortfall.json --repeat 2 --jobs 1 --timeout 600
python3 -m unittest discover -s tools/behavior-tests -p 'test_crossfire_individual_upgrade*.py'
```
