# Original Peacekeeper Formers home-field writes

The pinned original GOG Alien Crossfire repeats the seed-1 Gaians/Citizen 40×80 arid stock campaign. The player holds units and advances ordinary turns. The recorder checks all available stock checkpoints through MY2118. The Formers produced at U.N. Headquarters on MY2114 has native unit slot 9, owner 7 and design 1. [Frozen stock campaign](ai-rival-expansion-stock.md) · [Original Formers production](ai-peacekeeper-formers-contract.md)

During Peacekeeper upkeep, an original direct call runs a city-record operation and a two-byte store to this actor's home field. The selected native city word gains raw bit 32 immediately before the home store. The upkeep call returns before owner dispatch and the original actor action. Owner, design and native slot stay fixed across all three stores and actions.

| Native AI turn | Home slot before → after | Referenced city and native tile | Original city word before → after | Later actor action |
| --- | --- | --- | --- | --- |
| MY2115 | 6 → 3 | Morgan Industries, owner 4, [37,53] | 24576 → 24608 | [14,58] → [14,58] |
| MY2116 | 3 → 4 | Sparta Command, owner 5, [32,20] | 8192 → 8224 | [14,58] → [14,56] |
| MY2117 | 4 → 5 | New Jerusalem, owner 6, [9,13] | 8192 → 8224 | [14,56] → [14,56] |

During each home store the actor stays on its prior tile with zero movement thirds spent. Each later action enters with order 24 and returns with order 0 and three movement thirds spent. The new city slot is already present at action entry. Independent settled worlds resolve all four home slots to city IDs and locate the same actor. The trace measures the writer, city-word operands and action order. The city-bit meaning, the selection criteria, any economic effects and any connection to later Sensor Array work remain unobserved. [Later original Sensor Array work](ai-peacekeeper-sensor-contract.md)

Two fresh originals must match on 24 native events and four settled worlds. Each checkpoint retains all seven players, seven cities and ten actors, including native coordinates and visibility. A complete 1,600-tile census is recoverable at each checkpoint. Four measured glyph rectangles use top-left 1024×768 Gaian viewport pixels. Painted rival actors and the within-action frame timeline remain unobserved. Raw screenshots and debugger data stay private.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-peacekeeper-formers-home.json \
  --command "python tools/behavior-tests/state_trace/ai_peacekeeper_formers_home_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-peacekeeper-formers-home.json \
  --repeat 2 --jobs 2 --timeout 600
```
