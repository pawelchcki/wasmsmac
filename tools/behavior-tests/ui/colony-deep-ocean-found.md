# Original Sea Colony Pod founding in deep ocean

This Gaian Citizen seed-1 case uses the pinned GOG Alien Crossfire original
with all seven factions. It uses the original [armored Sea Colony coastal
route](design-workshop-sea-colony.md) and changes only the private map’s
contour byte for (23,67) from 50 to 36 before loading. The recorder retains
both source digests and verifies the native contour throughout the route.
The other declared starting inputs stay the same as the earlier route.

The original Workshop registers the Synthmetal Foil Sea Colony Pod in
design slot 68. The original Scenario Editor places it at Gaia’s Landing
(19,67). With the editor deactivated, Tab selects actor 7, home city 0.
The first east move reaches (21,67) with three movement units spent. The
original `B` displays the adjacent-city refusal there. The second east
move reaches (23,67) with six movement units spent. The original HUD reads
`OCEAN` and `DEPTH: 1162M` with glyph bounds `[147,625,181,634]` and
`[147,639,223,650]`. The native camera projects the actor to `[720,312]`
in the 1024 × 768 viewport.

At (23,67), `B` opens the original naming dialog with Garden of the Deep
selected. Cancel at `[629,345]` preserves the pod, site, and seven-city
world. `B` reopens the same measured dialog. OK at `[385,345]` consumes
the pod and creates Gaian city slot 7 at (23,67). That tile keeps contour
36 and changes from vehicle-present to base-present. The city has one
citizen and one worker, zero stored nutrients, ten stored minerals, and
Synthmetal Garrison as its current project. Its installed facility register
contains Pressure Dome (26), also painted in the original city screen at
`[720,126,806,135]`. The complete terrain comparison records 28 tile
owners changing from raw unclaimed slot −1 to Gaian slot 1 at
confirmation. The site’s raw item field changes from 1048578 to 1052673.
The confirmed terrain records remain identical on the final map. The
route includes the original Monument, founding
notice, city screen, and return to the map. All seven faction slots and the
other cities and actors are guarded throughout. The original map shows
the new city label at `[668,331,773,342]` after returning.

The [case](cases/colony-deep-ocean-found.json) records two fresh matching
original sessions. It archives the full original projected terrain at
five stages and all seven native faction, queue, and actor records at
each of the thirteen retained stages. Map tiles and measured viewport
pixels use different coordinate spaces. This case establishes one lawful
deep-ocean founding and its exact observed cancellation and installation
sequence. Other water depths, joining an existing ocean city, and
faction-specific restrictions remain open. Original game files, raw
frames, Wine state, and private transport receipts stay owner-only.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/colony-deep-ocean-found.json \
  --command 'python3 tools/behavior-tests/ui/colony_deep_ocean_found_original.py --assets /path/to/game --wine /path/to/wine --artifacts /private/raw' \
  --output /private/colony-deep-ocean-found.json --repeat 2 --jobs 1 --timeout 600
python3 -B -m unittest discover -s tools/behavior-tests -p test_colony_deep_ocean_found_reference.py
```
