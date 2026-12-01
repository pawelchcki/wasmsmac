# Garden of Paradise riot and Doctor assignment

Garden of Paradise grew from population six to seven in MY2252 during the original Alien Crossfire campaign. The Psych Chaplain reported drone riots and presented Zoom to Base Control and Proceed. The human opened Garden, cleared the city advisor, chose Doctor from the original four-job picker and confirmed with OK. Garden remained at population seven. Workers fell from seven to six, specialists rose from zero to one, the worked-tile mask changed from 255 to 127, and the painted Psych bonus rose from zero to two.

The first following map in MY2253 reported that the riot had ended. The message occupies `[293, 589, 575, 598]` in the 1024 × 768 client. Garden kept 27 minerals that year and reached 28 in MY2254. Its existing Recon Rover project reached 31 in MY2257. The MY2258 checkpoint contains a new Gaian Recon Rover in original actor slot 34 at Garden’s tile `[13, 67]`, with zero minerals left in the queue. The original MY2261 home readback identifies base slot 7, Garden of Paradise, as the unit’s home.

The [normalized record](garden-riot-campaign-observations/citizen-gaian-garden-doctor.json) preserves 13 primary stages, including the settled MY2251 source, actual notice, city, job and confirmation states, next two rounds, and the eventual birth and home readback. Each stage binds the original checkpoint and viewport hashes to all seven faction records, all native actor and city positions, production queues and prototype registries. Native positions use staggered map tiles. Viewport rectangles are half-open in top-left client pixels. The selected Doctor row is `[212, 383, 809, 403]`, and the confirmation button is `[213, 441, 508, 461]`. The measured primary MY2261 map camera targets `[19, 67]`.

A separate original process loaded the genuine MY2251 Save Game `TRACE150.SAV` and performed the same measured city and Doctor actions. The loaded settled world matched the primary source. The Garden city record matched through the next MY2253 map, where the original ended message had the same text and glyph bounds. The replay has three differing rival actor records at the start of the riot and five by the next turn. Its recorded MY2253 camera targets `[17, 63]`, with top-left tile `[6, 50]`, origin `[0, 0]` and 96 × 48 pixels per tile. The two actual upper-map images differ at 120,690 pixels. The record carries each replay world and the differing rival rows separately. The primary next-turn frame establishes the painted status message. The primary camera is measured at MY2261, and the earlier primary frame remains available by its digest.

The source is the pinned original executable with seven stock factions and a single human Gaian seat at Citizen. The campaign uses the declared seed-one 40 × 80 farm-resource map and ordinary original actions. The record binds the campaign source, actual Save Game digest and raw evidence hashes. The 13 stages and the continuation establish a bounded observed city behavior with preserved whole-world variation.

Run the asset-free checks from the repository root.

```bash
python3 tools/behavior-tests/state_trace/garden_riot_campaign_record.py validate tools/behavior-tests/state_trace/garden-riot-campaign-observations/citizen-gaian-garden-doctor.json
python3 -m unittest discover -s tools/behavior-tests -p test_garden_riot_campaign_record.py
```

`garden_riot_campaign_record.py extract OWNER_ONLY_SOURCE OUTPUT` regenerates the same normalized result from the private original captures and checked source Save Game. Original assets, raw frames and Save Game bytes are retained in private storage.

## Looking up locations

The campaign catalogue indexes both observation branches, native actors and
cities, measured original widgets, and the camera observations. Hidden
native widgets retain their measured rectangles and visibility flags.

```bash
python3 tools/behavior-tests/original_locations.py --campaigns --case citizen-gaian-garden-doctor --checkpoint riots-ended --kind all
python3 tools/behavior-tests/original_locations.py --campaigns --case citizen-gaian-garden-doctor --checkpoint riots-ended --match fresh-save-replay --kind point
```
