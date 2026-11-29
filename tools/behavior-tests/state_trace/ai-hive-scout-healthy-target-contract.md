# Original Hive Scout evaluates a healthy adjacent Scout

The pinned original GOG Alien Crossfire game repeats the frozen injured-target encounter on the seed-1 40×80 arid map. The original Gaian Scout is held. The already declared placement puts the two Scouts on `[1,5]` and `[2,6]` with the same directional Vendetta words and Hive-visible land. The only staged difference from the earlier case is Gaian defender damage 0 instead of 6. The new reference checks both initial worlds against the archived injured case and verifies the complete native map delta at preparation. The human clicks the original Turn Complete control. [Injured-target trace](ai-rival-attack.md)

The original runs 17 Hive Scout action pairs. In each pair, the Scout enters with order 0 and uses order 24 at a conventional battle entry for `[2,6]` with option 0. Two matching original combat computations return offense 224 and defense 224. The battle function returns raw value 7. The enclosing action returns 0 at `[1,5]` with order 0 and spent 0. The watcher records no option-1 combat call. The earlier damage-6 trace observes both option 0 and option 1 against the same tile, followed by the loss of the Hive Scout. The native arithmetic interpretation and the decision cutoff remain open.

A verified original movement byte store after the last healthy-target action return changes the original Hive Scout's spent movement to three thirds. The hardware coordinate watch is active outside the battle-evaluation call frames and reports no write in those windows. All sampled action entry, computation and return states retain the same two tile anchors and zero damage. Both Scouts remain on those tiles in settled MY2102.

Two fresh originals retain 144 native events and three checkpoints with every faction, city and actor, treasuries and relationships, a recoverable 1,600-tile native census, and per-entity native tile visibility. Three measured Gaian glyphs at each checkpoint use 1024×768 top-left pixel coordinates. The last visible checkpoint is the map with zero sampled modal state. Raw frames, original files and debugger receipts remain private.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-hive-scout-healthy-target.json \
  --command "python tools/behavior-tests/state_trace/ai_hive_scout_healthy_target_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-hive-scout-healthy-target.json \
  --repeat 2 --jobs 1 --timeout 600
```
