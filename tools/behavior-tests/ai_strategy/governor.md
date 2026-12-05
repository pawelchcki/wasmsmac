# Governor worker assignment and specialist selection

The 1,620 worker cases run the complete original `base_yield` call at `0x004E80B0` for one current base. It scans the base radius, computes resource yields and writes the citizen assignments. The 1,640 specialist cases separately call `best_specialist` at `0x004E4020` and record its selected slot.

## Worker assignment

Base 0 is at (12, 8) on a flat 24 × 16 staggered map. All tiles are visible. Only the center starts worked. The faction has one base, no vehicles, no installed facilities, no completed projects, and no active planetary governor. Standard synthetic base, bonus, forest, sea, monolith and borehole resource rows are fixed in the world fixture. Resource caps are lifted. The fixtures vary food consumption, support minerals and satellite income directly, without running earlier phases of upkeep. [World fixture](world.py)

| Input | Meaning |
| --- | --- |
| `faction`, `population` | Owner slot 1–7 and base population in citizens. |
| `mode` | `computer` uses computer ownership with neutral faction priorities. Explore, Discover, Build and Conquer use a human owner with the governor and citizen management enabled and the named priority set. `all` enables the four priorities together. |
| `background`, `tiles` | Uniform background and four overrides in east, south, west, north order at (14, 8), (12, 10), (10, 8), (12, 6). The center is a moist land base. The terrain names encode altitude, rainfall, rockiness and improvement bits. |
| `food_per_citizen`, `support` | Nutrients required per citizen and the support-mineral cost supplied to worker assignment. |
| `satellites` | Three faction asset counts in nutrient, mineral, energy order. The original applies their effects to the current base. |
| `project`, `doctors` | The current queue head is design 0 or project −71. Up to three existing specialists begin in slot 0 with +2 psych each. |

`worked_mask` is the final 21-bit selection. `worked_tiles` gives the selected absolute (x, y) coordinates in the original radius order, including the center. `specialist_count`, `specialist_slots` and `specialist_adjust` read the final base fields. `intake` is the resulting nutrient, mineral and energy intake per turn. `eco_damage` is the intermediate terraforming value in the base's ecology field immediately after this call. `state_flags` is the base's final raw status word. The contract ends before subsequent ecology, psych and production processing.

With one citizen, two food required, zero support and zero satellites, the controlled Discover case works the east solar square and yields [3, 2, 4]. Conquer on the same board works the north forest and yields [3, 3, 2]. The citizen-plus-center count balances in every recorded allocation. Existing doctors exercise the assignment path with psych specialists present. Riot diagnosis and the decision to request doctors require additional callers.

## Specialist selection

Each case supplies all seven candidate rows as `[prerequisite, economy, psych, labs]`. Bonuses use signed resource units. For prerequisite IDs 0–6, bit *i* of `known_mask` grants technology *i* to the owner. The two negative sentinel IDs are −1 for available and −2 for disabled. `minimum_size` is the population threshold in the synthetic rules. The only output is the original zero-based specialist slot.

The pairwise matrix puts two candidates into every ordered pair of slots and varies ownership, ties, one-point differences and populations below, at and above the threshold. Another 128 cases populate all seven candidate rows and sweep the ownership masks. Slot 0 can denote a winning candidate or the value returned with every candidate unavailable. The raw returned ID is preserved. [Generator](../generate_ai_strategy_governor.py)
