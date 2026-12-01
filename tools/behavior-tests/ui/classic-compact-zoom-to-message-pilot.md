# Original Classic compact Zoom to Message

Two fresh original sessions match all seven checkpoints. Zoom to Message
opens Bunker 118 at native tile `(30,20)`. The original OK returns to the
map. Both original build lines retain the same text and measured bounds,
and M shows them afterward. The native actor and terrain readback and
camera target agree throughout. The archive adds three action checkpoints
and rechecks the four accepted message-prefix stages.

[Case inputs](cases/classic-compact-zoom-to-message-pilot.json) ·
[Original observations](observations/smac-gog-classic-compact-zoom-to-message.json)


Separate branch of the [guarded message action capture](classic-compact-message-actions-pilot.md).
The parent has verified Erase Message and Zoom and Erase in two fresh Classic
runs each. Those results do not set a Zoom to Message outcome.

The runner independently recreates the accepted MY2170 Bunker 118 build,
checks seed receipts, and matches the accepted I/M tooltip and all three popup
rows. It clicks the center of the live **Zoom to Message** glyph after checking
that the glyph lies inside the measured row face. It records the actual popup
dismissal, camera coordinates, and visible result. If Bunker 118 is recognized,
it reads the actual city tab and uses only the measured OK control. After
returning to a verified map, it presses the measured M control and records
the caption paint again. Unknown surfaces stop with private diagnostics.

The trace distinguishes live native camera, world, all-faction actor records,
unit paths and the 1,152-cell terrain census from painted HUD focus. The map
reader retains readable tile coordinates and unit caption. There is no
verified direct Classic message-queue or selected-unit pointer in this route.
Caption readback reports OCR and bounds separately from matching live glyph
band hashes. The reader does not infer a hidden retained event from text.

## Repeat the original capture

From the checkout root inside the no-network sandbox, mount the accepted
two-run **Classic I/M** normalized archive read-only. Use the same pinned
Classic, Wine, OCR, and private scratch setup as the accepted branch.

```sh
export SMAC_UI_WINDOWS_PYTHON_ROOT=/reference/windows-python
export PYTHONPATH=tools/behavior-tests
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR=/scratch
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-compact-zoom-to-message-pilot.json \
  --command 'python3 -m ui.classic_compact_zoom_to_message_pilot_original --assets /reference/game --wine /reference/wine/bin/wine --prefix-record /reference/classic-compact-map-messages.json --artifacts /scratch/classic-zoom-to-message' \
  --output /scratch/classic-compact-zoom-to-message.json --timeout 600 --repeat 2 --jobs 1
```

Inspect `follow/build-caption-click.png`, `follow/action-result.png` and
`follow/verify-with-M.png`, plus `follow/city-ok-result.png` if reached.
The matched city, return, and caption observations are in the normalized archive.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s tools/behavior-tests -p 'test_classic_compact*message*pilot.py'
```
