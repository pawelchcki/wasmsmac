# Original research round at six rival capitals

The pinned original GOG Alien Crossfire runs the Gaians/Citizen seed-1 farm/resource map from the frozen Colony Pod trace. The loaded original verifies the existing map inputs and the seven factions use their stock definitions. The recorder matches every available frozen opening checkpoint from the first city through MY2111. The player holds the Gaian units and advances using the original Turn Complete control. [Frozen farm/resource route](ai-rival-pods.md)

All six rival capitals execute the original research routine during native turn 10. The watcher identifies the active owner, native base slot and world tile, actual lab contribution, and call return. It records the following comparison operands and outcomes in order.

| Rival and capital tile | Target at entry | Lab stock before → compared | Required | Observed result |
| --- | --- | --- | ---: | --- |
| Hive [1,3] | Applied Physics (3) | 7 → 8 | 9 | Target kept |
| University [12,8] | Biogenetics (0) | 7 → 9 | 10 | Target kept |
| Morgan [37,53] | Biogenetics (0) | 7 → 11 | 10 | Technology awarded |
| Spartans [32,20] | Applied Physics (3) | 8 → 9 | 8 | Technology awarded |
| Believers [9,13] | Unset (−1) | 0 → 0 at return | — | Target unset |
| Peacekeepers [14,60] | Centauri Ecology (6) | 8 → 9 | 8 | Technology awarded |

For each award, the original clears the completed target, executes the acquisition, and changes the appropriate faction bit in the full technology ownership bitmap. Each award is followed by a zero lab stock and a nested chooser returning Social Psych (4) while the target slot is still unset. The observed write then installs the returned target before the original research routine returns. The instrumented values show two same-technology contrasts with different outcomes. They leave the cause of the Hive/Spartan requirement difference, the chooser's scoring and the other operand meanings open. The held human actor and rival changes are captured at the settled boundaries.

The two fresh originals agree on 53 native events, two settled worlds, all seven factions' research and relationships, seven bases and all thirteen vehicles at each boundary, including native tile and visibility. A 1,600-tile census is recoverable at both checkpoints. Four original painted map labels use 1024×768 top-left pixels. Rival-capital positions are native tiles. Rival research dialog locations and the text of the rendered Gaian project line remain unverified. Raw original materials stay private.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-rival-research-round.json \
  --command "python tools/behavior-tests/state_trace/ai_rival_research_round_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-rival-research-round.json \
  --repeat 2 --jobs 1 --timeout 600
```
