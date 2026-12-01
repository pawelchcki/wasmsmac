# Private Classic compact warm Save message pilot

The accepted [intact-message Save and fresh Load route](classic-compact-message-save-load-pilot.md)
measured the original build announcement before Save and faction information
on the first map after Save OK. Fresh Load and a fresh M click both had
empty sampled status rows. This branch checks a different boundary. It clicks
the measured M face on the first settled map after the same Save OK, in
the original saving process.

The runner requires the accepted I/M and Save/Load normalized archives. It
compares the real source save, cache and original turn, then binds every
accepted Save checkpoint through the post-OK map. It reuses the measured
empty-field and exact `L:\REEF.SAV` paint checks, verifies the dedicated
mapping to private game saves, and confirms the destination is unoccupied
before OK. After the post-save map settles it sends only the one measured M
click. It verifies the process is still the same and all private save bytes
are preserved after M.

The resulting map records the actual status rows, readable focus glyphs,
tooltip and any qualified TURN COMPLETE paint. The status mode is classified
only when the build lines or a known information sample match. Unknown
rows remain unqualified. Comparisons retain both build-line readings and
glyph-band evidence. The native camera, full all-faction world projection,
paths, exploration flags and 1,152-cell terrain census remain guarded.
The warm post-save caption outcome is open.

## First private run

From the checkout root in the parent's no-network sandbox, mount the
accepted normalized archives and the pinned original inputs read-only.
Use private scratch for both save bytes and captures.

```sh
export SMAC_UI_WINDOWS_PYTHON_ROOT=/reference/windows-python
export PYTHONPATH=tools/behavior-tests
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR=/scratch
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-compact-message-warm-save-pilot.json \
  --command 'python3 -m ui.classic_compact_message_warm_save_pilot_original --assets /reference/game --wine /reference/wine/bin/wine --prefix-record /reference/classic-compact-map-messages.json --save-prefix-record /reference/classic-compact-message-save-load.json --artifacts /scratch/classic-warm-save' \
  --output /scratch/classic-compact-message-warm-save.json --timeout 600 --repeat 2 --jobs 1
```

Compare private `save-session/intact-after-M.png`,
`save-session/saved-map.png` and `save-session/warm-after-M.png`.
Unresolved paint leaves private diagnostics at the relevant checkpoint.
If the settled saved-map checkpoint differs from the accepted normalized
checkpoint, the run writes `mismatched-checkpoint.json` in its private run
directory and stops before M. The diagnostic contains exact differing
field paths and values, including missing fields. Earlier rejections and
successful matches do not create this file.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s tools/behavior-tests -p 'test_classic_compact*message*pilot.py'
```

## Accepted repeat pair

The [evidence note](classic-compact-message-warm-save.md) and
[exact normalized archive](observations/smac-gog-classic-compact-message-warm-save.json)
are ready for integration. The repeat pair confirms the warm repaint and
leaves the earlier private saved-map rejection outside the accepted archive.
