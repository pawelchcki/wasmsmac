# Original Crossfire continuation from T540 through T560

The [normalized record](post-retirement-campaign-observations/citizen-gaian-my2661.json)
contains 29 observed stages, 25 distinct native projections, and 86 measured
rectangles from one continuous original campaign. It covers the 21 settlements
MY2641–MY2661, five solar-order stages, and three research stages. The first
settlement matches T540 on all shared fields, including the native world,
road row, source receipts and save. This package adds a measured solar target
row. The extractor checks that both sealed intervals agree at T550 / MY2651
before emitting the shared settlement once. The three save receipts are
T540 / MY2641, T550 / MY2651, and T560 / MY2661. The final settlement records
native turn 561, 41 cities, and 122 units.

## Rover Formers solar order

At MY2641 the Gaian design 67 Rover Formers at native slot 81 moves from
`[21, 67]` to `[23, 67]`. The original Terraform menu row at
`[140, 41, 491, 61]` retains the OCR read
`YONSTRUCT SOLAR COLLECTOR (4 TURNS)`. The recorded click is `[230, 51]`.
The subsequent native readback shows order code 7 and work 2. At MY2642
and MY2643 work reads 4 and 6. At MY2644 the order and work read zero.
The target items value changes from 537953282 to 537953346 at that boundary,
adding mask `0x40`. It was clear at each earlier measured target stage and
remains set through MY2661. Across year boundaries the recorded actor slots
change. The readbacks preserve slot numbers as observed.

The earlier road at `[21, 67]` retains mask `0x04` throughout. The
full items value changes from 537957382 to 537957380 at MY2642 and stays
there through MY2661. The trace does not assign a cause to the change in
the other item bit.

## Original research choice

At MY2657 the Gaian research target is Superconductor (7). The actual
MY2658 breakthrough paints `SUPERCONDUCTOR`, with native ownership of 7
and its target cleared. The chooser then paints `DOCTRINE: LOYALTY` in
the card at `[750, 206, 981, 587]`. The recorded click is
`[866, 267]`. The subsequent native readback and settled MY2658 show
target 43. The archive retains the exact painted labels, including
partial and null OCR reads.

All seven faction slots and the ambient original units, cities, queues,
relationships and research readbacks are retained. The full terrain is
represented by a digest, with individual native rows for the measured
targets. Native tile coordinates use the staggered 40×80
`original-map-tile` space. Measured rectangles and input points use
`viewport-pixels-top-left` in the 1024×768 frame. Frames without measured
rectangles retain their receipts. The archive contains no inferred
actor-to-screen projections or fresh-load replay measurements.

## Owner reproduction

From `tools/behavior-tests`, pass the owner-only root with `campaign/`,
`saves/`, and both `retirement-continuation-550-seal/` and
`retirement-continuation-560-seal/`. The extractor verifies the campaign and
save bytes through MY2661, checks the pinned manifest, proof, and source
receipts, and writes the accepted normalized bytes to a new file.

```sh
python3 -B -m state_trace.post_retirement_t560_extract \
  --root /owner/local/original-bundle --out /owner/local/t560-normalized.json
```

Accepted SHA-256
`69f1cb94eec9d136daef859a515752b74e4de339184bddb89d821bbc99330ca8`.

```sh
python3 -B -m unittest test_post_retirement_t560 test_post_retirement_t540 \
  test_post_retirement_t530 test_post_retirement_t520 test_post_retirement_t510 \
  test_original_campaign_verify
```
