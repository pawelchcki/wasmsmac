# Original Classic landmark confirmation and readback at 800×600

Two fresh original Classic sessions matched at thirteen checkpoints. Each
reproduces the archived Name Landmark route to the unoccupied Ocean Shelf
tile `(32,20)`. The recorder verifies a blank field, enters the declared
test label `BLUE REEF`, and reads the original draft at `[227,129,299,140]`.

The original OK control at `(288,169)` applies the name. The map paints
`BLUE REEF` at `[399,235,466,244]` with the original camera still on the same
tile. Reopening Name Landmark shows the same selected value at
`[227,129,299,140]`. Cancel closes that dialog and leaves the painted label.
The original all-faction world, measured terrain, and camera projections
agree at the corresponding checkpoints. Save and fresh Load Game
persistence is a separate observation still open.

[Declared case](cases/classic-compact-name-landmark-confirm-pilot.json) ·
[Recorder](classic_compact_name_landmark_confirm_pilot_original.py) ·
[Original observations](observations/smac-gog-classic-compact-name-landmark-confirm.json) ·
[Asset-free checks](../test_classic_compact_name_landmark_confirm_pilot.py)

## Re-record

Use the pinned Classic and Wine runtime and owner-only temporary storage.
The recorder requires the exact original Cancel archive before driving a
new original session. Raw screenshots and game files stay private.

```sh
export SMAC_UI_WINDOWS_PYTHON_ROOT=/reference/windows-python
export PYTHONPATH=tools/behavior-tests
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR=/scratch
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-compact-name-landmark-confirm-pilot.json \
  --command 'python3 -m ui.classic_compact_name_landmark_confirm_pilot_original --assets /reference/game --wine /reference/wine/bin/wine --artifacts /scratch/classic-landmark-frames --prefix-record tools/behavior-tests/ui/observations/smac-gog-classic-compact-name-landmark-cancel.json' \
  --output /scratch/classic-compact-name-landmark-confirm.json \
  --timeout 600 --repeat 2 --jobs 1
```
