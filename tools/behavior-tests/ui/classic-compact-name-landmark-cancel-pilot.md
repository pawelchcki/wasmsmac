# Original Classic Name Landmark and Cancel at 800×600

Two fresh original Classic sessions matched at eight checkpoints. Each
restores the original Conquer map and moves the original view cursor to
Ocean Shelf at native tile `(32,20)`. The unoccupied tile and original
camera agree with the recorded tile-info route.

The original Map cascade opens at `[139,248,390,584]`. Its visible Name
Landmark face occupies `[139,486,390,500]`. Activating that row opens the
original Enter Name for Landmark dialog. The caption pixels occupy
`[295,98,501,108]`. The recorder measures the Name field frame
`[176,122,622,151]`, both button faces, and their original glyphs.

Cancel at `(510,169)` returns to the same viewport and keeps the original
camera target. The measured state of all seven factions, six cities,
nine actors, and the 1,152 native terrain records agrees throughout. The
field's text and the native custom-name table remain open observations.

[Declared case](cases/classic-compact-name-landmark-cancel-pilot.json) ·
[Recorder](classic_compact_name_landmark_cancel_pilot_original.py) ·
[Original observations](observations/smac-gog-classic-compact-name-landmark-cancel.json) ·
[Asset-free checks](../test_classic_compact_name_landmark_cancel_pilot.py)

## Re-record

Use the pinned original Classic and Wine runtime and owner-only temporary
storage. Screenshots, saved game data and raw native evidence stay private.

```sh
export SMAC_UI_WINDOWS_PYTHON_ROOT=/reference/windows-python
export PYTHONPATH=tools/behavior-tests
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR=/scratch
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-compact-name-landmark-cancel-pilot.json \
  --command 'python3 -m ui.classic_compact_name_landmark_cancel_pilot_original --assets /reference/game --wine /reference/wine/bin/wine --artifacts /scratch/classic-landmark-frames' \
  --output /scratch/classic-compact-name-landmark-cancel.json \
  --timeout 600 --repeat 2 --jobs 1
```
