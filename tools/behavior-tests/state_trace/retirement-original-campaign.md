# Original mandatory retirement, score and continuation

The original Alien Crossfire Gaian Citizen campaign started at MY2101. It reached 498 consecutive settled ordinary turns through MY2599. The original opened its warning at native turn 480/MY2580, saying that the game would end in MY2600. After the ordinary Turn Complete action in MY2599, the actual retirement panel opened at native turn 500/MY2600. The retirement state is recorded separately from the prior settled calendar. The original campaign contains 50 verified Save Game milestones from turn 0 through turn 490.

| Original view | Measured observation |
| --- | --- |
| Mandatory retirement warning | “Game will end in M.Y. 2600” `[406, 353, 613, 365]`, OK `[181, 402, 841, 422]` |
| Scheduled ending | “M.Y. 2600” `[477, 353, 544, 365]`, OK `[181, 442, 841, 462]` |
| Gaian Alpha Centauri Score | 29 `[814, 107, 826, 116]`, with +14 population, +2 commerce, +22 technology and −9 from the painted Rare Life Forms −25% row |
| Planetary Archives | Alpha Centauri rating 1% `[483, 652, 681, 670]`, Close `[768, 649, 888, 669]` |
| Highest Score | Lady Deirdre, Gaians, 1%, MY2600, Close `[667, 632, 885, 664]` |
| Replay | Historical map painted MY2458, then repeated the same final MY2599 frame. Close `[115, 661, 909, 681]` |
| Game Over | The message says further score will not be entered. The original highlights “Good! I’m done! Now go away!” `[183, 420, 838, 440]` by default, with “Wait, lemme just play a couple more turns...” `[183, 442, 838, 462]` available. |

The native all-player world remained identical across the retirement, score, Archives, Highest Score and Game Over readbacks. Three active factions remained in the seven native slots. The Gaians had 2 cities and 7 units, the Hive 22 cities and 58 units, and the Peacekeepers 6 cities and 14 units. Four neutral units were present. Every native actor, queue, registry and observed relationship is retained, with a digest of the complete original tile grid. Staggered world coordinates retain their original tile units. Painted coordinates are half-open in the original 1024 × 768 viewport.

Replay is a historical presentation. While it was open, the settled native actor reader rejected an unknown base population, so the two Replay frames store painted map layers separately. The source journal also lacks a Highest Score Close entry because the native check occurred after the click and hit the Replay boundary. The original Highest Score and Replay views are retained as successive measured frames. Full campaign world readback again succeeded after Replay Close.

## Observed continuation

After sealing the original Game Over default, the original “Wait” row was selected with `[350, 452]`. The measured highlight moved to Wait and the world remained unchanged. Confirming with `[511, 482]` cleared the original modal and showed a playable MY2600 map with the same world. Both the mission year and Turn Complete glyphs were measured. The recorder settled the already-pending MY2600 checkpoint after the choice. One additional ordinary Turn Complete action then yielded native turn 501/MY2601, and actual Save Game wrote `TRACE500.SAV` at completed turn 500. This continuation is kept separate from the primary settled calendar and the already-sealed native terminal outcome. The actual score after this extra turn was outside the observation.

The two owner-only seals bind the per-stage evidence to source frame and checkpoint digests. The normalized package includes neither raw frames nor Save Game bytes. This single original campaign observation establishes the measured sequence, with repeatability and candidate agreement outside its scope.

```sh
python3 tools/behavior-tests/state_trace/retirement_campaign_record.py validate tools/behavior-tests/state_trace/retirement-campaign-observations/citizen-gaian-my2600.json
PYTHONPATH=tools/behavior-tests python3 -m unittest discover -s tools/behavior-tests -p test_retirement_campaign_record.py
```

The location catalogue gives viewport bounds for the selected continuation
row and for each measured color layer of the historical Replay.

```sh
python3 tools/behavior-tests/original_locations.py --campaigns --case citizen-gaian-my2600 --checkpoint choose-wait --kind all
python3 tools/behavior-tests/original_locations.py --campaigns --case citizen-gaian-my2600 --checkpoint replay-final --kind all
```
