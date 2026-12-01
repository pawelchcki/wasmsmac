# Original Classic compact left/right minimap recenter

Two independent original Classic runs agreed exactly at physical 800×600
under Wine 11.20. The [normalized archive](observations/smac-gog-classic-compact-minimap-recenter.json)
has SHA-256 `14be6aff9eab15022eb8e731dd2a0092bf1d06a834c67ec5f534039baa224630`.

| Settled sample | Physical left click | Native target tile | Native top-left tile |
| --- | --- | --- | --- |
| Opening | — | (28,22) | (19,13) |
| West minimap paint | (652,497) | (18,26) | (9,17) |
| East minimap paint | (713,489) | (33,23) | (24,14) |

The two clicks came from separate local strokes along the same minimap
terrain edges. The terrain paint bounds [651,468,715,503] stayed constant.
The opening sample had no qualifying long white strokes. The west and east
samples painted four measured strokes each, with respective enclosing
rectangles [615,478,687,511] and [675,472,747,505] in half-open physical pixels.
The native signed pixel origin remained (0,0), zoom stayed 0, and tile pitch
remained 96×48. The original owner slots 1–7, six cities, nine units and
1,152-cell terrain census agreed across all three samples. The generated
source and the compact copy retained their save bytes.

Both changes are classified `target-changed-without-opposite-edge-evidence`.
The physical edge clicks moved the camera to interior native targets. These
settled samples leave seam crossing and animation direction unmeasured.

The [pilot handoff](classic-compact-minimap-seam-pilot.md) gives the private
two-repeat command and describes the earlier v1 stop before any click.
The archive assertions run offline without original assets.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s tools/behavior-tests -p 'test_classic_compact_minimap*.py'
```
