# Original Workshop Copter production and away-year damage

[Case](cases/design-workshop-copter-sortie.json) · [Original observations](observations/smacx-gog-2.0-design-workshop-copter-sortie.json)

The original GOG Alien Crossfire runs at 1024×768 as the Gaians at Citizen
on the seed-one flat arid 40×80 Load Map fixture. The private Gaian input
adds `DocAir`, `MindMac`, and `Integ` alongside Ecology, and adds a starting
`ENERGY, 100` bonus using the existing first-city Hurry fixture. Each run
executes and checks 14 original Workshop and City Change checkpoints against
the previously frozen Copter observation. The checks include the painted
controls, live draft and all-player native world. The shared startup harness
sets both original RNGs to seed 1 in the name wizard. After setup, normal
original inputs drive the observed play. [Copter authoring](design-workshop-copter.md) · [Full-price Hurry fixture](first-city-hurry-full.md)

| Actual input | Original observation |
| --- | --- |
| Choose the already committed Trained Gun Copter as the project | Gaia's Landing has 9 minerals, an empty waiting queue, and a painted 15-turn estimate. Design slot 66 has Copter chassis 6, weapon and armor 0, Fission 1, High Morale flag 16,384 and stored cost 3. Its prototyped bit is already set. |
| Open Hurry, move focus from Never mind to Spend, press Return | The Operations Director quotes 82 of 111 credits and offers Never mind, full payment and partial payment. Focus leaves the world unchanged. Full payment takes Gaia from 111 to 29 credits and raises stored minerals from 9 to 24. The project remains slot 66 with 0 turns painted, while every foreign balance and every other native world field stays unchanged. |
| Close the city, hold the original Scout, end the year | In M.Y. 2102, the original displays the first-aircraft milestone and creates runtime unit 7 at Gaia's Landing (19, 67), owned by the Gaians with home base 0 and design 66. The city retains the project with one stored mineral. Back and Close dismiss the milestone gallery. The map displays the build notice and selects the Copter. |
| Move east one actual step | The selected Copter leaves the home garrison and occupies (21, 67), a tile with no base. Native movement spent is 3. The HUD changes from Moves 10 and Fuel 10/10 to Moves 9 and Fuel 9/10. Actor identity, damage, home city and project remain stable. |
| End the year and confirm Yes in the prompt | The original initially highlights Cancel. Selecting Yes and pressing Return advances to M.Y. 2103. The Copter remains selected on (21, 67) with the same identity, home and design. Native damage becomes 3 and movement spent returns to 0. The painted HUD reports Damaged 30%, Moves 10 and Fuel 10/10. Gaia's Landing retains project 66 and now has two minerals. |

The trace records the original quote, all three quote choices, action faces,
caption and focus, City project and price fields, the aircraft milestone and
return buttons, the active map HUD and confirmation, and the city, unit and
both tile anchors. Focus is read from painted selection colors. Viewport
coordinates use physical pixels from the upper left, with exclusive right
and bottom edges. The native record retains all seven factions, their
individual treasuries, every unit and base, the selected actor, queue size
and the unchanged design. The annual turn steps retain genuine concurrent
opponent activity. Before confirming the quote and away-year requests, moving
focus leaves the native world and treasury unchanged. After funding, the
observer parks the pointer at (26, 32) so the native Hurry tooltip clears
from the paid-city controls.

Two fresh originals matched at all 13 new checkpoints, producing 158 indexed
viewport rectangles and 220 native map-tile points. These counts exclude the
14 reverified prefix checkpoints. Raw Wine artifacts, frames and per-pose
artwork remain private. This case covers an adjacent-tile
exposure during one year transition. Remaining follow-ups include damage at
later thresholds, return and repair, combat, and audio timing.

Use the [original capture dependencies](../state_trace/ai-opening-contract.md#capture)
and shared original Wine bootstrap lock when recording.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/design-workshop-copter-sortie.json \
  --command 'python3 tools/behavior-tests/ui/workshop_copter_sortie_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-copter-sortie' \
  --output /tmp/smac-copter-sortie.json --timeout 600 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_workshop_copter_sortie.py'
```
