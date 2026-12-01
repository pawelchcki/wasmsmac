# Private Classic compact overwrite acceptance and fresh Load pilot

This separate case binds the exact [accepted refusal archive](classic-compact-save-overwrite-refusal.md)
through the first written disposable save. It reuses the accepted original
Bunker 118 MY2170 build, I/M branch, first Save selector, verified empty field,
exact typed `L:\REEF.SAV`, and dedicated mapping. The first target has to be
absent before the original Save OK. Existing source copies remain guarded.

## Guarded second save

Before opening Save again, ordinary Z must visibly leave the original map
active and produce the native Zoom In witness from the
[Classic camera route](classic-map-camera.md). The measured zoom factor
changes from 0 to 2, the pitch from 96×48 to 112×56, and the target remains
on the same native tile. The new origin and all actual camera fields are
recorded. The world, paths and terrain are verified after the original key
and subsequent UI operations. This is a camera-only differentiator.

The recorder preserves the original reopened field paint privately, verifies
an empty confirmed field, then re-enters the exact painted owned absolute
path. The second selector must match the accepted refusal submit paint and
point. Before accepting the warning, it independently checks that the
private mapping and seed bytes still match. The live warning must match the
accepted title, explicit absolute-path prompt, and both measured button
faces and glyphs. The prompt is
`L:\REEF.SAV ALREADY EXISTS. OVERWRITE?` at `[277,125,515,138]`.
The two faces are OK `[239,149,397,169]` and Cancel
`[401,149,559,169]`. Only the verified original warning OK is clicked.
The pilot has no path to a user or installed save.

The first returned original map must still exhibit the verified changed
camera. The pilot measures whether the file bytes changed. Per-run hashes
and full map samples are kept in private scratch.

## Independent Load

A fresh owned original process receives only the byte-verified result file.
It selects the calibrated REEF.SAV row using the genuine title Load route,
rechecks file uniqueness and digest, and clicks the measured original Load
OK. The new map records the actual native camera, HUD focus and all guarded
world fields. All seven factual owner slots, actors, city coordinates and the
1,152-cell terrain census are checked. The comparison reports whether the
loaded camera matches the first camera, second camera, or neither. If Load
resets or otherwise changes the camera, the route leaves second-camera
persistence unresolved even when the file hash changed. A guard failure
leaves private diagnostics and no repeat-backed reference.

## First private run

Run from the checkout root inside the parent operator's no-network sandbox.
Use clean read-only inputs, the pinned Classic/Wine/OCR environment, the
accepted normalized I/M prefix and private writable scratch. The checkout
contains the byte-verified refusal archive.

```sh
export SMAC_UI_WINDOWS_PYTHON_ROOT=/reference/windows-python
export PYTHONPATH=tools/behavior-tests
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR=/scratch
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-compact-save-overwrite-acceptance-pilot.json \
  --command 'python3 -m ui.classic_compact_save_overwrite_acceptance_pilot_original --assets /reference/game --wine /reference/wine/bin/wine --prefix-record /reference/classic-compact-map-messages.json --artifacts /scratch/classic-overwrite-acceptance' \
  --output /scratch/classic-compact-save-overwrite-acceptance.json \
  --timeout 600 --repeat 2 --jobs 1
```

Check `save-session/zoomed-before-overwrite.png`,
`save-session/overwrite-warning.png`, `save-session/overwrite-return.png`
and `fresh-session/fresh-loaded-map.png`. The real compact acceptance
and fresh camera outcome await original execution.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s tools/behavior-tests -p 'test_classic*save*overwrite*.py'
```

## Accepted repeat pair

The [evidence note](classic-compact-save-overwrite-acceptance.md) links the
exact archive and reference assertions. Both originals kept the changed
zoom in the saving process. Fresh Load of the byte-verified second file
matched the first camera. The observation does not identify what was
serialized.
