# Private Classic compact overwrite refusal

This independent 800×600 pilot replays the accepted
[Classic I/M](classic-compact-map-messages-pilot.md) and
[warm Save](classic-compact-message-warm-save.md) traces exactly through the
first verified path entry. It then clicks the original Save OK and reads the
returned map. It creates one new nonempty file at the uniquely empty
`L:\REEF.SAV` destination in the owned Wine game saves. The first Save uses
the already measured empty-field and exact path paint, private drive mapping,
and unoccupied destination guards. All actions use original controls.
An earlier original seed attempt wrote the file and passed the native guards.
It was rejected because the returned map paint differed from the warm archive.
This pilot qualifies that seed frame through the ordinary map reader, the
measured I and M controls, the unchanged native camera and state, and the
nonempty dedicated file with stable bytes. It retains the full actual paint
in private `saved-map-full-paint.json`. Transient row paint is outside the
exact seed checkpoint.

In the same original process the pilot opens Save again and independently
measures the field, OK and Cancel footer, file list, and icon paint. A
parent run reached this selector with Blue prefill paint in
`[250,294,550,316]`. The OCR read REEF.SAY, with measured mask bounds
`[250,297,550,314]` and SHA-256
`c2368820ad19074e3d5af457be261021607001907423af0aa48f2cf616a1182d`.
A later original pair had the same reopened field geometry and selector
anchors, with REEF.SAY in one OCR reading and no available OCR in the other,
and different Blue mask hashes. Both proceeded through the exact warning
and refusal. The revised exact reopened checkpoint keeps the path identity
unresolved and the measured geometry and selector anchors. It excludes only
the two witnessed unresolved prefill readings and their mask hashes. Full
paint for each session is retained in private `reopened-save-full-paint.json`.
The return prefill has its separate, narrower hash-only qualification below.
The pilot focuses the verified field, sends End and a bounded BackSpace series,
then verifies the full field is empty before entering the same absolute path. It verifies the identical mapped file and existing
bytes before submitting the original Save selector. This submit is to reach
the original refusal warning. The pilot has no input path for accepting a
warning.

The [wider Classic overwrite trace](classic-save-overwrite.md) measured the
Warning and same-file overwrite prompt, with separate OK and Cancel faces.
The compact pilot measures the newly painted warning shell against the live
second selector and verifies the actual title and same-file prompt. It
measures the two live aligned button faces and captions. It accepts a
verified original OK/Cancel or Yes/No pair. It clicks only the negative face
in a recognized pair.

Two parent original runs measured the same prompt and controls. The prompt
`L:\REEF.SAV ALREADY EXISTS. OVERWRITE?` painted at `[277,125,515,138]`.
OK painted at `[239,149,397,169]`, Cancel at `[401,149,559,169]`, and the
actual refusal click was `(480,159)`. Both returned to the original Save
selector and preserved the dedicated file and native state.

The next settled result records the actual returned Save selector or map.
If the selector remains, no further click is sent. An obscured caption,
unrecognized warning or unresolved return leaves private diagnostics.
The native camera, recorded state for all seven factions, six cities and
ten actors, paths, exploration flags and 1,152-cell terrain census stay
guarded through the warning and refusal. Both source saves must remain
unchanged. The private hash receipt compares the dedicated save before
and after refusal. The repeat record includes the byte-equality result
while per-session hashes stay private.

The initial exact pair differed only in the unreadable return prefill's
Blue mask hash. Both measured `[250,294,550,314]`, reading unavailable,
with unresolved path identity. The two hashes were
`47c480fe23668b14fc6941c81ec21de607331206355d8a0f138151a0346a879b` and
`215d5213c560ba4e9d13e4bd0f2c0e3490b370d1a180dbdadfbc7b12dd93cf9f`.
The revised exact checkpoint omits only that mask hash at the observed
geometry and reading state. The recorder keeps the full original reading
with the mask in private `refusal-return-full-paint.json`. All remaining
return data, warning paint, input, and native state still compare exactly.

## First private run

From the checkout root in the parent's no-network sandbox, mount the
accepted normalized I/M archive and original inputs read-only. Use private
scratch for saves, screenshots and attempted observations.

```sh
export SMAC_UI_WINDOWS_PYTHON_ROOT=/reference/windows-python
export PYTHONPATH=tools/behavior-tests
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR=/scratch
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-compact-save-overwrite-refusal-pilot.json \
  --command 'python3 -m ui.classic_compact_save_overwrite_refusal_pilot_original --assets /reference/game --wine /reference/wine/bin/wine --prefix-record /reference/classic-compact-map-messages.json --artifacts /scratch/classic-overwrite-refusal' \
  --output /scratch/classic-compact-save-overwrite-refusal.json --timeout 600 --repeat 2 --jobs 1
```

Inspect the private `save-session/second-save-path.png`,
`save-session/overwrite-warning.png`, `save-session/refusal-return.png`,
and `private-save-hashes.json`.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s tools/behavior-tests -p 'test_classic*save*overwrite*.py'
```

## Accepted repeat pair

The [evidence note](classic-compact-save-overwrite-refusal.md) links the exact
archive and asset-free assertions. Two fresh original sessions agree on the
verified warning, Cancel click, returned selector and unchanged file. The
full individual prefill diagnostics remain private.
