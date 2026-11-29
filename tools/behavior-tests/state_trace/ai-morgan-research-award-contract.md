# Original Morgan Industrial Economics award and next target

The pinned GOG Alien Crossfire runs the stock seven-faction Gaians/Citizen opening on the seed-1 40×80 arid map. The player uses the original Hold and Turn Complete inputs. All eight settled worlds from the first city through MY2108 match the earlier opening archive. The research watcher arms before the MY2107 end-turn input and observes one original research call for Morgan Industries at native base slot 3, tile [37,53]. [Stock opening trace](ai-later-opening-contract.md)

| Original native edge | Target | Lab stock | Morgan owns Industrial Economics |
| --- | ---: | ---: | --- |
| Morgan Industries lab call entry | 45 | 9 | No |
| Requirement comparison after applying 2 labs | 45 | 11 | No |
| Target cleared before acquisition call | −1 | 11 | No |
| Technology ownership store | −1 | 11 | Yes |
| Advance returns technology 45 | −1 | 11 | Yes |
| Lab stock reset | −1 | 0 | Yes |
| Next chooser returns technology 0 | −1 | 0 | Yes |
| Next target store and lab call return | 0 | 0 | Yes |

The native requirement comparison uses 10 labs. The acquisition call receives `[4,45,0,0]`, and the only observed change in the full technology bitmap is Morgan's bit for Industrial Economics (45). The nested chooser receives `[4,0,-1,0]`. It returns Biogenetics (0) while the target is still unset, and the original stores that target before the research call returns. Technology labels come from the live original definition table. Fifteen ordered events retain the native state. Per-candidate scoring and the meaning of the remaining call operands are unobserved.

Morgan has 94 credits and current and pending Simple Economics throughout the watched research call. The separate Free Market trace samples Industrial Economics absent at the owner's policy upkeep return and present by policy selection entry at 95 credits in the same native turn. Newly read policy and treasury states for all seven factions at settled MY2107 and MY2108 agree with that archive, including Morgan's pending Free Market and current Simple Economics at MY2108. The prerequisite is independently read from the loaded original Economics definition. Research ownership and the policy-selection interval are measured through separate executions of the same guarded stock route. [Original Free Market selection and activation](ai-morgan-free-market-contract.md)

Two fresh originals record both settled worlds, all entity locations, a recoverable 1,600-tile native map census, and the actual Gaian map glyph bounds in 1024×768 top-left pixels. The MY2108 view includes the Gaian Formers label and its production notice. Painted Morgan controls or research notices remain outside the measured scope. Raw original artifacts stay private.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-morgan-research-award.json \
  --command "python tools/behavior-tests/state_trace/ai_morgan_research_award_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-morgan-research-award.json \
  --repeat 2 --jobs 1 --timeout 600
```
