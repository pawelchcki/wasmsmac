# Original Classic build message across Save and fresh Load

Two fresh original sessions match all ten checkpoints. Immediately before
Save, M paints both lines of the Bunker 118 build announcement. After
Save OK, the original status pane shows faction information. The fresh
Load restores the recorded city, units, terrain and camera at `(30,20)`.
The earlier build lines are absent on the fresh map and after the measured
M click. Both sampled fresh panes have no recorded status rows. The trace
observes the display at those boundaries. Internal message storage and the
point at which it changes remain open.

[Case inputs](cases/classic-compact-message-save-load-pilot.json) ·
[Original observations](observations/smac-gog-classic-compact-message-save-load.json)


This separate case replays the accepted
[Classic I/M route](classic-compact-map-messages-pilot.md) through the intact
MY2170 Scout Patrol build announcement after M. It matches the original cache,
turn seed and accepted I/M checkpoints. The route branches before the popup,
with neither an erase action nor a second event.

The pilot uses the accepted [Classic private file helpers](classic-compact-landmark-save-load-pilot.md).
The independent original Save selector must verify the live initial
TRACE.SAV field, then confirm that End and BackSpace cleared it. Before
Save OK, the pilot verifies the exact painted private `L:\REEF.SAV`
path, the owned Wine mapping and an empty destination. An unfamiliar
selector, path or glyph layout stops there. A fresh original process
receives exactly the byte-verified new file. Its visible REEF.SAV selection
and independent file hash are checked again before the measured Load OK.

At the first supported fresh map and again after clicking the measured M
control, the recorder reads the original camera, central pane, two-line
build caption when verified, and any readable local focus glyphs. It checks
the full accepted world projection and all 1,152 sampled terrain records,
and records the observed paths and exploration flags. Camera and local
focus can differ across Load and are recorded as seen. Caption text and
bounds are compared separately from measured glyph-band paint. A null
reading means the original caption could not be verified in that sample.
The pilot draws no conclusion about unobserved queue contents or
post-load message fate.

The Save/Load portion can be reused after a separately verified erased
pre-save state. This case keeps the accepted intact baseline as its only
input.

## Repeat the original capture

From the checkout root inside the no-network sandbox, mount the accepted
two-run Classic I/M normalized archive and pinned environment read-only.
Use dedicated private scratch for both original instances.

```sh
export SMAC_UI_WINDOWS_PYTHON_ROOT=/reference/windows-python
export PYTHONPATH=tools/behavior-tests
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR=/scratch
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-compact-message-save-load-pilot.json \
  --command 'python3 -m ui.classic_compact_message_save_load_pilot_original --assets /reference/game --wine /reference/wine/bin/wine --prefix-record /reference/classic-compact-map-messages.json --artifacts /scratch/classic-message-persistence' \
  --output /scratch/classic-compact-message-save-load.json --timeout 600 --repeat 2 --jobs 1
```

Check `save-session/intact-after-M.png` and `save-session/save-path.png`,
then `fresh-session/load-selector.png`, `fresh-session/fresh-map.png` and
`fresh-session/fresh-after-M.png`. Unresolved paint or state leaves the
private latest frame and settled prefix for inspection.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s tools/behavior-tests -p 'test_classic_compact*message*pilot.py'
```
