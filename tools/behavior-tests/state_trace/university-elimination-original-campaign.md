# Original University elimination during the campaign

At the last settled MY2460 map, University has two native units and one city.
Buran Prospect is city slot 13 at `[17, 1]`, University owner 3, population
2, with two Doctors and project −6. The University actors are Missile Squad
slot 25 at `[31, 9]` and Scout Rover slot 36 on the city tile. The original
former University capital at `[12, 8]` already belongs to Spartans.

The ordinary original End Turn reaches a paused Security Chief announcement
while the native clock remains 360/MY2460. The measured announcement names
Spartans as the faction that eradicated University. Its title glyph is
`[454, 266, 569, 276]`. The two message lines and an actual OK control at
`[182, 422, 840, 442]` are retained. The pending native readback already
shows Buran Prospect's retained city slot and tile with Spartan owner 5,
population 1, one worker and project 322. Both University units are absent.
University's original participation slot remains with `alive=false`, the
same owned technologies and research target 17. Its research stock goes
206→209 at the observed boundary.

The measured original OK advances to native 361/MY2461 and restores the map.
Buran Prospect remains Spartan and University remains inactive. A Spartan
Chaos Squad is on `[17, 1]` at native slot 25 during the announcement and
slot 24 after it. Those slots describe observed positions, without proving
actor continuity or the identity of the city-taking actor. The seven
participant records remain and the stage actor counts are 49, 47 and 45.
The original turn does more work between observations, and individual combat
calls and the causes of unrelated actor changes remain unobserved.

Three complete all-player, actor, city, project, prototype and diplomacy
worlds remain separate. The record includes native staggered map-tile
coordinates, tile fields at both University sites, and half-open top-left
pixels for the actual original message and map HUD at 1024×768. The native
world/checkpoint, screenshot, journal input and actual T360 Save Game
fingerprints supply provenance. Source material remains owner-only.

```sh
python3 tools/behavior-tests/state_trace/university_elimination_campaign_record.py validate \
  tools/behavior-tests/state_trace/university-elimination-campaign-observations/citizen-gaian-university-elimination.json
python3 -m unittest discover -s tools/behavior-tests -p test_university_elimination_campaign_record.py -q
```
