# Original Classic compact map toolbar pilot

The [coverage ledger](../original-trace-coverage.md) and frozen Classic
archives examined for this pilot record Globe and Map Display icon paint.
No physical 800×600 Classic click on either icon was identified.
The [Classic minimap recenter](classic-compact-minimap-recenter.md) sends
clicks at (652,497) and (713,489) in the terrain paint above the icons.
The [Alien Crossfire compact route](crossfire-minimap-viewport.md) measures
World Map and Detail Map toolbar interactions in that edition. Its outcome,
native widget bounds and control semantics are open for this Classic pilot.

The [frozen Classic camera opening](classic-map-camera.md) supplies the
physical Globe paint [680,558,734,590] and Map Display paint
[736,559,790,590]. Each branch creates a fresh original compact process
from a separate copy of the same freshly generated and verified Conquer
save. It binds the frozen opening HUD, world and native camera and verifies
both icon bounds in the settled frame. It clicks the selected icon's
measured paint center once. Expected centers from the accepted opening
geometry are (707,574) and (763,574). These are paint-derived targets.
Classic native hitboxes and toolbar tooltips remain unmeasured.

The first settled post-click sample reads the original signed native camera
fields and checks the full guarded world, all seven owners, actor positions,
1,152 terrain cells and save copies. It compares actual RGB differences
against the opening in three physical screen regions, reports changed-pixel
bounds or a measured no-change, and retains measured icon and lower-pane
palette bounds and white strokes. A changed-pixel rectangle encloses a
physical paint difference. Surface identity and actual panel borders require
further evidence. Each branch stops after the sample, including when a new
surface appears. The second icon is tested from its own guarded opening,
with neither close nor reopen input sent.

## Original paint samples and v3 comparison scope

Both genuine v1 runs clicked Globe at [707,574] and Map Display at
[763,574]. Globe kept the native target [28,22], top-left [19,13] and
original lower-pane palette. The v1 upper-map samples agreed and lower-right
changed pixels enclosed [674,544,739,558]. Map Display kept the same
native world and camera, and lower-right changed pixels enclosed
[556,433,795,590]. The prior lower-pane terrain palette was absent.
The changed surface and paint identities remain unqualified.

The only v1 exact mismatch was Globe lower-left changed paint extents
[274,422,368,477] and [274,422,361,453]. The operator retains both v1
captures. The v2 original pair agreed on guarded native fields, HUD,
lower-right, toolbar glyphs and lower-pane paint. Its sole exact mismatch
was the upper-map changed-pixel enclosure. Globe run A had no changed
pixels there and run B measured [399,151,421,180]. Map Display run A
measured [399,151,421,180] and run B had no changed pixels there.
These are independent original samples. The source of the changes is
unmeasured.

The v3 exact comparison keeps the clicked controls, guarded opening and
native state, lower-right changed-pixel extent, lower-pane paint and
toolbar glyphs. Each private `measured-branch.json` retains the full
upper-map and lower-left measurements and the full-screen comparison.
Lower-left change presence also stays private. Two fresh original v3 runs
agreed exactly. See the [accepted evidence](classic-compact-map-toolbar.md).

## Private repeat command

Run from the checkout root in the original operator's offline sandbox using
read-only supported inputs and private writable scratch.

```sh
export SMAC_UI_WINDOWS_PYTHON_ROOT=/reference/windows-python
export PYTHONPATH=tools/behavior-tests
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR=/scratch
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-compact-map-toolbar-pilot.json \
  --command 'python3 -m ui.classic_compact_map_toolbar_pilot_original --assets /reference/game --wine /reference/wine/bin/wine --artifacts /scratch/classic-map-toolbar' \
  --output /scratch/classic-compact-map-toolbar.json \
  --timeout 600 --repeat 2 --jobs 1
```

Each branch keeps its privately sampled `opening.png`, `after-click.png`,
`guarded-click.json` and `settled-branch.json` for diagnosing any mismatch. The corresponding
`measured-branch.json` retains the full sampled bounds before projection.
Keep any transient redraw differences with the private evidence.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s tools/behavior-tests -p 'test_classic_compact_map_toolbar*.py'
```
