# Original Hive sale of Doctrine: Loyalty

The pinned original Alien Crossfire session replays the [measured Hive Treaty checkpoint](ai-hive-energy-loan-contract.md) on the seeded arid Citizen map. In both funded cases the established treasury fixture changes Gaia from 11 to 100 credits, and the original state reports that amount before the request. The stock comparison keeps the original 11 credits. All routes choose the original proposal for access to Hive research, then offer energy as consideration.

| Original response | Gaian and Hive balances at reply | Doctrine: Loyalty native mask |
| --- | --- | --- |
| Funded offer, confirm Pay 100 | 100 and 10 become 0 and 110 | `0x04` becomes `0x06` at the acquisition notice |
| Funded offer, confirm refusal | 100 and 10 stay 100 and 10 | `0x04` stays unchanged |
| Stock treasury | 11 and 10 stay 11 and 10 | `0x04` stays unchanged |

Yang quotes 100 credits in both funded sessions. The default reply refuses, and the second measured row pays the quoted price. The paid branch displays an original Doctrine: Loyalty acquisition screen after the transfer. Gaian research adds technology ID 43 while the Hive retains it and Centauri Ecology remains Gaian-only. The stock-treasury reply states that Yang cannot offer the technology for less than 100 and paints a single acknowledgment with no payment option. Each route continues through Further Business and closes the call on the same-year map with the Treaty intact.

The native all-player records preserve every base and actor, treasury, research target and directed relationship. Each scope retains the camera and a recoverable full 1,600-tile grid with visibility, occupancy and contour. Registered portrait dialogs, selected choices and focus use the original 1024×768 display. Original paint measures the quote, response list, acknowledgment, acquisition screen and returning Commlink control. The acquisition screen supplies paint bounds and a native modal state. Its own registered widget tree, finer operation ordering and the AI valuation formula remain open. Two fresh original runs per branch must agree. Raw original frames and assets stay private.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-hive-research-sale.json \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-hive-research-sale.json \
  --repeat 2 --jobs 2 --timeout 600 \
  --command "python tools/behavior-tests/state_trace/ai_hive_research_sale_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS"
```
