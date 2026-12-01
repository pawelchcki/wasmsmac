# Original Gaian Laser Penetrator and first sortie

This 15-stage excerpt comes from one consecutive original Alien Crossfire Citizen campaign. It uses the seven-faction Gaian farm-map session, the original recorder and executable fingerprints from the campaign, and the original turn-420 Save Game at native turn 421 (MY2521). The asset-free observation includes complete faction slots, cities, queues, unit design registries, actor slots and staggered tile coordinates at each stage. The whole terrain grid is represented by its source digest. The painted rectangles use half-open top-left coordinates in the original 1024 × 768 viewport. All source frames, game files, play logs and saves are held in owner-only storage.

The original Workshop began with empty design slot 66 and a generic Infantry/Hand Weapons draft. With Doctrine: Air Power already owned, the campaign selected Needlejet `[243, 266, 348, 357]` and Laser `[351, 172, 456, 263]`. The original Apply button stored the Laser Penetrator with native chassis 5, weapon 1, no armor, Fission reactor 1 and zero special abilities. Its initial prototype flag was clear. All other designs and settled world fields were unchanged when Apply returned.

Gaia’s Landing at native city slot 0, tile `[19, 67]`, had project 127 and zero stored minerals. The original catalogue offered the design in index 1. Selecting its painted card `[311, 69, 443, 174]` moved the focus to that card. Original OK set project 66. The original Hurry offer displayed 88 energy and a reserve of 426. Confirming it yielded 338 native energy and 16 stored minerals, with the original project retained for the next turn. No Laser Penetrator actor existed at that point.

One ordinary turn advanced the original to native 422/MY2522. The original announcement says Gaian engineers built their first air unit and mentions the Spartan atmospheric corps in MY2473. The actual Back and Close controls both occupy `[824, 747, 1024, 768]`, with distinct painted labels. The new Gaian design was now prototyped, and actor 55 was at Gaia’s Landing. Closing the gallery returned to the original map with that same native slot selected.

| Stage | Native tile | Spent movement | Displayed moves | Displayed fuel |
| --- | --- | --- | --- | --- |
| First map selection | `[19, 67]` | 0 | 10 | 20/20 |
| Keypad Right | `[21, 67]` | 3 | 9 | 19/20 |
| Keypad Left | `[19, 67]` | 6 | 8 | 18/20 |

The three map stages identify Gaia’s Landing as the home through the original painted unit HUD at `[15, 684, 96, 695]`, alongside the matching native city slot and tile. Fuel glyphs occupy `[45, 712, 75, 721]`. The return-fuel digit 8 was checked by matching its pixels to the independently read original Moves 8 glyph. A separate live MY2531 read observed one Gaian Laser Penetrator in slot 47 at `[19, 67]` with native home 0. Unit list compaction occurred between these dates, and the later read alone leaves actor continuity unresolved. Raw native fuel and exact earlier home bytes were outside this capture. The single original playthrough gives one observed route and does not establish repeatability or candidate agreement.

```sh
python3 tools/behavior-tests/state_trace/workshop_air_campaign_record.py validate tools/behavior-tests/state_trace/workshop-air-campaign-observations/citizen-gaian-first-air-sortie.json
PYTHONPATH=tools/behavior-tests python3 -m unittest discover -s tools/behavior-tests -p test_workshop_air_campaign_record.py
```
