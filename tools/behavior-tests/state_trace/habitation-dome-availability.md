# Original MY3171 Habitation Dome availability and Cancel

This sidecar records one paused original Alien Crossfire session at native
turn 1071, following TRACE1070. The source is the owner-provided typed
projection with SHA-256
`018ba5ad3729fb8a6f14c68658c6fbae37a8cf093954b6828ba124a328722e20`.
The original extension receipt is
`d83e4a62e7f02c579292227d7fd17cd9aa685c70f9b5cfba1ebb6d5272734013`
and the owner tar digest is
`05893e630d76f3b861c2c55922177f6b7ddd9bbdc0b17c2b7f708905c28b345f`.
The sidecar keeps the typed prior seal, saved game receipt, terminal receipt,
native picker receipts and separate city facility receipt.

Five physical clicks are scoped to the 1024×768 original viewport. The map
click `[186,228]` links to Children of Earth at native `[0,38]`, owner 1,
slot 38. The city text at `[147,259,237,268]` is independently measured
paint. The other four clicks resolve to same-frame Change, Habitation Dome
card, Cancel and Close controls. Both map checkpoint frames differ from
their respective input boundary frames. The normalized record retains both
hashes in each case.

The picker has 27 entries, starting at index 5 with 20 visible entries.
Clicking the Habitation Dome card moves native selection from 24 to 18.
The candidate is facility ID 25. The measured card is `[581,285,713,390]`
and the focused white border is `[582,286,712,389]`. The focused paint
includes `HABITATION DOME`, `-NO MINERALS-` and
`INCREASE POPULATION LIMIT`. A numeric price and turn estimate were
unavailable on this view. The measured OK face has no input link.

Cancel and Close return to the original map. The original source attests
complete native equality across the route endpoints, including faction
slots, units, cities, all 1,600 tile rows, queues, diplomacy and prototype
registry. This sidecar retains the equality receipts and scoped census.
The city count of 40 is from the owner's scoped census, and city-specific
typed fields are retained for Children of Earth. That city remained at
population 14, project −69, zero minerals and an empty waiting queue.
The separate native receipt concerns the Living Refinery and Aerospace
Complex. This trace preserves the measured offer and cancellation. Facility
25 installation, a purchase and a completed turn are outside this scope.

## Re-project and check

From `tools/behavior-tests`, use the exact typed source with a new output
path. The extractor reads the supplied JSON only and checks its SHA-256
before projection.

```sh
python3 -B -m state_trace.habitation_dome_availability "$TYPED_FACTS" --out "$NEW_OUTPUT"
cmp "$NEW_OUTPUT" state_trace/original-campaign-sidecar-observations/gaian-my3171-habitation-dome-availability-cancel.json
umask 077
python3 -B -m unittest -q test_habitation_dome_availability
python3 -B original_locations.py --campaigns --case gaian-my3171-habitation-dome-availability-cancel --kind all
```

The focused tests need only source and the normalized sidecar. The typed
projection does not carry an executable fingerprint or independent repeat
count. The catalogue binds the sidecar by its exact archive digest and its
original extension receipt.
