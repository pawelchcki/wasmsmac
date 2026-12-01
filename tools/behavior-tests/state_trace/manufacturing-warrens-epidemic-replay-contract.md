# Manufacturing Warrens epidemic after original TRACE760 reload

Two fresh replays of the pinned GOG Alien Crossfire original under Wine 11.20 load the same 235,316-byte TRACE760.SAV through the original 1024×768 selector. The [fixture](cases/manufacturing-warrens-epidemic-replay.json) binds the save, campaign session, uninterrupted city snapshots and direct notice receipt by SHA-256. The [observation](observations/smacx-gog-2.0-manufacturing-warrens-epidemic-replay.json) records 13 matching checkpoints from original Load at MY2861 to settled MY2871.

## Original notice and city census

The original Operations Director notice appears at native turn 770 after a real Turn Complete from MY2869. The original camera moves from (4,38) to Manufacturing Warrens at (29,13). The notice names the origin and reports a radius of 3 squares, an exception for advanced medical facilities, and a radius based on half the base population.

| Element | Original 1024×768 bounds |
| --- | --- |
| Operations Director title | [428,266,592,276] |
| Manufacturing Warrens notice text | [389,293,837,308] |
| Three-square radius text | [388,313,810,328] |
| Facility exception text | [389,333,833,348] |
| Population and radius text | [389,353,717,368] |
| OK | [182,422,840,442] |

The actual acknowledgment is (511,432). Bounds use top-left viewport pixels. Before the notice, the origin has population 6. The native reading already shows 3 while the modal is open. It stays at 3 on the first sampled map, settled MY2870, and settled MY2871. Direct facility bits for the origin show IDs 4 and 6 on the modal sample.

All 46 named city sites keep their native slot, owner and tile through the full replay. Six city populations differ between settled MY2869 and the open notice.

| Hive city | Tile | Before | At notice |
| --- | --- | ---: | ---: |
| Fort Superiority | (24,28) | 8 | 7 |
| Social Engineering Den | (29,9) | 6 | 3 |
| Manufacturing Warrens | (29,13) | 6 | 3 |
| Paradise Swarming | (4,10) | 6 | 7 |
| Great Clustering | (33,13) | 7 | 3 |
| Plex Anthill | (25,13) | 7 | 4 |

The population observations cover an ordinary turn boundary with a notice. The displayed radius and facility rule describe the original message. Individual causation and the game's distance calculation remain unobserved by this case.

## Comparison with the uninterrupted campaign

The uninterrupted and fresh city populations and all city sites match at settled MY2869 and the open notice. The modal facility readbacks agree at 45 of 46 sites. Hive Parade Ground, native city slot 15 at (32,28), has facility IDs 4 and 6 in the uninterrupted modal sample and only 4 in the fresh sample. Worker’s Nest at (0,20) has population 6 in the notice in every sampled route. The uninterrupted route remains at 6 through MY2871. Two fresh variants show 4 or 6 on the first and settled MY2870 maps, followed by 3 or 5 respectively at MY2871. Their MY2871 Hive treasury values are 710 and 755, and research accumulation values are 1917 and 1925 respectively.

The repeat-verified observation includes all 46 city locations throughout. It records all 46 populations through the notice and 45 on the three later checkpoints. The two varying Hive fields at MY2871 and Worker’s Nest's later population are preserved with their whole original states in the owner-only records. Those records retain every actor and terrain location, original screenshots, and all installed facility reads. The public observation also records the original camera and painted controls. Timing between consecutive samples remains outside the trace.
