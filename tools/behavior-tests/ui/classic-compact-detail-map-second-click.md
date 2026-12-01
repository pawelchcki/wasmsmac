# Original Classic compact Detail Map second click

Two fresh original Classic executions agreed exactly at physical 800×600
for the [second-click case](cases/classic-compact-detail-map-second-click-pilot.json).
The [byte-exact archive](observations/smac-gog-classic-compact-detail-map-second-click.json)
has SHA-256 `e3f52d70729e8815aa6ab42dcc65f3a269b442ee96f83a8d43319b40bf597621`.
The original adapter fingerprint is
`bbc4906931ae7015d0e78b82c0e5f3bd109abfc2c56545a518202b4bcb9b3229`.

Both original clicks landed at (763,574). The initial painted control
bounds were [736,559,790,590]. After the first click and verified neutral
move to (10,10), DETAIL MAP remained visible at [730,544,795,558] with
glyph bounds [734,547,790,557]. The same frame was measured on re-entry.
The second click used the live painted bounds [733,559,773,589].
After that click and another verified move to (10,10), the observer
detected no supported tooltip frame in the departure samples. The
seven-sample plan used a 210 ms initial wait and 180 ms between samples.
This observation applies to those samples.

The settled pane [556,432,795,544] and nested terrain [650,464,735,512]
crops after the second departure matched their exact RGB hashes from
the first departure. Both still differed from opening paint, and the
sampled original land and water palettes remained absent. These crops
exclude the recorded tooltip frame. All seven owner slots, six cities,
nine units, the 1,152-cell native terrain census, fixture bytes and
native camera were preserved at the sampled stages. The result is
limited to the guarded crops and observed intervals.

The earlier [first-click trace](classic-compact-detail-map-round-trip.md)
stopped its experiment at the retained tooltip. The
[pointer-only trace](classic-compact-map-toolbar-hover.md) records
neutral departure after hover.

## Reproduce privately

Run from the checkout root in the original operator's offline sandbox
with read-only supported inputs and private writable scratch.

```sh
export SMAC_UI_WINDOWS_PYTHON_ROOT=/reference/windows-python
export PYTHONPATH=tools/behavior-tests
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR=/scratch
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-compact-detail-map-second-click-pilot.json \
  --command 'python3 -m ui.classic_compact_detail_map_second_click_pilot_original --assets /reference/game --wine /reference/wine/bin/wine --artifacts /scratch/classic-detail-map-second-click' \
  --output /scratch/classic-detail-map-second-click.json \
  --timeout 600 --repeat 2 --jobs 1
```

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s tools/behavior-tests -p 'test_classic_compact_detail_map*.py'
```
