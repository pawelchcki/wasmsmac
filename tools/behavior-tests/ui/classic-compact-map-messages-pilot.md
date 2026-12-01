# Original Classic compact I and M message window

The [ledger](../original-trace-coverage.md) records Alien Crossfire's compact
Message Window, including I and M switching, build-caption navigation and
erasure. The [Classic wide gameplay menu trace](classic-menu-modes.md)
measures the HQ row Zoom to Base Messages. It leaves that command's effect
open. The [Classic compact map trace](classic-map-viewport.md) measures the
physical I and M faces. The pilot uses those glyph labels and geometry while
leaving the controls' Classic behavior to the original run.

Two fresh original runs match all five checkpoints. I clears the painted
Scout Patrol announcement. M restores it and displays the original tooltip
“Show events which have occurred this turn” at `[402,404,640,418]`. It covers
part of TURN COMPLETE. Clicking the announcement opens **Zoom to message**,
**Erase message** and **Zoom and Erase**. Escape closes those three options,
leaves both announcement lines in place, and the tooltip remains painted.
The camera and recorded native world stay fixed across those inputs.

[Case inputs](cases/classic-compact-map-messages-pilot.json) ·
[Original observations](observations/smac-gog-classic-compact-map-messages.json)

## Original setup and inputs

Replay the [Classic mineral cache](classic-mineral-cache-viewport.md) and
the accepted [Scout Patrol completion](classic-mineral-completion-viewport.md)
through `new-scout-selected`. The real Explore and End Turn actions retain
both original seed receipts. The route reaches MY2170 with Bunker 118
at native (30,20), Scout Patrol in slot 9, and the painted Governor build
announcement. It stops before the accepted case's next-city inspection.

| Frozen physical 800×600 element | Bounds |
| --- | --- |
| M face | `[511,418,531,438]` |
| I face | `[511,486,531,506]` |
| Central status pane | `[265,413,502,510]` |
| Build announcement, first painted row | `[293,420,492,429]` |
| Build announcement, second painted row | `[293,434,326,443]` |

Coordinates are top-left physical viewport pixels with exclusive right and
bottom edges. Verify the baseline announcement and live faces. Click I, then
the measured M face. Record the status-pane frame, text-colored bands with
glyph bounds and OCR where readable, campaign controls and unchanged native
state. OCR failures retain measured ink bounds and hashes without a guessed
caption. The pilot guards the accepted seven faction slots, six cities, ten
units, sampled native tiles, waypoints, exploration flags and camera through
the probe.

The parent reports two original Classic runs where I cleared the caption and M
restored both lines. A primary click on the build caption opened **Zoom to
Message**, **Erase Message**, and **Zoom and Erase**, in that order. The
pilot requires all three live captions and surrounding face paint before
trying Escape. It sends no navigation or erasure choice.

Both originals dismissed the popup and retained the build caption. Later
repeats verified that an M tooltip persists after pointer parking at (10,10).
Its exact frame is `[402,404,640,418]` and its glyphs are
`[406,407,636,416]`. The caption reads “Show events which have occurred this
turn”. One earlier frame after M still showed the I tooltip, “Show general
useful information”.

The normalized after-M stage requires the measured M tooltip and restored
build lines. The settled Escape stage allows the same tooltip if observed.
The reader compares the still-exposed orange TURN COMPLETE glyph pixels to
the clear baseline, and records the measured visible bounds and tooltip
obstruction. It never uses the covered portion for OCR. Dismissal requires the
popup captions and their measured glyph paint to clear and the two build
lines to match the baseline. The tooltip can remain. A private single-frame
sample after Escape is separate from the repeat-matched result and establishes
no latency.

## Repeat the original capture

Run from the checkout root within the no-network sandbox, using clean
read-only inputs and dedicated private writable scratch. The inherited
driver uses the pinned [original environment](../state_trace/ai-opening-contract.md#capture)
and creates private game copies, Wine prefixes and displays.

```sh
export SMAC_UI_WINDOWS_PYTHON_ROOT=/reference/windows-python
export PYTHONPATH=tools/behavior-tests
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR=/scratch
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-compact-map-messages-pilot.json \
  --command 'python3 -m ui.classic_compact_map_messages_pilot_original --assets /reference/game --wine /reference/wine/bin/wine --artifacts /scratch/classic-map-m-frames' \
  --output /scratch/classic-compact-map-messages-pilot.json \
  --timeout 600 --repeat 2 --jobs 1
```

Compare private `follow/before-buttons.png`, `follow/after-I.png` and
`follow/after-M.png`. If the optional caption click is reached, inspect
`follow/build-caption-click.png` and `follow/popup-escape.png`. A failed guard
keeps the latest frame and completed observations private. The normalized dismissal check with tooltip-aware reading awaits the rerun.
The optional `popup-escape-tooltip-sample.json` stays private and separate
from the repeat-matched output.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s tools/behavior-tests -p 'test_classic_compact_map_messages_pilot.py'
```
