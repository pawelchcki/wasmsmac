# Original Hive convoy after its energy bonus is removed

The original Hive Crawler keeps its energy convoy at (5, 3) for two turns after the energy bonus is removed. The capital’s adjusted energy intake falls from 4 to 2 and stays there through MY2107. With the bonus intact in a matched original control, adjusted intake stays at 4.

Both cases replay the [frozen energy convoy](ai-crawler-energy-contract.md), including the stock Hive Crawler and declared home slot 1, the actual route to (5, 3), and the declared energy bonus and Solar Collector. Both reach the first settled credit at MY2105 with adjusted energy intake 4, treasury 13 and accumulated research 3.

The removal case clears only the bonus marker and energy subtype in the destination item word, from 0x00118442 to 0x00108042. The Farm and Solar Collector stay on the tile. The recorder stops the original game for this input and verifies the target’s complete native tile record, the native map projection, and all bytes of the Crawler record. After resuming, the seven-faction state is checked for unrelated changes. The control retains the original item word and follows the same two ordinary End Turn actions.

The Crawler’s own native action enters at (5, 3) with order 3, energy selector 2 and zero movement thirds spent in each of the next two rounds. It returns with the same tile, destination words (5, 3), order and selector, and three movement thirds spent. Both cases record 74 native events through MY2107. The final two rounds contain two Crawler entry and return pairs and the rival phase entries, with zero Crawler position or order writes.

| Settled original state | MY2105 | MY2106 removed | MY2106 retained | MY2107 removed | MY2107 retained |
| --- | ---: | ---: | ---: | ---: | ---: |
| Raw energy intake | 1 | 1 | 1 | 1 | 1 |
| Adjusted energy intake and surplus | 4 | 2 | 4 | 2 | 4 |
| Economy and lab allocations, each | 2 | 1 | 2 | 1 | 2 |
| Hive treasury | 13 | 14 | 15 | 15 | 17 |
| Hive accumulated research | 3 | 4 | 5 | 5 | 7 |

Ten checkpoints per case retain every faction’s state, eight units, seven cities, native terrain and the measured original city, year and Turn Complete glyphs. The Gaian map camera remains at (19, 67). The Crawler’s position and route are observed in native state because its tile is outside that viewport. The observation ends after the two continued turns.

Run twice per case in fresh isolated original worlds with the pinned Windows Python helper. Keep original runtime files, images and raw diagnostics private.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-crawler-resource-loss.json \
  --command "python tools/behavior-tests/state_trace/ai_crawler_resource_loss_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-crawler-resource-loss.json \
  --repeat 2 --jobs 1 --timeout 600
```
