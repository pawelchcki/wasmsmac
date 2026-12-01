# Original Classic compact landmark Save and fresh Load

This route binds the accepted two-run BLUE REEF Confirm archive by SHA-256
`30b88fd28f7bbef75c3f130797513bdcee492cfd08ca627bdc94eaf0df97779b` and its
accepted Cancel archive through the original Confirm prefix digest. The
parent supplies both normalized archives byte-for-byte. The pilot recreates
the accepted save fixture, replays the original clicks through Name Landmark,
verifies the live typed draft, clicks the measured OK, and compares the
resulting camera, map paint, terrain and actors to the accepted Confirm stage.
The accepted confirmation measures the BLUE REEF map glyph at
`[399,235,466,244]`. Its reopen proves retention within that session. The new
route branches from first confirmation.

Two fresh repetitions reproduce 20 checkpoints. The original writes its
named map to the private path, creates a fresh original process, and loads
the byte-verified save. The same six cities and nine actors, terrain, and
native camera remain. The first loaded map paints BLUE REEF at
`[399,235,466,244]`. The original Map menu reopens Name Landmark with the
selected BLUE REEF field at `[227,129,299,140]`. The camera is on native tile
`(32,20)` and the transient tile HUD remains unqualified. The Load list's
selected filename is measured at `[282,282,338,291]`.

[Case inputs](cases/classic-compact-landmark-save-load-pilot.json) ·
[Original observations](observations/smac-gog-classic-compact-landmark-save-load.json)

## Private save boundary

The parent reports two original Classic runs reaching the 800×600 Save
selector at the game root. The visible list contains folders including SAVES.
The Save title is clipped. The initial focused filename reads TRACE.SAV in
a field near `[250,294,550,314]`. The reported OK and Cancel faces are near
`[251,320,398,340]` and `[401,320,548,340]`.

After Ctrl+S the pilot verifies the live field, exact initial filename, OK
and Cancel captions, and a visible SAVES folder glyph with its icon. The
readers also require the native camera on (32,20), the accepted world and
terrain. In two original attempts the field appended the path after Ctrl+A.
The pilot now focuses the measured field, sends End and nine ordinary
BackSpace inputs for the verified TRACE.SAV, then captures
`save-field-empty.png`. The empty reader checks the full interior text strip
against the known field palette and allows a thin caret at the left edge.
Any residual glyphs or unfamiliar paint stop the pilot before typing.
Before the game starts it maps `L:\` in the owned Wine prefix to that
instance's private game `saves` directory. The only test path typed is
`L:\REEF.SAV`. A painted match of the full path, a verified live OK face,
a still-valid mapping, and an unoccupied destination are required before
the click. The pilot then requires a nonempty file at exactly that owned path.

## Fresh original Load boundary

A second private game copy and Wine prefix receive exactly one save file,
the byte-verified copy of the just-created REEF.SAV. Use the actual compact
title's measured Load Game focus, then verify the original selected
REEF.SAV row and OK in the actual file selector. The source analogue is the
[frozen compact Classic fresh load](classic-map-viewport.md). The first game
does not supply any process memory to the second.

Two independent originals agreed on the selected row's Navy glyph bounds
`[282,282,338,291]`. The local reader uses `[275,276,345,296]` for exact
filename OCR and a separate narrow Navy measurement region for the glyph
bounds. It requires the measured glyph to lie inside the selected row.
Before Load OK, it also rechecks the fresh directory's unique save and its
byte hash.

Independently verify all observed actors and factions, the terrain census
and the native camera on fresh Load. From the opening Rover camera at
(28,22), the pilot uses the real east context and Move Cursor to Here to
reach (32,20), including its lit tile HUD.

Both parent repeats clicked the verified REEF.SAV Load OK and repainted
BLUE REEF and Bunker 118 at the target camera. The initial local HUD read
UNEXPLORED and (0,0). At the exact witnessed native target camera the pilot
requires the original map repaint, measured Menu face, and exact BLUE REEF
marker. It records any readable transient tile glyphs separately as an
unqualified readout, or an unselected readout if both reported values are
verified. It then tries the original Map → Name Landmark command directly,
using the live mode row and an available command with camera still at (32,20).
An unavailable command or an unresolved or different reopened field stops the
attempt and preserves private diagnostics. The map marker alone does not
establish reopened-field retention.

On the opening-camera route, absence needs both the pre-creation white-pixel
mask in the previously measured label bounds and a blank reopened field.
Direct custom-name table readback remains outside scope.

## Repeat the original capture

Run from the integrated checkout inside the no-network sandbox. Use the
pinned Classic/Wine/OCR environment and clean read-only inputs from Confirm.
Mount both accepted normalized archives read-only and use dedicated writable
scratch for Wine, saves, screenshots and attempted records.

```sh
export SMAC_UI_WINDOWS_PYTHON_ROOT=/reference/windows-python
export PYTHONPATH=tools/behavior-tests
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR=/scratch
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-compact-landmark-save-load-pilot.json \
  --command 'python3 -m ui.classic_compact_landmark_save_load_pilot_original --assets /reference/game --wine /reference/wine/bin/wine --cancel-record /reference/landmark-cancel.json --confirm-record /reference/landmark-confirm.json --artifacts /scratch/landmark-persistence-frames' \
  --output /scratch/classic-compact-landmark-save-load-pilot.json \
  --timeout 600 --repeat 2 --jobs 1
```

Check `save-session/save-field-empty.png` before `save-session/save-path.png`
and `save-session/saved-map.png`.
Then inspect `fresh-session/fresh-load-selector.png`,
`fresh-session/fresh-target-tile.png` and
`fresh-session/fresh-reopened-name.png`. If a layout differs, keep the
diagnostic frame private and leave that stage unresolved.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s tools/behavior-tests -p 'test_classic_compact*landmark*pilot.py'
```

Two independent original runs calibrated the typed path paint. The verifier
checks the Blue drive, colon and backslash strokes on Navy in the exact
`[250,294,550,314]` field. It reads `REEF.SAV` by three-scale OCR using
only Blue in `[266,298,326,312]`. It rejects extra paint outside the
measured text span except for the optional caret column at x326.
An unreadable, altered or concatenated path still stops before OK.
Two original attempts wrote a nonempty file at the verified private path
and copied it byte-for-byte into a fresh process's private save directory.
They then clicked verified Load OK and observed the repainted map marker.
The full native matcher and exact reopened-field result await repetition.
