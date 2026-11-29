# Original Alien Crossfire compact build notice navigation

Both 800×600 paths replay 14 frozen original checkpoints through the MY2108 Formers build at Gaia’s Landing. The new Former is present at `(19,67)` and the city starts Colony Pod as its active project. The route pans to `(21,67)`, uses the registered Information and Message buttons, and opens the actual action menu from the visible build notice. [Original timed Hold and natural build](crossfire-hold-ten.md)

| Original element | Measured position |
| --- | --- |
| Message button | `[511,418,531,438]` |
| Information button | `[511,486,531,506]` |
| Build caption in the Message Window | `[445,420,477,429]` |
| Zoom to Message caption | `[473,429,573,440]` |
| Zoom and Erase caption | `[473,457,564,466]` |
| Gaia’s Landing city title | `[317,424,481,442]` |
| Current Colony Pod caption | `[32,475,108,484]` |

Both choices return the camera to `(19,67)` and open the same native city window. Its registered controls, title, current project and painted city controls are indexed. The map HUD buttons are hidden while the city is visible, and return when Escape closes it. Zoom to Message keeps the original build event available. Zoom and Erase clears it, including after the Message button is pressed again. The source actors, terrain and city records agree across the routes. The popup partially covers the underlying caption, so its visible fragment is tagged as clipped.

The trace covers eight new checkpoints per choice, one original event and the measured city and map transition. Other event types, list ordering, multiple-message retention and transient tooltip timing remain open. Captured images and raw runtime outputs stay private.

[Declared cases](cases/crossfire-compact-build-notice.json) · [Paired observations](observations/smacx-gog-2.0-crossfire-compact-build-notice.json) · [Tests](../test_crossfire_compact_build_notice.py)

Run from the repository root. [Original capture environment](../README.md#capture-or-compare-with-the-original)

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-compact-build-notice.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_compact_build_notice_original.py --assets /path/to/smac-assets --wine /path/to/wine --artifacts /tmp/original-build-notice' \
  --output /tmp/smacx-gog-2.0-crossfire-compact-build-notice.json \
  --timeout 600 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_crossfire_compact_build_notice
```
