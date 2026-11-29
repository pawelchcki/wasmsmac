# Original Alien Crossfire selection beside two landmarks

Two original 800×600 routes place the same two landmarks in opposite orders. Trace Peak is at `(21,67)` and Trace Basin is at `(18,66)`. Both routes center the original View cursor at `(20,66)`, a neighbor of both tiles. At that shared position, Name Landmark prefills and selects Trace Peak. Cancel preserves the table. The original Erase Landmark prompt also names Trace Peak, and confirming Yes removes it in both placement orders.

| Original placement order | Shared cursor | Entry prefilled and erased | Survivor after erasure |
| --- | --- | --- | --- |
| East, then west | `(20,66)` | Trace Peak from slot 0 | Trace Basin compacts from slot 1 to 0 |
| West, then east | `(20,66)` | Trace Peak from slot 1 | Trace Basin stays in slot 0 |

At the shared camera position, the visible Trace Peak caption is `[443,259,518,268]`. Trace Basin is `[297,235,377,244]` before and after erasing Trace Peak. The record also captures the Map cascade with all 24 rows, the original prefilled name, dialog frames, focus and controls, all visible landmark captions and their anchored native tiles. Each route adds 22 checkpoints and verifies the original world opening, all seven factions, all actors, the 1,600 terrain records and relationships throughout.

The observed priority is specific to these two tiles and this cursor. Other orientations, greater distances and more than two neighboring entries remain open. Captured images and private original artifacts stay in the capture storage.

[Declared cases](cases/crossfire-compact-landmark-neighbors.json) · [Paired observations](observations/smacx-gog-2.0-crossfire-compact-landmark-neighbors.json) · [Tests](../test_crossfire_compact_landmark_neighbors.py)

Run from the repository root. [Original capture environment](../README.md#capture-or-compare-with-the-original)

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-compact-landmark-neighbors.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_compact_landmark_neighbors_original.py --assets /path/to/smac-assets --wine /path/to/wine --artifacts /tmp/original-landmark-neighbors' \
  --output /tmp/smacx-gog-2.0-crossfire-compact-landmark-neighbors.json \
  --timeout 600 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_crossfire_compact_landmark_neighbors
```
