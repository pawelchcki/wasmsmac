# Original Peacekeeper Formers selection, build and first move

The original GOG Alien Crossfire repeats the seed-1 stock Gaians/Citizen campaign on the 40×80 arid map. The player holds units and advances normal turns with the same original prompt handling as the frozen route. The recorder matches all available archived stock checkpoints through MY2115. The observed factory is U.N. Headquarters at [14,60], native base slot 6 and faction slot 7. [Frozen stock campaign](ai-rival-expansion-stock.md)

The observer pairs the city production routine, project selector, queue call, unit allocator and first actor action with their original returns. It watches native mineral operands separately and reads the Peacekeeper Centauri Ecology ownership bit with each event.

| Native phase | Original measured outcome |
| --- | --- |
| MY2110 production | Colony Pod remains current. The original compares 15 stored minerals with 30 required. The Peacekeepers still lack Centauri Ecology. |
| MY2110 selection after production | The ownership bit is set. The selector returns Formers (1), and the queue call receives and installs 1 with 15 minerals. |
| MY2111–MY2113 production | The same original selector retains Formers. The recorded comparison stocks are 16, 18 and 19 against a requirement of 20. |
| MY2114 production | Stock rises from 19 to 20, and the original debits 20. The allocator creates Formers slot 9 at [14,60] with home slot 6. |
| MY2114 rollover and dispatch | The original selector returns Colony Pod (0), which the queue call installs with zero minerals. The first Formers action then ends at [14,58] with order 24 and three movement thirds spent. |

The native city, technology, project and actor identities bind to independent settled checkpoints. Eight coordinate stores retain the first action's original order. Intermediate negative coordinate pairs are native record values during the action. The first and last valid world tiles are [14,60] and [14,58]. The new Formers first seen here is the same owner, design and native slot traced in the later Sensor Array case. Project scoring, the exact cause of the research-to-production switch, and the actor's later route stay outside this observation. [Later original Sensor Array work](ai-peacekeeper-sensor-contract.md)

Two fresh originals produce 77 identical native events and four settled worlds. Each world preserves all seven factions, seven bases, every actor and its native location and visibility, and a recoverable 1,600-tile census. Four original Gaian map glyphs at each checkpoint have measured 1024×768 top-left pixel bounds. Painted rival-city and actor positions remain unobserved. Raw original materials stay private.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-peacekeeper-formers.json \
  --command "python tools/behavior-tests/state_trace/ai_peacekeeper_formers_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-peacekeeper-formers.json \
  --repeat 2 --jobs 2 --timeout 600
```
