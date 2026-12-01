# Original Peacekeeper Formers relocation, Road and Forest

The pinned original GOG Alien Crossfire repeats the seed-1 stock Gaians/Citizen 40×80 arid map. The human holds units and advances ordinary turns. The recorder checks all available stock checkpoints through MY2128. The only faction-7 actor on native design 1 starts on the tile where its preceding original action completed a Sensor Array. [Frozen stock campaign](ai-rival-expansion-stock.md) · [First instrumented terrain job](ai-peacekeeper-sensor-contract.md)

| Original transition | Settled native actor tile | Unit slot | Native work before → after |
| --- | --- | --- | --- |
| MY2122 → MY2123 | [14,56] → [16,60] | 9 → 9 | No terraforming call |
| MY2123 → MY2124 | [16,60] | 9 → 9 | Road completes in one call |
| MY2124 → MY2125 | [16,60] | 9 → 9 | 0 → 2 |
| MY2125 → MY2126 | [16,60] | 9 → 9 | 2 → 4 |
| MY2126 → MY2127 | [16,60] | 9 → 5 | 4 → 6 |
| MY2127 → MY2128 | [16,60] | 5 → 4 | 6 → 0 |

Three paired actor actions in MY2122 move [14,56] → [14,58] → [14,60] → [16,60], with cumulative movement thirds 0 → 1 → 2 → 5. The next turn runs Road action 5 in mode 1 on [16,60], returns 1 and adds tile bit `0x00000004`. Four later calls run Forest action 4 on the same tile in mode 1. The last call returns 1, clears order and work, and adds Forest bit `0x00200000`. The two slot changes preserve the faction, design, location and work progress. Independent settled map reads show the first Sensor Array stays at [14,56]. [Stock Scout removals](ai-stock-scout-removals-contract.md)

Two fresh originals must match on 32 native events and seven complete checkpoints. Each checkpoint retains all seven players, their cities, and every actor's native position and visibility. The terrain projection recovers all 1,600 tiles per checkpoint. Both watched tiles retain native visibility mask 128 and owner 7. Four measured glyph rectangles per checkpoint use 1024×768 top-left viewport pixels. Destination scoring, within-move coordinate stores and painted rival actors remain unobserved. Raw screenshots and debugger data stay private.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-peacekeeper-relocation.json \
  --command "python tools/behavior-tests/state_trace/ai_peacekeeper_relocation_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-peacekeeper-relocation.json \
  --repeat 2 --jobs 2 --timeout 600
```
