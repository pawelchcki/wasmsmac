# Original Hive production in the capital and newly founded city

The pinned original GOG Alien Crossfire repeats the original coastal-ridge Hive founding case. The accepted initial map and Hive opening Pod are the only declared scenario changes. The four founding checkpoints, map, faction source and executable match the frozen archive. Two more ordinary Hold and Turn Complete rounds follow the original founding. [Frozen founding route](ai-rival-founding.md)

| Original native phase | Proletarian Knot [8,68], base slot 7 | The Hive [4,68], base slot 1 |
| --- | --- | --- |
| MY2104 production | Scout Patrol (2) compares 11 minerals with 9 required, debits to 2, and allocates Scout slot 7 with home 7. The same city queues Colony Pod. | Colony Pod (0) compares 9 minerals with 27 required. After the new city's build, the capital reaches size 2 and selects Scout Patrol with 9 minerals. |
| MY2105 production | Colony Pod (0) compares 3 minerals with 27 required and remains current. | Scout Patrol (2) compares 10 minerals with 9 required, debits to 1, and allocates Scout slot 8 with home 1. The same city queues Colony Pod. |

The two original Scout allocators return distinct native slots at their own producing cities. Each first action changes order 24 to 2, returns 1, and spends three movement thirds at its own birth tile. Proletarian Knot's Scout also returns at that tile in its second observed action. No matching coordinate write occurs in those three paired calls. Proletarian Knot stays at population 1, accumulates 7 then 14 nutrients, and gains the native vehicle presence flag on the already occupied base tile. The tile has native visibility mask 4 throughout. The selector's scoring and further Colony Pod eligibility remain open.

The fresh original repeats match 50 native events and three full settled worlds. Each retains all seven factions, eight bases, every actor's place and home, original treasuries and relationships, and a recoverable 1,600-tile native location census. That census retains climate, regions, visibility, territory, occupancy, items and landmarks, alongside the native coordinates. Both producing city tile records also retain the original contour. In the first private pair, 35 background contour bytes varied across launches while each run kept all its contours stable across the three checkpoints. The recorder guards that within-run stability and preserves complete background contours in the private output. Four Gaian map labels use measured 1024×768 top-left pixel bounds. Painted Hive locations remain unobserved. Raw original materials stay private.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-new-hive-city.json \
  --command "python tools/behavior-tests/state_trace/ai_new_hive_city_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-new-hive-city.json \
  --repeat 2 --jobs 2 --timeout 600
```
