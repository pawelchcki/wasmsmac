# Original Crossfire continuation from T710 through T720

The extractor is scoped to 20 stages, including all 11 settled
years MY2811–MY2821 and both original Save Game receipts. The intended
immutable archive is
`state_trace/post-retirement-campaign-observations/citizen-gaian-my2821.json`.
Its SHA-256 and final measured counts are pending owner extraction.

## Recon Speeder deployment

The secondary-input receipt links to the verified T710 map and prior
camera receipt by three digests from the accepted T710 archive. The
older private files are outside the T720 seal. The new receipt supplies
the measured viewport point and native tile `[4, 38]`. The normalized
input ID is `2123-secondary`, a catalogue label for the receipt without
a numeric journal index.

In the original context menu, **Activate Unit Here** has row bounds
`[529, 333, 782, 353]` and actual click `[620, 343]`. The activated
Recon Speeder is slot 94, design 64, home 46. Actual `KP_Right` moves
it from `[4, 38]` to `[6, 38]`, with movement spent 0→3 and the
same selected slot during MY2811. The two colony-route receipts
preserve native selection, scoped tile rows and camera readbacks.
The four camera-derived centres are stored separately from measured
paint. The original HUD includes Recon Speeder, Resplendent Oak,
Moves: 1 and No Orders. Five older Recon Rovers remain at `[0, 38]`
at deployment and the final verified map.

## Heat Wave and stored intakes

The Chief Planetologist notice at native turn 716, modal 1, reports
additional energy for the next ten years. Journal 2136 clicks actual
OK at `[511, 432]` within `[182, 422, 840, 442]`. The acknowledgment
and canonical MY2816 are separate stages.

The direct intake witnesses carry stored flare word 0, all 47 native
city intake rows and all seven treasury readbacks. Children of Earth's
energy reads 3 at the notice and 9 at settlement, with nutrients 20
and minerals 2 on both edges. Resplendent Oak reads energy 1,
nutrients 13 and minerals 1. The same 9 and 1 energy readbacks are
observed at the MY2817 award and settled MY2821. The notice and intake
samples establish no causal or duration rule. Direct market receipts
at Heat Wave and the verified map retain Hive deadline 726, stake 1000,
and headquarters slot 0 at `[1, 3]`.

## Research and final verified map

At native 717 the award and distinct four-card chooser show Advanced
Subatomic Theory acquired. Gaian labs read 67 at the preceding
settlement and 77 at the award, with the target cleared. The award OK
click is `[512, 658]`. The Applied Relativity card at
`[276, 54, 507, 395]` receives actual click `[391, 124]`.
The subsequent target is 9 with zero labs. Settled Hive research
records technology 63 at MY2814 and 21 at MY2819.

The final verified map is native turn 721, modal 0, with 47 cities
and 106 units. All seven faction slots are retained, with 1 and 2
alive. Children of Earth has population 7, Resplendent Oak 6, and the
Recon Speeder remains at `[6, 38]`. Cold-replay evidence is outside
this package.

Native coordinates use staggered 40×80 `original-map-tile` space.
Measured paint and input points use `viewport-pixels-top-left` in
the 1024×768 frame. The award OCR is accepted only when its pending
frame hash matches the named original frame.

## Owner reproduction

Run from `tools/behavior-tests` with the owner-only T720 seal.
The extractor checks the pinned manifest and proof, source receipts,
the prior T710 input anchors, and both saved byte receipts.

```sh
python3 -B -m state_trace.post_retirement_t720_extract \
  --root /owner/local/retirement-continuation-720-seal --out /owner/local/t720.json
```

The command creates a new file and prints its SHA-256.
The normalized archive covers 20 stages, 15 distinct native worlds,
and 49 measured rectangles. Use
`--expected-sha256 33b94170424a9800216bf05d299a1de0cf3f81859444f4759a07a14d2ae620b6`
to check a fresh reproduction.

```sh
python3 -B -m unittest test_post_retirement_t720 test_post_retirement_t710 \
  test_original_campaign_verify
```
