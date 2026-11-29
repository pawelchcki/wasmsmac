# Original Alien Crossfire compact citizen chooser

Two fresh original sessions open Gaia's Landing at 800×600 on the seeded
arid map. The first city has one Doctor, no workers, nine stored minerals and
Formers in production. Clicking the measured inhabitant portrait opens the
original citizen chooser and highlights Doctor. The displayed Doctor bonus
is +2 Psych.

| Control | Painted bounds |
| --- | --- |
| Chooser exterior | [181, 214, 618, 385] |
| Inset | [188, 221, 611, 380] |
| Worker | [200, 300, 597, 319] |
| Doctor | [200, 322, 597, 341] |
| OK | [201, 350, 397, 370] |
| Cancel | [401, 350, 597, 370] |

Up moves the painted focus to Worker. Cancel closes the modal and the next
opening highlights Doctor. Clicking Worker produces the same selected row.
A subsequent OK closes the chooser and the city still has its Doctor.
The same result follows Up and Return after switching off the Governor.
The raw Governor byte changes from 0xC0 to 0x40. The city keeps one
Doctor, no workers, the same worked-tile mask, nine minerals and the
same empty waiting queue. Every observed base, unit and faction remains
in its recorded state throughout. Returning to the map with the Governor
turned off places the (FORMERS) caption at [407, 249, 460, 258].

Coordinates are half-open viewport pixels. The trace keeps the visible
title, control faces and glyphs, the two explanatory line bounds with
paint fingerprints, native modal state, and city layout. This is the
seeded size-one arid fixture. Workers on suitable tiles, larger populations
and different technology unlocks have separate coverage. Raw originals
stay private.

[Case](cases/crossfire-city-citizen.json) ·
[Original observations](observations/smacx-gog-2.0-crossfire-city-citizen.json) ·
[Original larger citizen chooser](first-city-locations.md)

## Re-record

Use the original assets, Wine and Windows Python helper from the
[original compact city capture](crossfire-city-viewport.md).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-city-citizen.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_city_citizen_original.py --assets /path/to/original --wine /path/to/wine --artifacts /tmp/smac-compact-city-citizen-raw' \
  --output /tmp/smac-compact-city-citizen.json --repeat 2 --jobs 1 --timeout 600
python3 -m unittest discover -s tools/behavior-tests -p 'test_crossfire_city_citizen.py'
```
