# Original Crossfire continuation from T650 through T660

The [normalized record](post-retirement-campaign-observations/citizen-gaian-my2761.json)
contains 18 observed stages, 15 distinct native worlds and 46 measured
rectangles. It includes all 11 settled years MY2751–MY2761, all seven
faction slots, and the original T650 and T660 Save Game receipts. The
T650 settlement has no Gaian city. Children of Earth appears at slot
45, native tile `[0, 38]`, at MY2752 and remains in every settlement
through T660. The trace supplies no causal evidence about defense.

## Second Hive Pact termination

The two MY2755 Pact notices retain native turn 654. The first paints
`HIVE - AMBIVALENT` and reads modal 1, session 1, peer 2. Its actual
click `[511, 469]` is inside `[182, 459, 840, 479]` and has journal
native year 2754. The Operations Director notice reads modal 1,
session 1, peer 1. Its actual click `[511, 332]` is inside
`[161, 322, 861, 342]` and has journal native year 2755. The same
native world is observed at the return and settled MY2755 stages,
native turn 655, modal 0. Imperfect OCR, including `BROTHERS NO MOREL”`,
is retained.

The bilateral low bits clear between the notices. Only two of 156
unit rows change. Hive slot 72 moves from `[10, 38]` to `[12, 48]`;
Hive slot 101 moves from `[39, 37]` to `[32, 28]`. Both are Tachyon
Squad Mk2. Both clear order 24 to 0 and retain movement spent of 0
and 3 respectively. The two origin tiles retain Gaian territory
owner 1, and both destinations have Hive territory owner 2.

## Solar Flares and research

The MY2761 Solar Flares modal at native turn 661 preserves the Chief
Planetologist paint, direct stored flare word 1 and 46 direct city
intake rows. The notice describes next-turn energy. The trace
contains no measurement of that next turn.

The separate Superstring Theory award paints the technology name.
Native target 16 and 38 labs at the flare notice become owned
technology 16, cleared target and 40 labs at the award and chooser.
The actual Superstring award OK click was `[512, 658]`. The actual
Pre-Sentient Algorithms click `[628, 270]` falls inside the card
`[513, 206, 744, 587]`. The selected and settled stages read target
30 and zero labs.

Native positions use the staggered 40×80 `original-map-tile` space.
Measured paint and input points use `viewport-pixels-top-left` in
the 1024×768 frame. Frames without measured rectangles retain their
source hashes. The T650 and T660 save receipts record byte counts of
237,092 and 236,992 respectively, with full hashes.

## Owner reproduction

From `tools/behavior-tests`, pass the owner-only T660 seal directory
containing the manifest. The extractor checks the pinned manifest,
source receipts and actual saved bytes. It checks the accepted output
digest before creating a new file.

```sh
python3 -B -m state_trace.post_retirement_t660_extract \
  --root /owner/local/retirement-continuation-660-seal --out /owner/local/t660.json
```

Accepted SHA-256
`3a17215a62fe9d079fee225b54cf477323a6e27248cabb3c34fd4826d081fe9f`.

```sh
python3 -B -m unittest test_post_retirement_t660 test_frontier_defense_campaign \
  test_original_campaign_verify
```
