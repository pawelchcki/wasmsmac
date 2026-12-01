# Original Hive Trained Tachyon design and Drone Mound project

Two fresh original Alien Crossfire processes load unchanged `TRACE500.SAV` at native turn 501, MY2601, and advance eight ordinary original rounds. The save already contains Hive design 140, Tachyon Rover, and The Drone Mound at (23, 5), city slot 26. The original city starts with Recycling Tanks, native project −3, and two stored minerals. No Hive unit uses design 140 in the observed interval.

On MY2603, the human Gaians receive the Optical Computers award. The original announcement and OK are measured. The original then offers four directed-research cards. A click on the measured Advanced Military Algorithms card sets Gaian target 17. The native award and chooser both show technology 72 owned with a cleared target and 120 accumulated labs. The settled Gaian choice reads target 17 and one lab.

On MY2609, the original Hive first owns Intellectual Integrity, native technology 37. The installed stock rules name that technology as the requirement for High Morale, whose stock naming prefix is Trained. The original keeps design slot 140, chassis 1, weapon 7, armor 0, and reactor 1. Its name becomes Trained Tachyon Speeder. Native ability bits change from 0 to 16,384, stored cost from 9 to 11, and obsolete mask from 4 to 0. The Drone Mound changes from Recycling Tanks and 16 stored minerals to project 140 and 18 stored minerals. Its waiting queue stays empty. The recording establishes these settled changes in the same year. Internal ordering, AI selection criteria, and eventual production remain open.

| Settled original year | Fresh Hive target / labs | Uninterrupted Hive target / labs |
| --- | --- | --- |
| MY2608 | Intellectual Integrity, 530 | Intellectual Integrity, 528 |
| MY2609 | Centauri Empathy, 17 | Photon/Wave Mechanics, 14 |

The design and city project are the same in both observed routes. The separate research branches and wider native differences are preserved. Each settled world and both human decision windows retain all seven factions and actor positions. The original Load summary, Gaian HUD, award text and actual chooser cards have top-left 1024×768 viewport rectangles. The Drone Mound is outside the monitored Gaian view. Saves, original game files, screenshots and unprojected native tables remain private.

## Re-record

Use the pinned original, Wine and Windows Python runtime and the owner-only save and receipts named in the case.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-hive-trained-tachyon.json \
  --command "python3 tools/behavior-tests/state_trace/ai_hive_trained_tachyon_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_TACHYON_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output $SMAC_PRIVATE_ARCHIVE --repeat 2 --jobs 1 --timeout 600
```
