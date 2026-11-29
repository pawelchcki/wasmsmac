# Original late Morgan defender and Recycling Tanks queue

The original pinned GOG Alien Crossfire campaign uses stock Gaians on the 40×80 arid map at Citizen difficulty with seed 1. The original Hold and Turn Complete path matches every available frozen campaign checkpoint through MY2130. The watcher covers Morgan Industries at tile [37,53], base slot 3 and owner slot 4, from native MY2127 through its MY2130 settled result. [Frozen stock campaign](ai-rival-expansion-stock.md)

The observer verifies the live native selector and queue calls, mineral and allocator edges, and any first action of the newly built unit. The native watcher reads the Recycling Tanks installation bit alongside the signed project ID so the recorded queue and installed facility remain distinct. Independent settled reads retain all factions' treasuries, installed facility identifiers, design and actor locations.

| Phase | Original outcome |
| --- | --- |
| MY2127 initial queue choice | Morgan Industries enters with Colony Pod (0) and 18 minerals. Stock reaches 19 by the selector, which returns Synthmetal Sentinels (256). The queue installs 256 and returns with 18 minerals. |
| MY2127 and MY2128 production | The comparisons use 18 and then 19 minerals against 20. The original continues the same project. |
| MY2129 production and allocation | Stock reaches 20 against 20. The debit leaves zero, and the allocator appends Sentinels slot 7 at [37,53], home slot 3. |
| MY2129 signed queue rollover | The selector returns −3, Recycling Tanks. The original forwards −3 to the queue and returns with zero minerals and the installed bit clear. |
| First action | The newly allocated Sentinels returns at [37,53] with order 2, result 1 and three movement thirds spent. There are zero matching coordinate stores inside this action. |

The older Morgan design-256 actor is a different native record, at [37,45] in MY2130. The observed one-mineral reduction around the first queue change is a native pre/post value. The queue-change cost formula and scoring remain unverified. Earlier original design-256 builds in this and the coastal campaign roll to Colony Pod. [Earlier original stock build](ai-original-unit-design-contract.md) · [Coastal recruitment](ai-coastal-recruitment-contract.md)

Two fresh originals agree on 41 native events and four complete settled worlds with seven factions, seven bases and all native actor locations and visibility masks. A 1,600-tile native census is recoverable at every selected boundary. Four original Gaian map labels have measured 1024×768 top-left pixel bounds at every checkpoint. Painted Morgan project or actor positions remain unobserved. Raw original materials stay private.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-morgan-rollover.json \
  --command "python tools/behavior-tests/state_trace/ai_morgan_rollover_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-morgan-rollover.json \
  --repeat 2 --jobs 2 --timeout 600
```
