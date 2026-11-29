# Original Hive Crawler energy convoy

The original Hive follows the [home-bound Crawler route](ai-supply-crawler-contract.md) from (1, 3) through (3, 3) to (5, 3). At its MY2103 arrival, the declared fixture replaces the destination’s nutrient bonus with an energy bonus and adds a Solar Collector, keeping the Farm. The original then selects an energy convoy on that tile. In the next upkeep, the Hive capital’s adjusted energy intake rises from 1 to 4.

The case keeps the frozen seven-faction stock Crawler grant, declared home slot 1, farm/resource map, Citizen difficulty, Gaian human and seed 1. Before the third AI round, the recorder checks the original Solar Collector definition as action 3 with item bit 64. The stopped-process tile check verifies one item word change from 0x20108402 to 0x00118442 and reads the complete native tile projection back before resuming. No actor order, selector, treasury or resource result is staged.

A separate original player-controlled Supply Convoy dialog calibrates the energy choice. Selecting the rendered Energy row sets order 3 and selector 2. In the recorded Hive action, the order-write sample still reads selector 0. The same action’s return is the first sample with selector 2. The selector persists through settled MY2105 while the Crawler stays on (5, 3). The 56 native events match the [original mineral route](ai-crawler-minerals-contract.md) in its generic vehicle actions and order and position writes. The resource selector, tile and subsequent capital account distinguish the two paths.

At MY2105, raw energy intake stays at 1. Adjusted intake and surplus are 4, economy and labs are each 2, and psych is 0. The Hive treasury rises from 11 to 13 and accumulated research rises from 1 to 3. The frozen nutrient and mineral comparisons both have adjusted energy intake and surplus 1, economy 0, labs 1, treasury 11 and accumulated research 2 at the same checkpoint. The energy case stores 17 minerals and 12 nutrients. These are observed effects through one settled original upkeep.

All seven checkpoints retain all seven factions, eight actors, seven cities, the land route, treasuries and relationships. The original viewport stays at Gaia’s Landing (19, 67), with measured city, Turn Complete and year glyphs. The Crawler and its Solar Collector are outside the viewport. The trace leaves the selector’s exact write instruction, AI scoring and later convoy management unobserved.

Run twice using fresh isolated original worlds and the pinned Windows Python helper. Keep screenshots, raw process data and runtime files private.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-crawler-energy.json \
  --command "python tools/behavior-tests/state_trace/ai_crawler_energy_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-crawler-energy.json \
  --repeat 2 --jobs 1 --timeout 600
```
