# Original Workshop Copter repeated away-year damage and loss

[Case](cases/design-workshop-copter-endurance.json) · [Original observations](observations/smacx-gog-2.0-design-workshop-copter-endurance.json)

The original GOG Alien Crossfire uses the existing Gaian Copter sortie
fixture at 1024×768. The seed, rules, map, difficulty, starting
technologies and credit bonus match that fixture. Each fresh run
executes and exactly checks the frozen 14 Workshop authoring and
13 sortie checkpoints. The continuation starts in M.Y. 2103 with the
selected Trained Gun Copter, runtime 7 and design 66, at (21, 67).
Its native damage is 3 and tile (21, 67) has no base. [Authoring](design-workshop-copter.md) · [First away year](design-workshop-copter-sortie.md)

| Original action | Observed result |
| --- | --- |
| Click Turn Complete and choose Yes without moving | The Operations Director initially selects Cancel. Focusing Yes changes only the dialog. In M.Y. 2104, the same Copter is still selected at (21, 67) with native damage 6 and a red Damaged 60% readout. |
| End another year at (21, 67) | In M.Y. 2105, native damage becomes 9. The research priority overlay appears with the original Explore checkbox marked. The underlying HUD still paints 60%; after OK it paints 90%. Moves 10 and Fuel 10/10 remain visible at all live checkpoints. |
| End the fourth consecutive year outside the base | In M.Y. 2106, runtime 7 and the outside tile's vehicle marker disappear. The original clears the active unit pane and retains the tile readout at (21, 67). Gaia's Landing still prints the Trained Gun Copter as its current project. The native design stays in slot 66, project 66 remains active, and mineral stock reaches 5 with an empty waiting queue. |

The 30% yellow and 60% and 90% red damage glyphs occupy
`[75, 726, 99, 735]`. The capture measures the active-unit pane,
fuel and movement readouts, map labels, Turn Complete, the dialog
choices and focus, and the research dialog and checkboxes. Bounds use
physical viewport pixels from the upper left with exclusive right
and bottom edges. Native state includes actors and bases of all seven
factions, each treasury, map selection, both local tiles, garrison and
the city project. Two fresh originals matched all 10 new checkpoints,
yielding 256 indexed viewport rectangles and 169 native map-tile points.
These counts exclude the 27 reverified inherited checkpoints.

The home and outside continuations share equivalent full native
world snapshots and all treasuries in M.Y. 2104 and M.Y. 2105 apart
from the authored Copter's location and damage. The original home
route reaches native damage 0 during M.Y. 2105. [Home recovery](design-workshop-copter-recovery.md)

The published loss checkpoint is the settled map and native unit
table. Brief notices and exact sprite timing remain outside this
record. Original screenshots and runtime artifacts stay private.

Use the [original capture dependencies](../state_trace/ai-opening-contract.md#capture)
and shared original Wine bootstrap lock when recording.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/design-workshop-copter-endurance.json \
  --command 'python3 tools/behavior-tests/ui/workshop_copter_endurance_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-copter-endurance' \
  --output /tmp/smac-copter-endurance.json --timeout 600 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_workshop_copter_endurance.py'
```
