# Original Classic compact Globe and Map Display toolbar clicks

Two independent original Classic runs agreed exactly on the v3 scope at
physical 800×600 under Wine 11.20. Each control was clicked from a separate
guarded opening of the same freshly generated Conquer save.
[Byte-exact normalized archive](observations/smac-gog-classic-compact-map-toolbar.json)

| Opening control | Physical left click | Opening painted bounds | Lower-right changed-pixel bounds |
| --- | --- | --- | --- |
| Globe | (707,574) | [680,558,734,590] | [674,544,739,558] |
| Map Display | (763,574) | [736,559,790,590] | [556,433,795,590] |

After Globe, the sampled land [651,468,707,501], water [655,472,715,503]
and both toolbar palette bounds matched the opening. After Map Display,
neither prior terrain palette appeared in the sampled lower pane. The
toolbar palette probes measured [736,559,737,589] for the Globe search
and [733,559,773,589] for the Map Display search. The post-click palette
bounds describe paint. Surface identity and the cause of the individual
paint differences remain unmeasured.

Both branches kept the full guarded native world, including owner slots
1–7, six cities and nine units. The 1,152-cell terrain census and fixture
bytes were preserved. Native target (28,22), top-left (19,13), pixel origin
(0,0), zoom 0 and pitch 96×48 all stayed fixed.

Upper-map and lower-left paint samples varied in earlier runs. Their full
measurements stay in private branch records. The
[pilot handoff](classic-compact-map-toolbar-pilot.md) gives the observed
variants and the original two-repeat reproduction command.

Archive SHA-256 `4a51de7f39d2bb89e0fa32a7068359a73c1e65d6a0e9cce2d554febae49c457d`.
Recorded adapter SHA-256 `403def3874b88d572e7d63da49b3882799f833ab509ce757e336b7c967205d0f`.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s tools/behavior-tests -p 'test_classic_compact_map_toolbar*.py'
```
