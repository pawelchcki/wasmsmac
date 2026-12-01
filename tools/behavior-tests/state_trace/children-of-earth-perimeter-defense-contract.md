# Original TRACE650 Children of Earth and Perimeter Defense

[Case](cases/children-of-earth-perimeter-defense.json) · [Observation](observations/smacx-gog-2.0-children-of-earth-perimeter-defense.json)

The original Alien Crossfire save is `TRACE650.SAV`, a 237092-byte
save at native turn 651, MY2751. Its SHA-256 is
`3633b7c17377b185496065d40092fc04666f1632b6933d35333c87133044746d`.
The recording binds the bytes to the sealed original Save receipt and
native world. The fresh sessions use Wine 11.20 at 1024×768. The pinned
campaign map and seed bootstrap the original Load UI in each session.
Both original sessions then load the unmodified save.

## Activating the original Colony Pod

The restored world has nine Gaian units on tile (0,38), no Gaian city
and no active unit. The fresh camera targets (6,32). Its top-left tile
(35,19), pixel origin (0,0), and half-tile pitch (48,24) give the
verified map hit (240,456) in the cylindrical world. The uninterrupted
source at the same native checkpoint targets (0,38) with that same
painted origin and pitch.

The original A key followed by that hit opens **Select Unit to
Activate**. The case measures the nine visible rows, first icon focus,
OK and Cancel. It clicks the first Colony Pod row and uses the original
OK. The resulting original active unit is the owner-1 Colony Pod in
native slot 133 on tile (0,38). The original B key opens naming with
**Children of Earth** selected. Confirming that name creates the city
in slot 45 with population 5, three workers, two Doctors, project 65
(Recon Rover), and installed facility IDs 1, 3, 6 and 7. The roster then
contains two Colony Pods, one Formers and five Recon Rovers. The
original compacts its unit slots as the founding Pod is consumed.

## Paying for the project and observing installation

In the original Choose Production picker, the visible Perimeter
Defense card is index 11 and native facility ID 4. Its frame measures
`[311,285,443,390]` and its selected outline `[312,286,442,389]`. The
recorder confirms the selected card, reads native project −4, and
opens Hurry. Never Mind is initially selected. The recorder measures
the original full-payment row and the partial option. It selects full
payment and checks the painted 160-credit quote, the live balance of
365, zero minerals, and the still-uninstalled facility before sending
the measured original OK. Native credits become 205 and minerals
become 40 in MY2751.

The next ordinary Turn Complete produces the original Operations
Director completion notice at native 652, MY2752. Facility 4 is
already installed at the notice, while project −4 and 2 minerals remain
on the live queue record. The original Zoom to Base Control row and
OK bring up the city, where the installed **Perimeter Defense** glyph
measures `[720,154,822,163]`. The live project becomes Stockpile Energy
(−69), with 2 minerals and 4 nutrients. After returning to the map and
submitting one more ordinary turn, the facility remains installed at
settled MY2753. The trace ends with that map.

## Evidence scope

The public observation records the acted-on viewport controls and
related text, selected cards, the city and actors in native map
coordinates, and all seven faction slots. Both fresh original runs
match at all 20 checkpoints, including the complete private worlds
and all seven treasuries. The location index yields 220 native tile
points, 20 camera origins and 238 viewport rectangles. The facility's
combat effect remains a separate question.

```sh
python3 tools/behavior-tests/original_locations.py --match children-of-earth-perimeter-defense --kind all
```
