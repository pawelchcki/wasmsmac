# Original Alien Crossfire compact Landmark proximity and slot compaction

Two fresh original 800×600 sessions repeat the 19 checkpoints of the naming route and continue with the original Map menu. Opening Name Landmark from adjacent tile `(22,66)` selects the existing Trace Peak text. Confirming Trace Hollow changes slot 0 on its original map tile `(21,67)`. Opening Name Landmark from the farther tile `(16,68)` presents a blank field and confirming Trace Basin adds slot 1. [Initial naming route](crossfire-compact-landmark.md)

| Measured map frame | Trace Hollow | Trace Basin |
| --- | --- | --- |
| Adjacent rename, camera `(22,66)` | Slot 0, `[337,259,433,268]` | |
| Two labels, camera `(16,68)` | Slot 0, `[625,211,721,220]` | Slot 1, `[393,235,473,244]` |
| Return to the first tile, camera `(21,67)` | Slot 0, `[385,235,481,244]` | Slot 1, `[153,259,233,268]` |
| After erasing Trace Hollow | | Slot 0, `[153,259,233,268]` |

The source landmark and the second tile are visible in the original opening. The recording keeps the camera and native cursor separate from the label's anchored tile. It follows the naming dialogs, confirmation focus and all map changes across 19 new checkpoints. Underlying actors, the seven factions, relations and all 1,600 tiles are guarded. The recorded coordinates establish the tested adjacent and farther cases. The full proximity rule, multiple neighboring matches and Save/Load remain open. Screenshots and original saves stay private.

[Declared case](cases/crossfire-compact-landmark-proximity.json) · [Paired observations](observations/smacx-gog-2.0-crossfire-compact-landmark-proximity.json) · [Tests](../test_crossfire_compact_landmark_proximity.py)

Run from the repository root. [Original capture environment](../README.md#capture-or-compare-with-the-original)

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-compact-landmark-proximity.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_compact_landmark_proximity_original.py --assets /path/to/smac-assets --wine /path/to/wine --artifacts /tmp/original-compact-landmark-proximity' \
  --output /tmp/smacx-gog-2.0-crossfire-compact-landmark-proximity.json \
  --timeout 600 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_crossfire_compact_landmark_proximity
```
