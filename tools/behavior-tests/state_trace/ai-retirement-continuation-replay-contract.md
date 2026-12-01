# Original TRACE490 retirement continuation and T500 save

Two fresh pinned Alien Crossfire processes load private copies of
`TRACE490.SAV`. Its SHA-256 is
`9d3ab0938c1c1eff65ee55ca3bcb175907a284dd442ec8a462a8236e3097004e`.
The original loads at native turn 491, MY2591. The recorder verifies the
frozen retirement and scoring sequence through Highest Score against
fresh original inputs and paint. The comparison allows differences in
ambient unit counts, which remain in the full private worlds. The case
pins the original save, the accepted prefix and the two primary seals.
[Case](cases/ai-retirement-continuation-replay.json) · [Retirement prefix](ai-mandatory-retirement-replay-contract.md)

The sealed primary screenshots show the click at `(827, 659)` closing
Planetary Archives and revealing Highest Score. Fresh original pilots
remain on Highest Score when that same coordinate is used there. The
recorded route closes Highest Score at `(776, 648)`, inside its measured
Close control. The original shows the historical Replay before the
Game Over choice.

## Historical Replay and the original choice

The historical view displays `REPLAY: 2599` and measured replay map colors.
Its separate small native context still shows turn 500, modal flag 1,
the human and alive masks, and 30 registered bases. The settled-world
reader rejects the historical view with `unknown base population`. The
trace records the historical paint and context. Actor locations and
population in historical Replay remain unverified. Earlier sampled
frames and their variable timing stay private.

The original Replay Close measures `[115, 661, 909, 681]`. The replay
clicks `(512, 671)` and reaches **Game Over, Man!** with the original
message that no further score will be entered. The first row is selected
initially. Clicking `(350, 452)` changes the selected row to the actual
**Wait, lemme just play a couple more turns...** option. The trace measures
both row bounds and the selection transition. It then clicks the actual
OK at `(511, 482)`.

## One post-retirement year

After acknowledgment, the original shows Turn Complete on the MY2600 map
with native turn 500 and the modal cleared. Each run's world matches its
own terminal world except for the modal flag. The recorder uses one actual
ordinary Turn Complete. MY2601 settles at native turn 501 with all seven
faction slots still registered and 30 bases. The native Gaian city tiles
remain `(19, 67)` and `(13, 67)`.

The relative name `TRACE500.SAV` reached the original overwrite warning
in an exploratory run. The accepted route uses `T:\TRACE500.SAV`, where `T:`
points to an empty directory in each disposable original runtime. The same
original process types that path in Save and confirms with the measured OK.
It emits the actual basename `TRACE500.SAV` in that directory. The recorder
checks the visible filename suffix against the sealed original glyphs,
retains each generated file privately with its own SHA-256 and byte count,
and verifies the native world across Save. The record ends after that save.
The two generated files are both 228788 bytes and have different SHA-256
hashes. The complete native Game Over, resumed MY2600, settled MY2601 and
post-Save worlds match across the two runs. Earlier sampled Replay frames
and both independently generated save files remain in the owner-only
records.

[Original observation](observations/smacx-gog-2.0-ai-retirement-continuation-replay.json)

```sh
python3 tools/behavior-tests/original_locations.py --match ai-retirement-continuation-replay --kind all
```
