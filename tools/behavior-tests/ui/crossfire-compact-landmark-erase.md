# Original Alien Crossfire compact Erase Landmark

Two fresh 800×600 original sessions replay all 19 checkpoints of the [Landmark naming and renaming route](crossfire-compact-landmark.md). Each then opens the original Map cascade from View mode, chooses Erase Landmark, declines at the default No, and reopens it. Selecting Yes leaves the native landmark intact until Enter confirms the focused choice. The marker at (21,67) and its white map caption disappear after that commitment. The original ledger, unit positions, bases, faction relationships and all 1,600 map tiles are guarded through both actions.

| Original element | Bounds or position |
| --- | --- |
| Map cascade frame with 24 rows | `[139,247,390,585]` |
| Erase Landmark caption | `[151,503,242,512]` |
| Erase Landmark shortcut | `[314,503,378,512]` |
| Operations Director caption | `[316,98,480,108]` |
| Trace Peak confirmation question | `[181,125,398,136]` |
| No and Yes choice faces | `[180,147,617,166]` and `[180,169,617,188]` |
| Confirmation OK button face | `[180,197,617,217]` |
| Map label after No | `[395,235,470,244]` |
| Native landmark | Slot 0 at `(21,67)` until Yes is confirmed |

The 11 new checkpoints expose 293 half-open viewport rectangles and 76 map points. The menu readback includes every caption, shortcut, separator and highlight in the observed cascade. Its rendered shortcut strings are verified independently of the action used. The confirmation message is bound to the original painted glyph shape and to the native landmark name. The recording covers one named location, one No-to-Yes route and the settled redraw. Erasure with multiple landmarks, activating the menu on an empty tile and persistence across Save and Load are outside this route. Original scenery, screenshots and raw logs remain private.

[Declared case](cases/crossfire-compact-landmark-erase.json) · [Paired observations](observations/smacx-gog-2.0-crossfire-compact-landmark-erase.json) · [Tests](../test_crossfire_compact_landmark_erase.py)

Run from the repository root with the [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-compact-landmark-erase.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_compact_landmark_erase_original.py --assets /path/to/smac-assets --wine /path/to/wine --artifacts /tmp/original-compact-landmark-erase' \
  --output /tmp/smacx-gog-2.0-crossfire-compact-landmark-erase.json \
  --timeout 600 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_crossfire_compact_landmark_erase
```
