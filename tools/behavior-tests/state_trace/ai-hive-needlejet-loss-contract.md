# Original Hive Gun Penetrator fuel loss

The GOG SMACX 2.0 reference repeats the accepted [Hive Needlejet opening](ai-hive-needlejet-contract.md) through MY2102, including all three frozen state checkpoints and all 113 first-flight events. The opening uses the same seed-1 40×80 flat-arid map, Citizen Gaians, declared source bonus and original generated Gun Penetrator in Hive design 128. The existing declared visible-target fixture is unchanged. The continuation holds the Gaian Scout and uses the original Turn Complete control once. Both runs start in fresh Wine processes.

The next ordinary Hive phase moves the aircraft from `[8,60]` to `[1,47]` across ten action calls, spending three thirds of movement each. The hardware observer records the action entries and returns and each of the eight coordinate writes per action. Only the completed coordinate pairs in the `flight` list represent successive tiles. After the tenth arrival, it reads the live original comparison operands, elapsed flight turns 2 and chassis limit 2, while the aircraft still has damage 0. The following verified removal call is reached through the original branch tied to the stock `PLANECRASH` script key. The same Hive slot 2 enters removal with damage 10, then the native count falls from eight units to seven before that air action returns. The University Scout occupies slot 2 at MY2103, and the surviving Hive Scout remains at `[1,3]`. Design slot 128 persists.

The game executable, starting map, private Hive faction source, previous record, stock script asset and recorder are fingerprinted. The pinned read-only observer checks the executed comparison, its chassis limit byte, and both original removal callers. Hardware instrumentation neither replaces original instructions nor assigns the loss. Raw screenshots, original files and unclassified diagnostics stay outside the repository.

Both settled worlds include seven factions, seven cities, actors, treasuries, bilateral relationship words, research, native entity positions and visibility, and the recoverable full 1,600-tile native census. On the sampled Gaian viewport, the rendered city name, mission year and Turn Complete text are measured in 1024×768 top-left pixel coordinates. The verified native camera and zero modal state bracket the turn. The loss itself is represented by native tile `[1,47]`, removal call and actor state. The Gaian snapshots contain no sampled crash notice, animation, or audio, and the record makes no claim about other air chassis or flight ranges.

Run twice with the pinned Windows Python helper available and a private artifact directory.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-hive-needlejet-loss.json \
  --command "python tools/behavior-tests/state_trace/ai_hive_needlejet_loss_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-hive-needlejet-loss.json \
  --repeat 2 --jobs 1 --timeout 600
```
