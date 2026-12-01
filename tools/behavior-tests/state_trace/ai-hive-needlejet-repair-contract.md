# Original Hive Needlejet repair at its capital

The pinned original Alien Crossfire session replays the [healthy adjacent launch](ai-hive-needlejet-return-contract.md) through the original Needlejet’s arrival at The Hive [1,3] in MY2102. Three original worlds and 27 native events match the frozen prefix, including the first flight and initial MY2102 transition. A single declared input changes the damage byte of the same original slot-2 Gun Penetrator from 0 to 6 at the capital. The recorder verifies all other vehicle bytes and the complete projected native world before any further original turn.

| Original round | Native damage and aircraft action | Settled result |
| --- | --- | --- |
| MY2102 | Enters with damage 6 and order 0. Returns at the capital with damage 6, order 2, and 30 movement thirds spent. | MY2103 damage 6 |
| MY2103 | Original active Hive code writes damage 3 before its dispatch call. The resident action reads damage 3 and order 2 at entry and spends 30 movement thirds. | MY2104 damage 3 |
| MY2104 | Original active Hive code writes damage 0 before its dispatch call. The resident action resumes a battle evaluation of the Gaian Scout at [21,67] with option 0 and returns at the capital. | MY2105 damage 0 |

The archived healthy aircraft evaluates the same Scout during its first resident action. In the new route the watched battle routine has no aircraft evaluation entry during the two damaged actions and resumes on the zero-damage action. All five public states retain the same Hive aircraft with home slot −1 and flight-work counter 0. In the matched MY2103 worlds, the damaged branch also has three different native research target IDs. University reads 32 instead of 3, Sparta reads 1 instead of 3, and Peacekeepers read 3 instead of 4. The trace retains these original differences. The reasons for those targets and the internal aircraft repair eligibility and scoring remain open. The MY2105 world also contains a new Hive Scout at [1,3]. The second damage store still reads eight units, and the next Hive dispatch reads nine. The actor birth is a settled observation.

Each original capture preserves all seven factions, their treasuries and research, eight or nine actors, seven bases and a recoverable full 1,600-tile native census including contour. The 1024×768 Gaian screenshots identify the mission year, Turn Complete control and city caption by measured rectangles. The native camera stays over Gaia’s Landing, and the Hive aircraft locations come from the original native tile fields. The late hardware observer watches verified damage stores, battle evaluation and aircraft dispatch. Detailed in-action coordinates are observed on the frozen first flight, and the subsequent repair checkpoints and action edges supply settled locations. Two fresh original runs must agree. Raw original frames, licensed game bytes and native diagnostics stay private.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-hive-needlejet-repair.json \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-hive-needlejet-repair.json \
  --repeat 2 --jobs 2 --timeout 600 \
  --command "python tools/behavior-tests/state_trace/ai_hive_needlejet_repair_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS"
```
