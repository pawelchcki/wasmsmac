# Living Refinery completion and Hero’s Waypoint asteroid after original TRACE830 reload

The [fixture](cases/ai-hive-refinery-asteroid-replay.json) binds the 239,072-byte TRACE830.SAV, original campaign session, uninterrupted checkpoints and direct comparison receipts by SHA-256. Two fresh pinned GOG Alien Crossfire processes under Wine 11.20 use the original 1024×768 Load selector and reach native turn 831/MY2931. The native world on load matches the sealed source. The [observation](observations/smacx-gog-2.0-ai-hive-refinery-asteroid-replay.json) records twelve matching checkpoints through the first settled MY2940 map after nine ordinary Turn Complete actions.

| Original checkpoint | Native turn | Modal | Society Grid queue | Minerals | Registry entry 23 | Cities | Dust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| TRACE830 loaded | 831 | 0 | −93 | 170 | −1 | 45 | 0 |
| MY2932 | 832 | 0 | −93 | 260 | −1 | 45 | 0 |
| MY2933 | 833 | 0 | −93 | 281 | −1 | 45 | 0 |
| MY2934 | 834 | 0 | −93 | 211 | −1 | 45 | 0 |
| MY2935 | 835 | 0 | −93 | 224 | −1 | 45 | 0 |
| MY2936 | 836 | 0 | −93 | 269 | −1 | 45 | 0 |
| MY2937 | 837 | 0 | −93 | 360 | −1 | 45 | 0 |
| MY2938 | 838 | 0 | −93 | 267 | −1 | 45 | 0 |
| Living Refinery build notice | 838 | 1 | −93 | 0 | 30 | 45 | 0 |
| MY2939 | 839 | 0 | −25 | 0 | 30 | 45 | 0 |
| Hero’s Waypoint asteroid notice | 840 | 1 | −25 | 26 | 26 | 41 | 10 |
| MY2940 | 840 | 0 | −25 | 26 | 26 | 41 | 10 |

Society Grid remains Hive-owned at native tile (17,13). The Living Refinery name is read from the original project definition. Its queue ID is −93. The selected registry entry first points to Society Grid while the build notice is open. The city still occupies the same tile after its native slot changes from 30 to 26 during the later transition. Registry entries 12 and 15 also change from slot 8 to 7, both still identifying Proletarian Knot at (31,1). The complete Society Grid map row stays the same.

Each advance uses (890,584) inside the measured Turn Complete label [839,579,957,589]. The Operations Director title is at [428,212,592,222], the build message at [389,459,708,474], and original OK at [182,488,840,508], receiving (511,498). The Chief Planetologist title is at [430,266,590,276], the first asteroid text row at [389,293,830,308], and original OK at [182,422,840,442], receiving (511,432). Bounds use top-left viewport pixels. The camera target moves from (0,38) to (28,28) at the asteroid notice and stays there through settlement.

Four native Hive cities present immediately before the asteroid notice are absent at that notice and the settled map. Their map locations are Fort Superiority (24,28), Hero’s Waypoint (28,28), Defiance Freehold (28,32) and Parade Ground (32,28). The direct map comparison records 25 native contour changes. The raw dust word reaches 10 at the notice and holds through the last sample.

The uninterrupted game shows the same Living Refinery recipient one year later, while native turn 839 is still processing the transition toward MY2940. At its earlier settled MY2939 sample Society Grid was still building the project with 396 minerals. The uninterrupted build notice has 17 minerals. Its asteroid notice also appears at native turn 840. The same four city sites are absent, all 25 changed contour locations coincide, and the fresh and uninterrupted contour values differ at all 25. At the asteroid boundary the uninterrupted Society Grid queue is 131 with 17 minerals, and the fresh queue is −25 with 26. The uninterrupted and fresh worlds have different actor counts, positions and research values after the reload. These two source routes keep their own clocks and states.

The observation includes all seven factions’ research and treasuries, all city locations and population samples, 64 registry assignments, camera and the measured original controls. Owner-only records retain every actor, city queue, stored city intake, tile and native faction/diplomacy row and the original frames. The case measures the observed notices and their surrounding world states. Production decision logic, updates within each native interval, individual losses’ exact ordering and dust effects beyond first settlement remain open.
