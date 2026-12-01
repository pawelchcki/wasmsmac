# Original Crossfire T900–T910

This continuation preserves eleven settled maps from MY3001 through MY3011,
the named original checkpoints, and the earlier MY2991 Satellite Summary
as a comparison witness. It retains all seven faction slots, native actor
and city locations, measured viewports, queues, intakes, and numbered saves.

Original Former slot 90, home 39, moved from (0,32) to the adjacent farm
at (0,34) with KP_Down. Native spent movement changed from zero to three,
and the original HUD read Moves: 1. After road construction and reset,
the same north and south keys changed spent movement from zero to one
to two. The actual Build Mag Tube click [315,151] started order 10 and
work two. Work reached four before completion at native 904 added item
bit 0x8 on the same roaded farm. At native 905, after reset, the two
matching moves left spent movement at zero and the HUD at Moves: 2.
For each of the five moves, the extractor checks the complete native
tile grid for the two recorded item-bit 0x2 occupancy changes. The
projected world comparison checks the actor location and spent movement.
The comparison covers this route and establishes no universal movement rule.

Keyboard inputs have native before and after checkpoints. They carry
no viewport click geometry. The original secondary mouse receipt keeps
its viewport point separate from the calculated tile centers.

The two original Hive Hydroponics build notices are pending at native
906 and 909. U.N. Headquarters at (14,60), slot 3, has queue −65 with
84 to zero and 50 to two minerals across the respective prior and pending
samples. Direct stored nutrients read 57 to 58 and 58 to 59 across the
two completion boundaries. The two Gaian nutrient readings remain 21
and 21 in those samples. The four measured Satellite Summary reports show
Hive Sky counts zero, one, two, and two while Gaia retains one Sky and one
Transmitter. Other cells remain steady. Counter output retains only the
original column, OCR, bounds, and ink RGB.

At native 909 the original Nanominiaturization award adds tech 42 and
paints Hovertank and Algorithmic Enhancement. The measured Industrial
Nanorobotics choice yields target 73 with six labs. The native 910 original
recession notice is 20 native years after the separately recorded onset.
The final native 911 map has 41 cities and 291 actors, comprising 12 Gaian,
255 Hive, and 24 neutral actors. The Gaian and Hive research readings are
73 with 24 labs and 88 with 2424 labs. The Living Refinery remains at
Society Grid, slot 26. Both tubes persist, with the original Former at
(0,34), slot 88 and home 39.

All 36 scoped journal entries remain in the archive. Measured controls link
to their pre-input stages. A Turn Complete action on a separately named
map receives a geometry link only when its original crop matches the
measured canonical crop in RGB. A mismatch retains the journal entry
without a geometry link.

Run from tools/behavior-tests. The output is a new normalized file outside
the owner seal. The extractor prints its SHA-256 and accepts
--expected-sha256 after independent pinning.

    python3 -m state_trace.post_retirement_t910_extract --root "$T910_SEAL" --out "$NORMALIZED_JSON"
    PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t910

The expected public archive path is
state_trace/post-retirement-campaign-observations/citizen-gaian-my3011.json.
Save910 has 243436 bytes and SHA-256
ce9ea3dcfaf9f3a9021ad3790325d52dea79ef8dcbb3edba773dd74bad906476.
Two independent owner extractions, including full-grid and crop
comparisons, produced normalized SHA-256
ff9958d3e6c9f5449a96b274262b8cab1bf8eacf89ad838d79cd0328d6c8f088.
The location index links all five keyboard inputs to both native map
endpoints and their measured movement spend. It also exposes the named
Hive builder separately from the physical report counter rectangles.
