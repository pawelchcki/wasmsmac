# Original Needlejet same-year flight limit and home order

[Cases](cases/design-workshop-nanocell-sortie-limit.json) · [Observations](observations/smacx-gog-2.0-design-workshop-nanocell-sortie-limit.json)

Both pinned original Alien Crossfire cases reuse the private seed-1
Gaian fixture at 1024×768. The faction source adds Doctrine: Air
Power and Matter Compression. Both runs apply the original Fuel
Nanocells design in Workshop, then place either the stock Needlejet
slot 65 or the Nanocell slot 66 with the original Scenario Editor.
The opening Scout holds at Gaia's Landing (19,67). The editor closes
before the first move. [Prior Fuel Nanocells off-base fuel and loss trace](design-workshop-fuel-nanocells.md)

| Original action | Observed result |
| --- | --- |
| Apply Fuel Nanocells | The original quote changes from 16 to 24 minerals. The prototyped Nanocell design retains its stock chassis, weapon, armor and Fission reactor. |
| Use the same thirteen ordinary direction inputs | Both aircraft alternate between (21,67) and (23,67) after leaving the city. The stock aircraft completes ten steps, spending 30 native movement thirds. The Nanocell design completes twelve, spending 36 thirds. |
| Reach the respective movement limit | Each aircraft remains at (23,67), selection clears, and native order and work become 24 and 1 while the year stays MY2101. Subsequent direction keys move the map cursor between (21,67) and (19,67), even though the aircraft stays in place. |
| Click the aircraft tile and accept Never mind | The original Operations Director shows Move to Gaia's Landing (19,67). The red fuel readout shows 10/20 for stock or 12/24 for Nanocell. Never mind preserves the order. |
| Reopen the unit, focus Cancel orders and confirm | The original reselects the same aircraft and clears its order to zero. The same movement spent and work remain. |
| Press the next ordinary west direction | The game paints “That unit has already moved this turn.” and clears selection. The aircraft and every other native actor retain their positions. |

The trace retains all seven native faction, base and unit states,
treasuries, local terrain, and the original Workshop and placement
geometry. It distinguishes aircraft, cursor, camera and viewport
coordinates. Measured HUD, fuel, action notice, dialog frames and
focus use a top-left origin and exclusive right and bottom bounds.
The route ends during MY2101. Progress of the automatic home order
in a subsequent year falls outside this scope. Original screenshots
and other raw runtime artifacts stay private.

Use the [original capture dependencies](ai-opening-contract.md#capture)
and shared Wine bootstrap lock when recording.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/design-workshop-nanocell-sortie-limit.json \
  --command 'python3 tools/behavior-tests/state_trace/workshop_nanocell_sortie_limit_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-nanocell-sortie' \
  --output /tmp/smac-nanocell-sortie.json --timeout 600 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_workshop_nanocell_sortie_limit.py'
```
