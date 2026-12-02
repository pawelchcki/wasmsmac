# Original Colony Pod Build Base at an owned land port

Both cases use the pinned GOG Alien Crossfire executable, Gaian Citizen
seed 1, seven factions and the [armored Sea Colony coastal fixture](design-workshop-sea-colony.md).
Both create and retain the same armored Foil design through the original
Workshop. The original Scenario Editor’s Create Unit chooser places either
that design or the stock land Colony Pod at Gaia’s Landing (19,67). In both
fresh runs the editor is deactivated, Tab selects native actor 7 and the
game receives the ordinary `B` key. The compared pre-input states match
across every original faction, city, project, treasury and tile. Only the
placed actor’s design and its derived name differ in the measured native world.

| Original design | Result at the same owned land port |
| --- | --- |
| Armored Sea Colony Pod, design 68 | The map reads “Land units may not perform this function in sea squares, and vice versa.” Its glyph bounds are `[308,528,713,539]`. All native fields and map tiles remain unchanged. The population remains one and actor 7 stays selected. |
| Stock Colony Pod, design 0 | The original removes actor 7 and selects Scout Patrol in slot 0. Existing city slot 0 grows from population one to two, with two workers. Its resources remain one nutrient and nine minerals, with Formers active and an empty waiting queue. Both city membership and all terrain rows remain unchanged. |

The native tile contour is 64. The port’s center projects to `[528,312]`
from the recorded camera. The two chooser rows have painted bounds
`[171,365,831,381]` and `[171,270,831,286]`, respectively. The original
places the focused design with the displayed OK at `[654,520]`. The native
world and viewport coordinates retain their own spaces. The geometry
records the map name and population glyphs, selected-unit HUD where shown,
and the actual terrain-domain message. The two observed outcomes cover
only this owned land-port context. Joining an ocean city, joining a capped
city, and terrain eligibility beyond this location remain open.

The [test cases](cases/colony-port-build.json) use two fresh original
captures per design. Each settled checkpoint preserves all seven faction
slots, all native cities and actors, and the original 1,600 tile rows. Raw
frames, original assets and Wine state stay owner-only. Configure Wine and
its Windows Python helper as for the coastal fixture.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/colony-port-build.json \
  --command 'python3 tools/behavior-tests/ui/colony_port_build_original.py --assets /path/to/game --wine /path/to/wine --artifacts /private/raw' \
  --output /private/colony-port-build.json --repeat 2 --jobs 1 --timeout 600
python3 -B -m unittest discover -s tools/behavior-tests -p test_colony_port_build_reference.py
```
