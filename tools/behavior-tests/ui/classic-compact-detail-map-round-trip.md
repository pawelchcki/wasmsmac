# Original Classic compact Detail Map click and departure

Two fresh original Classic executions agreed exactly at physical 800×600
under the [round-trip pilot case](cases/classic-compact-detail-map-round-trip-pilot.json).
The [byte-exact archive](observations/smac-gog-classic-compact-detail-map-round-trip.json)
has SHA-256 `2711a45356e9daecc182375c2c376dfe6b01e6db1e5839219a468e8da9269fa6`.

The ordered stages were opening at neutral (10,10), pointer move to
(763,574), then one left click on Map Display followed by a verified move
to neutral (10,10). The opening control paint was [736,559,790,590].
After departure, paint in the Map Display search still measured
[733,559,773,589], and the terminal samples showed DETAIL MAP at
[730,544,795,558], with text glyph bounds [734,547,790,557].

The pane [556,432,795,544] and nested terrain [650,464,735,512] crops
each settled to RGB bytes different from their opening values. Both
original land and water palettes were absent in the sampled pane.
The tooltip bounds begin below both crops. The guarded native world,
seven owner slots, actors, camera, 1,152 terrain cells and fixture bytes
agreed between opening and departure.

The experiment required a departure sample without a supported tooltip
frame before attempting a second click. The retained frame failed that
guard and the archive ends with `second-target-paint-unavailable`. This
status identifies a pilot stop. Original second-click availability,
behavior and crop restoration remain unobserved. The separate
[pointer-only trace](classic-compact-map-toolbar-hover.md) observed the
tooltip clearing and local paint restoring on neutral departure after hover.

The [operator handoff](classic-compact-detail-map-round-trip-pilot.md)
gives the exact command and private diagnostic scope. Run the
recorded-case and pilot assertions offline:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s tools/behavior-tests -p 'test_classic_compact_detail_map_round_trip*.py'
```
