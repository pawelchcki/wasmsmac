# Original Infantry Air Superiority against a Needlejet

[Cases](cases/design-workshop-ground-sam.json) · [Observations](observations/smacx-gog-2.0-design-workshop-ground-sam.json)

Both original GOG Alien Crossfire cases use the accepted Citizen,
Gaian, 40×80 arid Air Superiority fixture with private Doctrine:
Air Power and seed 1. Both apply Air Superiority to the stock Scout
recipe in the original Workshop. Infantry, Hand Weapons, Scout armor
and Fission Plant stay the same. The native SAM Scout Infantry
occupies prototyped slot 127 with ability mask 32 and stored cost 1.
Both recipes quote 8 minerals. The first picker offers No Special
Ability and Air Superiority. [Earlier air-to-air reference](design-workshop-air-superiority.md)

The original Scenario Editor creates the selected infantry at
Gaia's Landing (19,67). The opening Scout stays on Hold. The editor
closes before the encounter, and the original Confirm Odds setting
is enabled. The inherited guarded fixture moves one Hive actor
from (1,3) to (20,68), binds it to the original stock Gun Needlejet
design and sets both directed relationship flags. The two branches
share the same air target, RNG inputs and actual controls.

| Original operation | Observed result |
| --- | --- |
| Inspect the target tile and use V to enter unit view | The original activates the chosen infantry at Gaia's Landing. |
| Try the ordinary southeast attack with stock Scout | The game says units without Air Superiority may not attack air units in flight. The stock Scout spends zero movement, remains selected and keeps the Needlejet in place. |
| Use the same input with SAM Scout Infantry | The actual Security Chief quotes 14 to 7. The battle HUD paints strength 1.75 versus 0.87 and power 10 for each. The preview spends three native movement thirds. |
| Choose the original No option and re-attack | Cancelling restores those thirds. Reopening offers the same quote, and Down focuses Proceed. |
| Proceed and acknowledge promotion | The original paints DESTROYED on the Needlejet card, displays Power 8 versus 0, and promotes the SAM infantry to Disciplined. Native damage reads 2 for the infantry and 10 for the Needlejet while the promotion is open. |
| Close the original milestone and gallery | The defeated aircraft is removed. Native unit slots compact and the same surviving SAM infantry remains at Gaia's Landing with damage 2 and movement spent 3. The inspected target tile is empty. |

The trace retains all seven native faction, base and unit states,
two encounter tiles, treasuries, city minerals, relations, camera
and viewport projections. It measures the original Workshop,
placement, confirmation and promotion controls, combat panels
and settled map. Viewport bounds use exclusive right and bottom
edges. Native battle rectangles keep their own coordinate space.
The full-screen milestone records its visible geometry and native
world. In two private original captures, the hidden battle HUD read
mode 0 in one and mode 10 with old panel rectangles in the other.
Both native readings remain private and the background teardown
timing stays unresolved. The battle HUD is recorded at the preceding
promotion and the following gallery and settled map checkpoints.

The scope covers the declared adjacent outside-base aircraft and
one infantry weapon. Original screenshots and raw runtime artifacts
remain private.

Use the [original capture dependencies](ai-opening-contract.md#capture)
and shared Wine bootstrap lock when recording.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/design-workshop-ground-sam.json \
  --command 'python3 tools/behavior-tests/state_trace/workshop_ground_sam_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-ground-sam' \
  --output /tmp/smac-ground-sam.json --timeout 600 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_workshop_ground_sam.py'
```
