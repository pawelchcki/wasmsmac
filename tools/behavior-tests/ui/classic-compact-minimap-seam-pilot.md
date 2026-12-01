# Original Classic compact minimap opposite-edge pilot

The [coverage ledger](../original-trace-coverage.md) and frozen references have
no equivalent Classic physical 800×600 seam recenter. The
[Classic compact camera trace](classic-map-camera.md) starts at target
(28,22), top-left (19,13), pixel origin (0,0) and pitch 96×48. Its measured
east recenter uses the map context. The
[Classic Base Locator trace](classic-base-locator-preference.md) uses actual
minimap input at 1024×768. The
[Alien Crossfire compact minimap trace](crossfire-minimap-viewport.md) measures
World Map and Detail Map input and native pane bounds in that edition.

This route generates the existing private Classic Conquer Rover save, checks
the five accepted source checkpoints and opens it in a second original
800×600 process. It binds the frozen compact camera opening and original map
paint, including globe icon [680,558,734,590], land [651,468,707,501] and
water [655,472,715,503]. The first genuine v1 run passed the setup, world
and map anchor checks and stopped before input. Its terrain union was
[651,468,715,503]. Dense rows spanned at most 40 pixels, and the longer
56-pixel rows had gaps of 15–18 pixels. The operator retains the v1 run
evidence privately.

The revised probe checks each edge on its own row. The operator measured
candidate pixels at (651,497) and (714,489). The probe searches up to seven
pixels inward and within y468–502, requiring three consecutive land or
water pixels inward from the click and an overlapping pair on an adjacent
row. It prefers the outermost qualifying column, then the row closest to
the measured candidate. Each click receipt preserves the point, its
actual RGB, inward direction and both supporting strokes. West is sampled
first and east is requalified from the resulting paint. Unavailable
initial paint prevents either click. Unavailable subsequent paint is
recorded and prevents the next click. The fixture save and its compact
copy must retain their bytes.

Each settled sample retains native zoom, signed top-left tile and pixel
origin, target, tile and half-tile pitch, all seven owner slots and the full
guarded actor projection. The 1,152-cell native terrain census is compared
at each sample and reported by count and digest. The physical root is
800×600 in top-left pixel space. Minimap terrain bounds and long white
strokes are reported as measured, including disconnected strokes.
The stroke search ends above the observed compact toolbar tooltip band.
Neither search rectangle is a Classic native widget readback. Full root
frames and per-click diagnostics stay in private scratch.

The [accepted v2 repeat pair](classic-compact-minimap-recenter.md)
measured two recenter events with interior native targets. Seam crossing
remains open. The comparison distinguishes unchanged
native camera, same-target camera changes, and changed target coordinates.
Endpoints in opposite quarters of the 48-column map with a shorter wrapped
horizontal distance are a seam-adjacent result. They do not establish the
intervening animation or its direction. Terrain paint bounds do not
establish native seam target conversion or the full Classic widget hitbox.

## Reproduce the private repeat pair

Run from the checkout root in the original operator’s offline sandbox with
read-only supported inputs and private writable scratch. The existing
fixture recipe creates its save only in its private run copy.

```sh
export SMAC_UI_WINDOWS_PYTHON_ROOT=/reference/windows-python
export PYTHONPATH=tools/behavior-tests
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR=/scratch
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-compact-minimap-seam-pilot.json \
  --command 'python3 -m ui.classic_compact_minimap_seam_pilot_original --assets /reference/game --wine /reference/wine/bin/wine --artifacts /scratch/classic-minimap-seam' \
  --output /scratch/classic-compact-minimap-seam.json \
  --timeout 600 --repeat 2 --jobs 1
```

Check each private `compact/settled-prefix.json`, the edge input receipts
and the corresponding three physical frames. Compare the new result to the accepted v2 archive. Retain any divergence
in private scratch.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s tools/behavior-tests -p 'test_classic_compact_minimap*.py'
```
