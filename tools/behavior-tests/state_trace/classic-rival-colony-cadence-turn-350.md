# Original Classic continuation through turn 350

The same original Classic process continues after the [verified turn-340 save](classic-rival-colony-cadence-turn-340.md). This slice records 11 settled maps, 49 physical 1024×768 checkpoints and 47 actual inputs. The settled snapshots account for every sampled actor and city for all seven factions and the neutral roster.

## Reversible original citizen assignment

The observer reads Gaia’s Landing at MY2441 before the first ordinary advance. The native map baseline has worked-tile mask 16477, zero specialists, nutrients 11 with surplus +1, and minerals 5 with surplus 0. Opening actual Base Control at `[528,264]` changes the measured native mask to 82005 while the citizen count, specialist count and verified yields remain the same.

The fifth worker portrait opens the actual Select a Job for This Citizen dialog at `[479,652]`. The measured list offers Worker, Technician (+3 Econ), Doctor (+2 Psych) and Librarian (+3 Labs). Clicking Technician `[212,361,809,381]` changes focus while the native allocation stays exact. Original Cancel `[514,441,809,461]` returns to the unchanged city. The same choice is reopened, focused, and confirmed with actual OK `[213,441,508,461]`.

| Original state | Worked-tile mask | Specialists | Native nutrients and surplus | Native minerals and surplus | Painted economy allocation |
| --- | ---: | ---: | --- | --- | --- |
| Opening map | 16477 | 0 | 11, +1 | 5, 0 | Outside the map view |
| Open city, Technician draft or Cancel return | 82005 | 0 | 11, +1 | 5, 0 | 2 |
| Technician committed | 16469 | 1 | 10, 0 | 4, −1 | 2 + 3 = 5 |
| Worker restored | 16477 | 0 | 11, +1 | 5, 0 | 2 |

The Technician occupies the fifth citizen portrait. The same original frame loses one painted yield marker and the native bit index 16 clears. The exact correspondence between that native bit and a world tile is outside this reader. The original signed mineral surplus reads −1 and the unchanged painted mineral consumption remains 5. Original Worker focus followed by OK restores the opening-map allocation before any advance, including the complete sampled allocation table across all cities.

The original city closes and Move Cursor to Here restores the original map camera at `(67,59)`. The visible HUD changes to the Rover Formers readback. All 34 entering save files, all sampled actor and city records, and the focal city and two field tile rows match their earlier samples. The test issues no unit or production orders.

## Ordinary continuation and original save

Every subsequent strict turn through MY2451 keeps the original population 5, project 68, 19 minerals, worked-tile mask 16477, zero specialists, and the restored native yields. The older Rover still carries order 4 at `(67,59)` with road set and farm clear. The newer Rover still carries order 7 at `(68,58)` with solar clear. Both retain owner 1, design 68 and home 0.

The original Chief Planetologist reports that Hercules has receded from perihelion on the advance to MY2450. The genuine sole OK `[182,422,840,442]` is measured separately from the native settled map. The trace measures the notice and later settlement. Native life effects were outside the verified reader.

At painted MY2451, the original confirms `RIVALGLN.SAV` through OK `[364,502,510,522]`. The protected file is 303,472 bytes with SHA-256 `5f052258bccf812eb8a51f6b5336f240a99af1c138eed0f0b6078488e401f1e3`. All 34 entering saves remain byte-identical. The measured native state is invariant during Save.

[Original observation](original-campaign-observations/classic-rival-colony-cadence-continue-turn-350.json) · [Asset-free verifier](../test_classic_rival_colony_turn_350_reference.py)
