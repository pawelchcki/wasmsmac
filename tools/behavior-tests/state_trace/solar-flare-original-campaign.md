# Original Alien Crossfire campaign Solar Flares

This observation follows one ordinary post-retirement continuation on the pinned original Alien Crossfire executable. The MY2661 Save Game precedes five preserved stages from MY2665 to MY2668. The original Chief Planetologist announces Solar Flares in MY2666, says that all bases produce triple energy next turn, and returns to the map after an ordinary click inside the measured OK button.

Each stage retains all seven native faction slots, the cities and queues, unit design registry, directed relationships, every city and unit location, and the full terrain projection's hash. Actor coordinates identify original native map tiles. Painted glyph and button rectangles use half-open XYXY coordinates from the top-left of the 1024×768 viewport. Source hashes tie each observation to a private original checkpoint, frame, and the applicable paint and native intake measurement receipts. Original images, saves, and raw capture data stay private.

The stored flare word read `1` at the notice, `2` on the next settled map, and `0` on the following map. At the same three points, the stored energy intake of Gaia’s Landing `[19, 67]` read `5, 15, 5` and Garden of Paradise `[13, 67]` read `1, 3, 1`. All 34 Hive city intakes individually stayed constant on the first following map and were exactly three times the announcement values on the second, a total of `98, 98, 294`. The six Peacekeeper cities reported totals of `104, 104, 323`; just one city value on the second following map equaled three times its announcement value. All 42 city owner and tile pairs matched across those three raw reads. The record includes native treasuries alongside stored intake and keeps the actual treasury changes separate from the announced multiplier. It makes no claim about individual yield calculations or an independently repeated campaign.

```sh
python3 tools/behavior-tests/state_trace/solar_flare_campaign_record.py validate tools/behavior-tests/state_trace/solar-flare-campaign-observations/citizen-gaian-my2666.json
python3 -m unittest discover -s tools/behavior-tests -p test_solar_flare_campaign_record.py
```
