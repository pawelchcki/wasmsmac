# Original Hive loan refusal and first annual repayment

The pinned original Alien Crossfire session replays the [measured Hive loan offer](ai-hive-energy-loan-contract.md) through its frozen 83-credit terms. Both routes use the same seed-1 arid Citizen map, known Hive contact and declared lender treasury of 250. The original offer states 2 credits per year for 100 years. The recording measures the menu's default Refuse Loan choice and the separately selected Accept Loan choice in the unscaled 1024×768 viewport. Each original decision is confirmed and the session returns to the same three-option further-business menu. Both decisions increase the native Hive-to-Gaia patience field from 0 to 1. End Call returns to the original map while retaining the Treaty.

| Original observation | Accept | Refuse |
| --- | --- | --- |
| Gaian and Hive treasuries at offer | 11 and 250 | 11 and 250 |
| Treasuries after returning to MY2101 map | 94 and 167 | 11 and 250 |
| Treasuries at settled MY2102 | 93 and 169 | 12 and 250 |
| Within-route balance change during ordinary turn | −1 and +2 | +1 and 0 |

Both routes hold the human units and end the same ordinary turn without additional fixture changes. All observed MY2102 state apart from the two treasuries agrees across the routes. The paired treasury difference for that turn is −2 for the Gaians and +2 for the Hive, matching the original annual term. This is the first repayment's paired net effect. The internal debt fields, instruction ordering during repayment and later installments remain unmeasured.

The five checkpoints on each route cover all seven factions, their research and native relationships, every city and actor's coordinates and visibility, native camera and a recoverable 1,600-tile grid. The normalized tile grid covers climate, region, visibility, owner, occupancy, items and landmarks. Raw contour readings remain private. All archived choice, portrait, focus and control positions come from the original registry or actual paint. The returned map measures the visible Commlink and the next-year map measures the original mission year and Turn Complete glyphs. Two fresh original captures of each route are required.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-hive-loan-followup.json \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-hive-loan-followup.json \
  --repeat 2 --jobs 2 --timeout 600 \
  --command "python tools/behavior-tests/state_trace/ai_hive_loan_followup_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS"
```
