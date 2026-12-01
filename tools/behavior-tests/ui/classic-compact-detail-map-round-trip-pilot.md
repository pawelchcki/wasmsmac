# Original Classic compact Detail Map round-trip pilot

The [accepted click trace](classic-compact-map-toolbar.md) supplies the
first click at (763,574) and its live painted bounds [736,559,790,590].
Its post-click palette witness is [733,559,773,589] in the Map Display
search area. Both old terrain palettes were absent in that sampled pane.
The [accepted hover trace](classic-compact-map-toolbar-hover.md) supplies
the DETAIL MAP frame [730,544,795,558], glyph [734,547,790,557], and
neutral pointer (10,10). The click and hover adapters in both staging
trees matched the checkout copies byte for byte.

The pilot regenerates the accepted Conquer fixture and opens a private
Classic 800×600 copy. It requires the complete accepted opening HUD and
native state, verifies the first target, sends one click and verifies
pointer departure. For the second click it requires settled pane paint,
no supported tooltip frame in the first departure sample window, and
stable toolbar palette bounds matching the accepted first-click receipt.
The original point must still lie inside the measured Map Display
paint. A real re-entry must then show the exact measured DETAIL MAP
frame, OCR and glyph bounds, with the toolbar paint still validated.
If the second hover guard fails, the pointer departs and the pilot records
that stage without a second click. Successful input also ends at neutral.

At neutral stages, exact RGB comparison uses the pane search
[556,432,795,544] and nested terrain search [650,464,735,512]. Both
exclude the accepted tooltip band and toolbar. These are physical
half-open observer crops. The terminal pair must agree byte for byte in
both crops and have no detected frame intersecting either. For each
settled crop the response gives its digest and equality to fresh opening
paint. Land and water palette bounds are read independently. Tooltip
observations are separate. A failed gate, unclear departure, or unsettled
crop remains explicit. The pilot measures all seven owners, actors,
camera, terrain and private fixture bytes at each sampled stage.

The adapter emits a normalized exploratory protocol response with
ordered stage inputs, source and archive provenance. RGB frames,
per-sample diagnostics and settled stage receipts stay in private scratch.
Two fresh originals agreed exactly through one click and departure. The
stable DETAIL MAP frame at the verified neutral point stopped the
experiment's second-click guard. Both guarded crops had changed. The
[accepted trace](classic-compact-detail-map-round-trip.md) describes the
observed boundary. Second-click availability and crop restoration remain
unobserved.

## Original operator commands

Use the checkout root and the offline original sandbox. Set the private
input and scratch paths for the run.

```sh
export SMAC_UI_WINDOWS_PYTHON_ROOT=/reference/windows-python
export PYTHONPATH=tools/behavior-tests
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR=/scratch
python3 -c 'from compare import read_json; from protocol import canonical, probe_request; from ui.classic_compact_detail_map_round_trip_pilot_original import CASES; print(canonical(probe_request(read_json(CASES))))' |
  python3 -m ui.classic_compact_detail_map_round_trip_pilot_original \
    --assets /reference/game --wine /reference/wine/bin/wine \
    --artifacts /scratch/classic-detail-map-round-trip \
    > /scratch/classic-detail-map-round-trip-exploratory.json
```

For two independent exact runs:

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-compact-detail-map-round-trip-pilot.json \
  --command 'python3 -m ui.classic_compact_detail_map_round_trip_pilot_original --assets /reference/game --wine /reference/wine/bin/wine --artifacts /scratch/classic-detail-map-round-trip' \
  --output /scratch/classic-detail-map-round-trip.json \
  --timeout 600 --repeat 2 --jobs 1
```

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s tools/behavior-tests -p 'test_classic_compact_detail_map_round_trip*.py'
```
