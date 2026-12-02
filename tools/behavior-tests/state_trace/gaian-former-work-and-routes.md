# Original Gaian Former terrain work and destination orders

[Work cases](cases/gaian-former-aquifer-and-mine.json) ·
[Work observations](observations/smacx-gog-2.0-gaian-former-aquifer-and-mine.json) ·
[Destination cases](cases/gaian-former-construction-to.json) ·
[Destination observations](observations/smacx-gog-2.0-gaian-former-construction-to.json)

Each original GOG Alien Crossfire branch starts on a seeded 40×80 arid
map with all seven factions. The original Scenario Editor places one stock
Gaian Former at Gaia's Landing `[19,67]`. The editor closes before the
Former moves to `[20,68]` using the keypad. An ordinary Hold gives the
initial Scout its order. The worker starts the measured command fresh in
MY2102. Private starting-tech grants expose Aquifer and Tube To in their
respective branches. Installed work rates and the other faction sources
stay fixed.

Every checkpoint records the original world roster, all player energy
reserves, camera, selected unit, native order and work, and the complete
map census hash. The two stationary work branches also preserve every
changed contour, climate byte, or terrain item word. Destination
controls use the native map camera and represent the projected selectable
tile. The receipt links the click to that tile and the order to the
worker's first native waypoint. Physical coordinates use a top-left
origin with exclusive right and bottom bounds at 1024×768.

Drill to Aquifer starts original native order 19 with two work units. The
worker stays at `[20,68]` through the Biogenetics and Progenitor Psych
discoveries. Work continues on the same turn after the original research
controls close. MY2119 clears the order and paints `FLAT & MOIST` and
`RIVER` at the work site. At that boundary the original adds the River flag
to 59 tiles and changes 124 climate bytes in the fixture, with no contour change.

Farm + Mine + Road starts Farm work at two units on assignment. Farm
completes in MY2105. The same worker starts Mine in MY2106 and reaches 12
work before the MY2112 Biogenetics interruption. Work resumes on the same
year after the original research and Monument acknowledgments. Mine completes
in MY2113 and Road in MY2114 at the same `[20,68]` site.

Construct Road To opens destination targeting from the original Terraform
row. The target `[22,68]` projects to `[672,336]`, and the input writes that
native waypoint. The Former builds the source road that year, moves to the
destination in MY2103, builds the destination road in MY2104, and clears the
order in MY2105. The two adjacent diagonal tiles keep their original road
flags.

Construct Tube To uses the same destination and also starts on two bare
tiles. It builds the source road immediately, adds its Mag Tube in MY2105,
moves to the destination in MY2106, and builds the destination road and
Mag Tube in MY2107 and MY2110. The destination order clears in MY2111.
The original keeps the last waypoint after the order clears.

Use the [original capture dependencies](ai-opening-contract.md#capture)
and shared Wine bootstrap lock for independent recordings. One worker
process per original is sufficient.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/gaian-former-aquifer-and-mine.json \
  --command 'python3 tools/behavior-tests/state_trace/gaian_former_aquifer_and_mine_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-former-work' \
  --output /tmp/smac-former-work.json --timeout 600 --jobs 2 --repeat 2
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/gaian-former-construction-to.json \
  --command 'python3 tools/behavior-tests/state_trace/gaian_former_construction_to_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-former-route' \
  --output /tmp/smac-former-route.json --timeout 600 --jobs 2 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_gaian_former_work_and_routes_reference.py'
```
