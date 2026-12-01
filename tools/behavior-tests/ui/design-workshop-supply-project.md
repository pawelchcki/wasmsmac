# Original Workshop Supply contribution to The Weather Paradigm

The pinned GOG Alien Crossfire 2.0 executable runs at physical 1024×768 on
Wine 11.20. The seed-1 Gaian Citizen opening uses the flat arid 40×80 map
and adds Industrial Automation and Industrial Base in a private copy of the
Gaian faction source. Original native Gaian technology IDs are `[1,6,46]`.
The capture fingerprints the original executable, map and effective source.

The original Workshop selects stock Supply Crawler slot 5 and chooses
Synthmetal Armor. The design changes from Infantry, Supply, No Armor and
Fission Plant to the same recipe with Synthmetal Armor. The visible cost
changes from 24 to 40 minerals. Apply registers `Supply` in native slot 127
with stored cost 5 and the prototyped flag. City Change lists both the stock
Supply Crawler and the authored Supply. The original capital commits The
Weather Paradigm through the same City Change picker, with native project
`-72`, an empty waiting queue and nine stored minerals.

The original Scenario Editor places the authored design as Gaian unit 7
at Gaia's Landing `(19,67)`, with that city recorded as the unit's home.
The recorder exits the editor before using the selected unit's original
`O` action. The Operations Director offers Continue moving and Assign to
secret project. The quoted project progress is 9 of 160 minerals. The first
confirmation accepts Continue moving. The native unit and stock are present
when the prompt is reopened with the same quote. The second confirmation
chooses Assign to secret project. The settled map selects the original
Scout Patrol and the Supply unit disappears. The city's two native mineral
fields both move from 9 to 49. Reopening the city shows The Weather Paradigm
with an estimated 111 turns, down from 151. The same authored Workshop row
remains registered. All seven factions, units, cities, energy balances and
observed relationships are guarded throughout MY2101.

| Original control or label | Measured viewport bounds |
| --- | --- |
| Stock Supply roster card | `[243,706,313,756]` |
| Synthmetal Armor | `[351,172,456,263]` |
| Apply | `[243,489,348,509]` |
| Weather Paradigm City Change card | `[581,177,713,282]` |
| Supply Create Unit row | `[171,308,831,324]` |
| Continue moving | `[183,420,838,440]` |
| Assign to secret project | `[183,442,838,462]` |
| 9 of 160 minerals glyphs | `[528,446,645,458]` |
| Contribution OK | `[183,472,838,492]` |
| Weather Paradigm city title | `[26,643,107,666]` |
| Stored mineral paint before and after | `[16,677,127,681]` and `[16,677,127,691]` |

Two fresh original sessions agree exactly across 32 checkpoints. The trace
indexes 821 viewport rectangles, 551 original map points, 32 native camera
origins and 32 viewport projections. Rectangles use top-left coordinates
and exclusive right and bottom edges. The live camera projects the native
city tile to `(528,312)` at each checkpoint. The intermediate Create Unit scroll
page measures row and label ink positions. Its narrow unit type strokes
remain ambiguous to OCR. Raw frames and native diagnostics stay private.

This case covers one original Secret Project contribution below the remaining
mineral requirement, including the preceding decline. Natural unit production,
assignment to prototype development, project completion, and overflow remain
separate cases.

Configure the Windows Python helper with `SMAC_UI_WINDOWS_PYTHON_ROOT` and
use owner-only artifact and output directories.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/design-workshop-supply-project.json \
  --command 'python3 tools/behavior-tests/ui/workshop_supply_project_original.py --assets /path/to/game --wine /path/to/wine --artifacts /private/raw' \
  --output /private/supply-project.json --repeat 2 --jobs 1 --timeout 450
python3 -m unittest discover -s tools/behavior-tests -p test_workshop_supply_project.py
```
