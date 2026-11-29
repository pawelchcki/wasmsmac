# Original Hive Needlejet returns from beside its capital

The pinned GOG Alien Crossfire 2.0 original repeats the [far-launch opening](ai-hive-needlejet-contract.md) through the held Gaian Scout checkpoint. The new launch places the same engine-generated Hive Gun Penetrator, design 128 in native slot 2, at `[1,5]` in place of `[19,69]`. The tile at `[1,5]` is empty, Hive-visible land adjoining the Hive capital `[1,3]`. The existing placement fields describe the corresponding terrain occupancy. The seed, factions, design, Gaian Scout, city and terrain visibility marks and both Vendetta words match the earlier declared fixture. Two ordinary original Turn Complete actions follow.

The original evaluates the same six rival tiles as in the far launch, all with battle option 0. The first AI action reaches The Hive at `[1,3]` after spending three movement thirds. A second coordinate rewrite ends at the same tile with 30 thirds spent. The action returns 0 with native order 0. On the next Hive phase, the aircraft action starts at `[1,3]` with movement spent reset to 0, evaluates just the Gaian Scout and returns 1 with order 2 and 30 thirds spent. It writes no coordinates in this second action and settles at the capital with damage 0 and native work counter 0. The observed work counter was already 0 at launch.

The accepted [far-launch continuation](ai-hive-needlejet-loss-contract.md) stays airborne with work counter 1 by MY2102 and loses the aircraft at `[1,47]` the following turn. The two captures of that case remain frozen. At the matched MY2102 and MY2103 checkpoints, the near and far results agree on all seven faction, research, treasury, city, and non-aircraft actor projections after allowing for native slot compaction in the far case. Terrain and projected unit locations preserve their actual differences. The new near branch has two independent original captures, with 37 native events spanning two ordinary opponent rounds.

Four near checkpoints retain the full recoverable 1,600-tile census, seven factions, seven cities, actors, and per-entity native tile visibility. Gaian viewport observations measure the city, mission year and Turn Complete labels in 1024×768 top-left pixels, with the same camera and zero sampled modal state. The rival aircraft is located by native tile, outside the captured Gaian view. The trace establishes a return and settled survival with zero work under this initial placement. It leaves conversion from a positive fuel counter, the AI scoring and flight animation unobserved.

Run twice with the pinned Windows Python and original assets. Keep raw artifacts private.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-hive-needlejet-return.json \
  --command "python tools/behavior-tests/state_trace/ai_hive_needlejet_return_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-hive-needlejet-return.json \
  --repeat 2 --jobs 1 --timeout 600
```
