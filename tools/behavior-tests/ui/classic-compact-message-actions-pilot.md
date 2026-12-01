# Original Classic compact build popup Erase and Zoom and Erase

This follow-through takes the accepted two-run
[Classic I/M popup and tooltip trace](classic-compact-map-messages-pilot.md)
as a read-only normalized input. Supply it with `--prefix-record`.
Each branch recreates the original Bunker 118 MY2170 build and compares the
original seed receipts, original build state, I/M switching, exact M
tooltip and all three popup rows and physical glyph bounds against the
accepted results. The accepted Escape action is outside the replay.

Two fresh repetitions reproduce both branches. **Erase Message** closes the
popup and clears the build announcement on the map. **Zoom and Erase** opens
Bunker 118 with the Resource tab selected. The original city OK returns to
the map. Pressing M again leaves the announcement erased in both branches.
The original world and native camera target stay fixed at tile `(30,20)`.
The archive includes five new action checkpoints and eight rechecked entries
from the accepted original prefix across both branches.

[Case inputs](cases/classic-compact-message-actions-pilot.json) ·
[Original observations](observations/smac-gog-classic-compact-message-actions.json)

The branches independently choose **Erase Message** or **Zoom and Erase**. Each verifies that the unique requested live caption sits inside
its measured row paint and clicks its center. The comparison records the
actual input point and the chosen row. The original camera is read before
and after input. The reader measures the resulting target, focus, caption and city tab.

After selection, require that the original popup captions and glyph paint
clear. A supported map result measures the central pane and build lines,
campaign controls, tooltip where verified, and readable local unit and
tile-coordinate glyphs. A supported Bunker 118 city result verifies its
actual tab and measures the OK button. Only that measured OK can return
to the map. A final measured M click records whether the original build
caption is visible again. Unknown surfaces remain unresolved and retain
private frames. Zoom to Message remains separate from this first pilot.

The guard retains the observed seven faction slots, six cities, ten actors,
unit paths, exploration flags and sampled tile state at every checkpoint.
It additionally reads the supported 1,152-cell Classic terrain census,
records its digest, and compares it after each UI input. Native coordinates
and physical 800×600 viewport positions remain separate. The original
private save bytes must remain intact.

## Repeat the original capture

Run from the checkout root in the parent's no-network sandbox, using the
same pinned Classic/Wine/OCR environment as the accepted popup. Mount the
accepted normalized record read-only and use private scratch for saves
and screenshots.

Prepare one private case file per branch so each has a 600-second budget
and runs two independent sessions. Start with Erase Message. Set
`BRANCH=zoom-and-erase` for the second run.

```sh
export SMAC_UI_WINDOWS_PYTHON_ROOT=/reference/windows-python
export PYTHONPATH=tools/behavior-tests
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR=/scratch
BRANCH=erase-message
python3 - "$BRANCH" <<'PY'
import json
from pathlib import Path
import sys
branch = sys.argv[1]
suite = json.loads(Path("tools/behavior-tests/ui/cases/classic-compact-message-actions-pilot.json").read_text())
suite["cases"] = [case for case in suite["cases"] if case["id"] == f"classic-compact-build-{branch}-800"]
assert len(suite["cases"]) == 1
Path(f"/scratch/{branch}-cases.json").write_text(json.dumps(suite))
PY
python3 tools/behavior-tests/compare.py record \
  --cases "/scratch/$BRANCH-cases.json" \
  --command 'python3 -m ui.classic_compact_message_actions_pilot_original --assets /reference/game --wine /reference/wine/bin/wine --prefix-record /reference/classic-compact-map-messages.json --artifacts /scratch/classic-message-action-frames' \
  --output "/scratch/classic-$BRANCH.json" --timeout 600 --repeat 2 --jobs 1
```

Compare private `follow/build-caption-click.png`, `follow/action-result.png`
and `follow/verify-with-M.png`. If a city was recognized, inspect
`follow/city-ok-result.png` too. The matched Classic results remain in the normalized archive.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s tools/behavior-tests -p 'test_classic_compact*message*pilot.py'
```
