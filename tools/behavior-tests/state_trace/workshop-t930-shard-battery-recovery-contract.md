# Original TRACE930 Shard Battery reactivation and next-turn fire

Each replay starts an independent original Alien Crossfire process and
loads a private copy of the exact TRACE930 save. It matches the earlier
25 original production checkpoints and all eleven targeting checkpoints.
That prefix includes the genuine Workshop Apply, full Hurry, both Hive
satellite notices and the first shot that destroyed the farm at (8,38).

After the first shot in MY3032, Shard Battery is native actor 313, owner
1, design 72, at its home city Resplendent Oak (4,38), with 6 movement
spent and no active native selection. The original shows Already Moved
and a disabled Long Range Fire row. The same Action menu offers enabled
Activate (Move Now). Selecting it opens the original unit picker with
Green Shard Battery, Very Green (+) Recon Speeder and Hardened Fusion
Speeder Probe Team. The first row is focused. Clicking it and confirming
with the real OK reselects actor 313 with its existing spent movement.
The original F shortcut then displays “That unit has already moved this
turn.” All native state in this sequence is preserved apart from modal
depth and the actual selection.

One ordinary Turn Complete leads directly to the observed settled MY3033
map. The original reports 309 living units after 314 at the prior settled
checkpoint. The sole Gaian design 72 unit retains its recipe, owner, home
and map location. Its native slot is now 308. It is active again with zero
spent movement, and the original displays Moves: 2. Both Gaian cities
keep their projects and stored minerals, and the Gaian reserve reads 305.
Hive reserve reads 492, down from 549. The full snapshots retain the
other native changes across the turn.

The renewed Action menu enables Long Range Fire. The same cleared tile
(8,38) still shows a legal reticle. The raw occupant field is 2 even
though no living unit or base appears there. The second actual click
shows “Artillery bombardment failed.” The unit spends 6 movement and
loses active selection. The full native map, tile contents, treasury,
designs, cities and other units retain their values from immediately
before that second shot.

Physical viewport measurements are 1024×768 with top-left origin and
exclusive right and bottom edges. Original painted control locations,
keyboard and pointer inputs, camera projections and native tile positions
retain their measured coordinate spaces. This case ends on the failed
shot. Raw game files and frames remain owner-only.

## Re-record

Use the sealed TRACE930 data and original runtime required by the
original production and first-shot cases.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/workshop-t930-shard-battery-recovery.json \
  --command "python3 tools/behavior-tests/state_trace/workshop_t930_shard_battery_recovery_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_T930_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
