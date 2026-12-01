# Original Classic compact toolbar hover and departure

Two independent original Classic runs agreed exactly at physical 800×600.
Each branch opened a fresh guarded Conquer copy and used pointer moves
throughout. [Byte-exact normalized archive](observations/smac-gog-classic-compact-map-toolbar-hover.json)

| Control | Verified pointer | Tooltip text | Tooltip frame | Text glyph bounds |
| --- | --- | --- | --- | --- |
| Globe | (707,574) | WORLD MAP | [674,544,739,558] | [677,547,734,557] |
| Map Display | (763,574) | DETAIL MAP | [730,544,795,558] | [734,547,790,557] |

Moving to (10,10) cleared each observed frame and restored the opening
paint within its bounds in both terminal samples. The guarded native
world and all seven owner slots, six cities, nine units, 1,152 terrain
cells, and fixture bytes agreed at opening, hover and departure. Native
camera target (28,22), top-left (19,13), pixel origin (0,0), zoom 0 and
pitch 96×48 remained fixed.

The [674,544,739,558] lower-right region in both separate Globe click
captures was byte-identical to four stable WORLD MAP frames in each
hover run. The RGB crop has SHA-256
`7f1851325f749d1f88e423a5d4f2a40017d24195109f7ee8ff4d4a736c0dee97`.
This comparison covers the measured tooltip region.
[Separate toolbar click trace](classic-compact-map-toolbar.md)

Archive SHA-256 `26741c0fe515bd0c9689e10d08f491cc53687fd0ac2ba7df6754faf7f0e46bfe`.
Recorded adapter SHA-256 `07da58881f1a1a35d70aa6bf9281e9db8c5afc93b9db38eefdd6e0744d0b652a`.
The [pilot handoff](classic-compact-map-toolbar-hover-pilot.md) has the
private reproduction command and sampling details.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s tools/behavior-tests -p 'test_classic_compact_map_toolbar_hover*.py'
```
