# Private Classic compact Save Cancel and M pilot

This branch uses the accepted [Classic I/M build route](classic-compact-map-messages-pilot.md)
and exact [warm Save archive](classic-compact-message-warm-save.md) to
recreate the original Bunker 118 MY2170 build. It verifies both original
build lines and matches the original Ctrl+S selector checkpoint. The
existing reader measures the live Cancel face and glyph independently of
the OK control. Viewport bounds and input points use physical 800×600
top-left pixels with exclusive right and bottom bounds.

After Ctrl+S, the only click in the selector is the center of the verified
Cancel face. The runner sends no filename input and never clicks Save OK.
It checks that the original selector footer clears, captures the first
settled map, then clicks the measured M face once. Both samples preserve
actual status rows, readable focus glyphs, verified build lines where
present, and a measured tooltip if it matches the supported witness.
Caption comparisons keep text and bounds separate from glyph-band paint.

## Original variation and v3 repeat scope

The initial v1 strict pair was rejected because one first Cancel-return
sample had five faction-information rows and the other had four. A v2 run
then returned a first map with no sampled status rows and stopped at its
four-row guard. The separate [directly observed variants](classic-compact-save-cancel-first-map-variants.md)
preserve all three arrays, including their measured glyph bounds and hashes.
All three samples had no verified Bunker build caption.

The v3 first-map checkpoint binds the cleared selector, the measured M face,
and the unverified build caption, along with exact camera and guarded native
state. It settles those fields independently of the faction-information
paint. It retains the full reading from the qualifying frame in private
`cancelled-map-full-paint.json` and its matching screenshot. No status row
array is included in the exact first-map checkpoint. The complete post-M
checkpoint, including status rows, tooltip, and caption readings, remains
exact. The two v1 originals matched at that complete post-M boundary.

Each checkpoint guards the native camera at the accepted (30,20) anchor,
all seven faction slots, six cities, ten actors, observed paths and exploration
flags, and the 1,152-cell terrain census. The runner hashes every regular file
in the owned private saves tree before Ctrl+S and checks the complete
relative file set and bytes after opening, Cancel and M. Source save bytes
and the original process are independently guarded. Output records relative
filenames and the equality result. It contains no save bytes.

## First private run

From the checkout root, use the parent no-network sandbox, pinned read-only
original inputs and private writable scratch. The checkout already carries the
accepted warm Save archive. Mount the accepted Classic I/M normalized record
read-only at the path passed to the runner.

```sh
export SMAC_UI_WINDOWS_PYTHON_ROOT=/reference/windows-python
export PYTHONPATH=tools/behavior-tests
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR=/scratch
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-compact-message-save-cancel-pilot.json \
  --command 'python3 -m ui.classic_compact_message_save_cancel_pilot_original --assets /reference/game --wine /reference/wine/bin/wine --prefix-record /reference/classic-compact-map-messages.json --artifacts /scratch/classic-save-cancel' \
  --output /scratch/classic-compact-message-save-cancel.json --timeout 600 --repeat 2 --jobs 1
```

Compare private `save-session/save-selector.png`,
`save-session/cancelled-map.png` and `save-session/cancel-after-M.png`.
The private full-paint file preserves the first-map variant in each run.
A failed guard leaves the latest frame and settled prefix in private scratch.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s tools/behavior-tests -p 'test_classic_compact*message*pilot.py'
```

## Accepted repeat pair

The [v3 evidence note](classic-compact-message-save-cancel.md) links the
exact archive and reference tests. The two-run acceptance covers the
qualified first map and the complete post-M repaint. The earlier individual
first-map variants remain in their separate observation file.
