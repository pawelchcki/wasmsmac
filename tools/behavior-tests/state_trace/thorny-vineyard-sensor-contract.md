# Original Thorny Vineyard Rover Formers Sensor Array order

Two fresh original Alien Crossfire processes load the same sealed
`BR641.SAV` and reproduce the accepted funded Rover Formers birth
through settled MY2744. The trace starts with that active owner 1
unit at native slot 148, home city slot 45 and tile (39,37).

The original west keypad input moves it to (37,37) and increases
native movement spent from zero to three. The original Menu and
Terraform choices show `CONSTRUCT SENSOR ARRAY (4 TURNS)` in a
painted enabled row. The actual click (315,171) is inside the
measured rectangle (140,161)–(491,181). It closes the menu and leaves
the Rover Formers at the work tile with native order 13, work 2,
movement spent 6 and home city 45. The native selection becomes
inactive. The original HUD still shows the Rover Formers and
`CONSTRUCT SENSOR ARRAY`, with four turns to go. The work tile's
item field is 0x20109402 and the Sensor Array bit is clear.

One ordinary Turn Complete leads to settled native MY2745 without
an intervening acknowledged modal. Thorny Vineyard is absent from
the city roster, owner 1 has no city or queue, and no owner 1
design 67 actor can be found. Its prototyped design remains in the
registry. The former city and work tile each read territory owner
−1. The work tile item field becomes 0x20108400 and still has no
Sensor Array. These are simultaneous sampled outcomes across one
turn. The trace does not attribute the city loss or the unit
disappearance to the Sensor Array order.

The nine current Gaian units are at native tile (9,33). Their
composition is three Colony Pods, one Formers and five Recon Rovers.
They have home slot −1 and no orders. Native slot 136 is now the
active Colony Pod, while the preceding slot 136 record was a Recon
Rover. Actor slots do not establish identity across this transition.

The sealed uninterrupted MY2744 campaign instead has Thorny
Vineyard on project 65 with four minerals and eight Gaian actors.
It likewise has no Gaian city at MY2745, with nine actors at a
different native tile (4,38). The branch-specific destinations and
actual actor rows are preserved separately.

Measured map HUD, tutorial, Menu, Terraform and work status
rectangles use top-left 1024×768 viewport pixels with exclusive
right and bottom edges. The replay stores complete native actors,
cities, factions, home/work tile readbacks and treasuries at each
of six focal checkpoints. The verified funded prefix is linked
by archive digest. Original saves and raw screenshots remain private.

## Re-record

Supply the pinned expansion runtime and owner-only funded BR641
source files together with the two sealed primary worlds named in
the case.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/thorny-vineyard-sensor.json \
  --command "python3 tools/behavior-tests/state_trace/thorny_vineyard_sensor_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_FIELD_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
