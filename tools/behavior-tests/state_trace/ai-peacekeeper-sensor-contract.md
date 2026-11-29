# Original Peacekeeper Formers work on the stock arid map

The pinned original GOG Alien Crossfire runs the stock Gaians/Citizen opening on the 40×80 arid map with seed 1. The human holds Gaian units and advances ordinary turns, including the existing original prompt handling. The recorder matches all available checkpoints through MY2122 from the frozen stock expansion trace. That trace first sees the completed Peacekeeper Formers in MY2115. The new observer follows that Formers in native slot 9 at tile [14,56] from MY2118. The route keeps the original faction resources, actor and orders unchanged at setup. [Frozen stock expansion trace](ai-rival-expansion-stock.md)

The recorder reads the native actor, call edges and work target during its ordinary faction turns. It binds these events to settled world coordinates, the original map tile and the live terraforming action definition. The resident tile's visibility mask is recorded separately from the Gaian map viewport. A raw unit home field refers to a native base slot and is retained at each observed boundary.

During the first tracked original action, the Former enters with raw order 24 and the verified native AI assignment stores order 13 on its actor record. The terraforming call receives action 9, mode 1. The live definition names action 9 Sensor Array and identifies item bit `0x80000000`.

| Original turn transition | Work before → after | Return value | Tile items after |
| --- | --- | ---: | --- |
| MY2118 → MY2119 | 0 → 2 | 0 | `0x00100006` |
| MY2119 → MY2120 | 2 → 4 | 0 | `0x00100006` |
| MY2120 → MY2121 | 4 → 6 | 0 | `0x00100006` |
| MY2121 → MY2122 | 6 → 0 | 1 | `0x80100006` |

The last work call clears order and work, adds the Sensor Array bit, and returns at the same tile. Each observed work call spends three movement thirds. The settled raw home slot changes 5 → 2 → 1 → 1 → 1 while the unit owner and tile stay fixed. The home changes are outside the watched order and terraforming stores. Why the AI selected this project and why the home field changed remain unverified.

Two fresh originals agree on 26 native events and five settled worlds with all seven factions, their bases and units, and native tile locations and visibility. Each checkpoint retains a recoverable 1,600-tile census and four verified glyph boxes on the original 1024×768 Gaian map. The sensor tile has a native visibility mask of 128 throughout. The painted Sensor Array position remains unobserved. Raw original artifacts stay private.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-peacekeeper-sensor.json \
  --command "python tools/behavior-tests/state_trace/ai_peacekeeper_sensor_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-peacekeeper-sensor.json \
  --repeat 2 --jobs 1 --timeout 600
```
