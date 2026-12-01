# Original Classic compact toolbar hover and pointer departure

The ledger and frozen fixtures examined for this pilot contain an
[Alien Crossfire compact World Map and Detail Map hover trace](crossfire-minimap-viewport.md),
a [Classic compact Workshop hover trace](classic-workshop-compact-tooltips.md),
and the [Classic compact toolbar clicks](classic-compact-map-toolbar.md).
The Classic toolbar click trace measures paint changes and leaves their
identity unqualified. No direct compact Classic hover and departure
sequence for either toolbar control was identified.

Each branch opens a fresh original Classic Conquer copy at physical
800×600. It checks the accepted opening HUD and camera, all seven owners,
actors, the 1,152-cell native terrain census and both fixture save copies.
The pointer parks at the measured neutral (10,10) from the Classic HUD
message route. It moves to (707,574) in live Globe paint
[680,558,734,590] or to (763,574) in live Map Display paint
[736,559,790,590], then returns to (10,10). Every position is confirmed
by original display readback. The toolbar receives no click inputs.

Both stages use the accepted Classic Workshop observer plan of seven
samples, with an initial wait of 210 ms and 180 ms between samples.
These intervals define observation opportunities. A supported frame
uses the existing original white-border reader and must intersect the
lower-right search scope. Two terminal samples must agree on frame
bounds and enclosed pixels for the stable measurement. The existing
tooltip OCR reads actual text and glyph bounds when it reaches consensus.
Frame-only evidence, transient or ambiguous observations, and no
supported frame in the sample window are explicit outcomes. Departure
confirms disappearance and restoration only when the witnessed hover
region returns to its baseline paint in both terminal samples. A retained
frame and unresolved paint are likewise distinct. The same native and
byte guards run at every sample. Two fresh original runs agreed on the WORLD MAP and DETAIL MAP tooltips
and cleared both on neutral departure. See the [accepted evidence](classic-compact-map-toolbar-hover.md).

## Private repeat command

Run from the checkout root in the original operator's offline sandbox using
read-only supported inputs and private writable scratch.

```sh
export SMAC_UI_WINDOWS_PYTHON_ROOT=/reference/windows-python
export PYTHONPATH=tools/behavior-tests
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR=/scratch
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-compact-map-toolbar-hover-pilot.json \
  --command 'python3 -m ui.classic_compact_map_toolbar_hover_pilot_original --assets /reference/game --wine /reference/wine/bin/wine --artifacts /scratch/classic-map-toolbar-hover' \
  --output /scratch/classic-compact-map-toolbar-hover.json \
  --timeout 600 --repeat 2 --jobs 1
```

Per-sample original frames and candidate/native measurements stay in the
private branch directory. Keep both runs if the exact comparison differs.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s tools/behavior-tests -p 'test_classic_compact_map_toolbar*.py'
```
