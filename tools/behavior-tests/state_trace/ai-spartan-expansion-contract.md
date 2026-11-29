# Original Spartan Colony Pod production through MY2168

The original stock campaign continues from the [MY2138 Recon Rover trace](ai-spartan-recon-use-contract.md). It replays the earlier map, seven factions, seed, Gaian–Hive fixture and Gaian No confirmation. The late route adds ordinary Hold and Turn Complete inputs. The recorder checks all 22 earlier reference checkpoints and their native event order before accepting the new results.

| Settled Mission Year | Sparta Command population | Stored nutrients | Stored minerals | Current project |
| --- | ---: | ---: | ---: | --- |
| 2138 | 1 | 0 | 19 | Colony Pod |
| 2151 | 1 | 0 | 32 | Colony Pod |
| 2152 | 1 | 0 | 33 | Colony Pod |
| 2163 | 1 | 0 | 44 | Colony Pod |
| 2168 | 1 | 0 | 49 | Colony Pod |

Each of the 30 original production entry and return pairs adds one mineral and retains Colony Pod, native project 0. The native selector in the last round returns Colony Pod at stock 49. The watcher sees no Spartan allocation or direct upgrade at its guarded call edges. Every settled intermediate inventory has the same one Spartan base, Sparta Command at (32, 20), and two Spartan Scout Rovers on design 320. The result establishes the production boundary for this scope through MY2168. The production cost, eligibility branch, later completion and founding remain open.

The five public checkpoints retain all seven faction records, city queues, present units, native positions and the measured Gaian HUD. The Spartan units and city remain outside the Gaian viewport. The map contains 1,600 directly read rows at each checkpoint. The output stores the full MY2138 map once and the exactly differing earlier and later rows for each subsequent checkpoint. The native row offsets and coordinates stay fixed, and reconstructing each map from the baseline and delta must match that checkpoint's full live census hash. Intermediate round inventories, screenshots and the full native observer stream stay private.

## Re-record

Use the pinned licensed GOG Alien Crossfire 2.0 original with isolated Wine, Xvfb, OCR and Windows Python. The original recorder runs twice. The focused automated tests replay the resulting evidence without game assets.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-spartan-expansion.json \
  --command "python tools/behavior-tests/state_trace/ai_spartan_expansion_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-spartan-expansion.json \
  --repeat 2 --jobs 1 --timeout 600
```
