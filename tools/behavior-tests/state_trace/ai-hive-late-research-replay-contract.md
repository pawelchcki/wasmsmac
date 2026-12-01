# Hive research after original TRACE750 reload

Two fresh replays of the pinned GOG Alien Crossfire original under Wine 11.20 load the same 234,588-byte TRACE750.SAV through the original 1024×768 selector. The [fixture](cases/ai-hive-late-research-replay.json) binds the save, campaign session and uninterrupted comparison checkpoints by SHA-256. The [observation](observations/smacx-gog-2.0-ai-hive-late-research-replay.json) matches at 14 checkpoints from Load through settled MY2861.

## Native research interval

The Hive retains research target 88, Transcendent Thought, and the same 86 owned technology IDs, including 88, at all sampled checkpoints in both original routes. The stored accumulation rises and falls during the interval.

| Settled original year | Native turn | Fresh Hive accumulated | Uninterrupted Hive accumulated |
| --- | ---: | ---: | ---: |
| 2851 | 751 | 1332 | 1332 |
| 2852 | 752 | 631 | 631 |
| 2853 | 753 | 1579 | 1579 |
| 2854 | 754 | 853 | 855 |
| 2855 | 755 | 131 | 110 |
| 2856 | 756 | 1071 | 1041 |
| 2857 | 757 | 351 | 298 |
| 2858 | 758 | 1690 | 1690 |
| 2859 | 759 | 909 | 902 |
| 2860 | 760 | 160 | 146 |
| 2861 | 761 | 1138 | 1120 |

All seven faction research targets, accumulation values and ownership IDs are read directly for each checkpoint. The five inactive faction slots retain the same research records. The fresh Gaians gain only ID 78, Progenitor Psych, among the sampled ownership lists. The pending notice and chooser show target −1 and accumulated 110. After choosing Organic Superlubricant, the first usable map has target 68 and accumulated 0. Settled MY2861 has target 68 and accumulated 18. The primary shows the same Gaian ownership and choice.

## Original controls and spatial readback

The initial selected unit is Gaian Recon Speeder slot 91 at (4,38), with home slot 45 and order 0. The genuine `h` input sets order 2. Ten ordinary Turn Complete clicks at (890,584), inside the measured label [839,579,957,589], reach the final checkpoint. The original breakthrough title appears at [382,136,642,175], and the OK control at [252,649,772,669] receives (512,658). The distinct Select Research Goal chooser displays the Organic Superlubricant card at [791,206,970,587]. The actual card click is (879,278). Rectangles use top-left viewport pixels.

The 46 cities, project location registry and installed Headquarters are read for all selected checkpoints. The two Headquarters remain The Hive, native city slot 0 at (1,3), and Children of Earth, native city slot 44 at (0,38). The Supercollider remains attached to Hive Proletarian Knot, native city slot 8 at (31,1), at registry index 12. All 64 values agree at the three comparable direct registry samples. The fresh camera remains at (4,38). At settled MY2861, the fresh runs have 107 playable-faction actors, including 9 Gaian and 98 Hive. The uninterrupted run has 105, including 9 Gaian and 96 Hive.

Private actual frames and full native snapshots preserve every city, actor and terrain location, including the neutral roster, and the comparison to the uninterrupted world at each point. The full native worlds match across the two fresh runs at 12 of the 14 checkpoints. At MY2860, one world has two additional neutral actors at (39,53), and three Hive damage values differ. At MY2861, both have one neutral actor, some damage values differ, and Hive actor slot 90 is at (10,6) in one world and (11,7) in the other. The private evidence also retains the differing tile fields. The repeated public scope counts playable factions and records the measured headquarters and project locations. The public evidence records all seven research records and treasuries, the HQ and installed project tile locations, camera, unit counts and measured UI geometry. The sample resolves changes in stored accumulation and ownership at its boundaries. Any intermediary research completion count and the AI's research selection reasons remain unobserved by this case.
