# Original University Recreation Commons and worker allocation

The pinned GOG Alien Crossfire begins the previously recorded Gaians/Citizen seed-1 farm/resource map with the seven stock factions. The player holds units and uses ordinary Turn Complete through MY2137. The recorder compares the frozen original campaign checkpoints and the full native terrain projection. The University starts naturally on the observed queue. The case uses no changes to minerals, population, city jobs, facilities or AI inputs. [Frozen original farm-map continuation](ai-spartan-colony-continuation-contract.md)

University Base is native slot 2, faction 3, at [12,8]. At MY2135 it is population four with 35 minerals, two workers and two specialists. It has Recreation Commons queued and facility IDs 1 and 8 installed.

| Original production event | Measured result |
| --- | --- |
| First selector and queue change | The city collects three minerals, then selects and retains Recreation Commons (−6) at stock 38. |
| Cost comparison and debit | Original production compares 38 with 36 required and subtracts 36. |
| Original facility write | Mask 64 changes the low installed-facility byte from 2 to 66. The city still has two workers and two specialists. |
| Second selector, queue change and production return | The selector returns Synthmetal Garrison (192). The original queue receives 192, keeps two minerals and retains the current jobs through production return. |
| Later selector and queue change | The city now has four workers, raw worked-tile mask 31 and no specialists. Nutrient intake is 14, up from 8. The original selects and retains 192. |

The original city's coordinate table maps the two newly worked tiles to [13,9] and [12,10]. They remain worked on MY2137 at the same population. The original settled University treasury changes 19 → 18 and its maintenance ledger changes 0 → 1 at MY2136. The change in jobs and intake is first observed at the later selector. The exact intervening job-selection and treasury instructions remain unobserved.

Two fresh originals must match 17 native events and four settled worlds. These worlds retain native terrain, every faction, base and actor, all original treasuries, and measured original 1024×768 Gaian map glyphs. The original city's coordinate table locates the newly worked tiles. The observer has no painted rival facility positions or comparative AI scoring. Raw events and screenshots stay private.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-recreation-commons.json \
  --command "python tools/behavior-tests/state_trace/ai_recreation_commons_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-recreation-commons.json \
  --repeat 2 --jobs 2 --timeout 600
```
