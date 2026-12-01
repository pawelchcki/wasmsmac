# Original Classic Drone Riot Details through Continue

Two fresh original Classic sessions matched at twelve checkpoints on a
physical 800×600 display. The scenario reloads the same original Conquer
checkpoint, opens Help → Drone Riot Details, and follows seven original
Continue actions. Six new guide panels appear. The seventh Continue ends
the tour and exposes the city controls. City OK then returns to the map.

[Declared case](cases/classic-compact-drone-riot-continue-pilot.json) ·
[Recorder](classic_compact_drone_riot_continue_pilot_original.py) ·
[Original observations](observations/smac-gog-classic-compact-drone-riot-continue.json) ·
[Asset-free checks](../test_classic_compact_drone_riot_continue_pilot.py)

## Measured pages

The first page overlays Sparta Command at native tile (22,26). Continue
has face `[24,179,222,199]` and input `(123,189)`. The later guides discuss
garrison Police, Nerve Stapling, and Psych allocation. Those topics describe
what the original Help says. The run exercises the actual tutorial controls.

| After Continue | Original painted guide bounds |
| --- | --- |
| 1 | `[12,77,437,270]` |
| 2 | `[362,67,787,175]` |
| 3 | `[12,76,437,218]` |
| 4 | `[12,67,437,209]` |
| 5 | `[12,428,437,587]` |
| 6 | `[462,462,787,587]` |

Bounds use client pixels with a top-left origin and exclusive right and
bottom edges. The recorder measures the outline rails, text lines, footer
faces, verified city tab labels and focus, and the original camera. The last
guide points at the Psych tab while the measured Resource tab retains its
selection. Unreadable glyphs remain marked unavailable. The native world
projection agrees throughout, and the private original saves retain their
bytes.

## Re-record

Use the pinned Classic and Wine runtime and owner-only temporary storage.
The recorder verifies each actual screen before using its next action.
Incomplete attempts retain private last frames and never enter the accepted
reference file.

```sh
export SMAC_UI_WINDOWS_PYTHON_ROOT=/reference/windows-python
export PYTHONPATH=tools/behavior-tests
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR=/scratch
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-compact-drone-riot-continue-pilot.json \
  --command 'python3 -m ui.classic_compact_drone_riot_continue_pilot_original --assets /reference/game --wine /reference/wine/bin/wine --artifacts /scratch/drone-riot-continue-frames' \
  --output /scratch/classic-compact-drone-riot-continue.json \
  --timeout 600 --repeat 2 --jobs 1
```
