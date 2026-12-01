# Brother Lal’s original Council election

Brother Lal convened the Planetary Council during an ordinary original MY2274 turn. The Protocol Director named Elect Planetary Governor as the agenda. The campaign had seven stock factions and a single human Gaian seat at Citizen. It was using the declared seed-one farm-resource map, with contacts and population accumulated through play. The six [normalized stages](lal-organic-council-observations/citizen-gaian-lal-governor.json) begin with the original notice and end on the MY2275 map after acknowledgement.

The seven native vote weights in faction-slot order were `14, 7, 7, 4, 7, 7, 18`. The opening ballot displayed Deirdre 7 and Lal 25. On the original eligible-candidate picker the human selected Deirdre from Abstain, Deirdre and Lal. Deirdre’s painted row occupies `[183, 432, 838, 452]`, and the picker’s OK control occupies `[184, 490, 508, 510]`. The native first vote changed from 0 to 1, adding the Gaian seat’s 14 to Deirdre’s tally. The other six native vote entries and all weights stayed fixed. The final visible tally was Deirdre 21 and Lal 25. The `LAL ELECTED` glyphs occupy `[454, 519, 573, 534]`. The native Governor changed from −1 to Lal’s slot 7 before the result was acknowledged.

All seven native factions, all eight cities and the complete native actor array remained equal through the five MY2274 stages. The record carries each stage’s positions, queues, design registry and directed relationships. The Governor remained slot 7 on the true MY2275 return and at a separate original MY2291 readback with the Council window closed. Those reads establish the result and its persistence at the observed boundaries. The record contains one organic election.

Viewport bounds are half-open in 1024 × 768 client pixels with a top-left origin. Native world coordinates use staggered map tiles. Each captured stage binds the native checkpoint and viewport hashes to its original reading. The prior genuine campaign Save Game `TRACE170.SAV` binds the route to MY2271. Original images, saves and live runtime files stay in owner-only storage.

Run the asset-free validation from the repository root.

```bash
python3 tools/behavior-tests/state_trace/lal_organic_council_record.py validate tools/behavior-tests/state_trace/lal-organic-council-observations/citizen-gaian-lal-governor.json
python3 -m unittest discover -s tools/behavior-tests -p test_lal_organic_council_record.py
```

`lal_organic_council_record.py extract OWNER_ONLY_SOURCE OUTPUT` regenerates the record against the private actual captures and checked original save.

## Looking up locations

The campaign catalogue indexes the actual seven-faction units and bases,
Council seats, vote choices, selected candidate, and painted result. The
later native Council window keeps its hidden flags and Governor readback.

```bash
python3 tools/behavior-tests/original_locations.py --campaigns --case citizen-gaian-lal-governor --checkpoint election-result --kind all
python3 tools/behavior-tests/original_locations.py --campaigns --case citizen-gaian-lal-governor --checkpoint governor-retained --match council-window
```
