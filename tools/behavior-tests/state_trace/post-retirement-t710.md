# Original Crossfire continuation from T700 through T710

The extractor is scoped to 21 stages, with all 11 settled maps
MY2801–MY2811, both Save Game receipts, and all seven native faction
slots. The intended immutable archive is
`state_trace/post-retirement-campaign-observations/citizen-gaian-my2811.json`.
The owner-private run will supply its digest and final evidence counts.

## Recon production offer and research

The MY2805 Recon Speeder offer applies to future production. At the
offer boundary design 65 already reads obsolete word 2, compared
with zero at MY2804. The actual click `[224, 394]` focuses Yes To All.
The next OK click is `[511, 424]`. Oak changes from project 65 to 64,
keeping 21 minerals. Design 64 flags change from 389 to 133. The five
observed old Recon Rovers remain design 65. The record preserves native
words without assigning meanings to individual bits.

The subsequent paid upgrade quotes 150 credits for present actors,
with 333 available. The actual No and OK clicks are `[400, 432]`
and `[511, 482]`, both linked to the paid-offer measurements.
The intermediate No stage has no dedicated paint measurements.
The decline and Chief Engineer transition retain the original actor
world and Gaian treasury of 333. The separate registry readback
adds Fusion Formers (66), Fusion Speeder Probe Team (67), and Laser
Needlejet (69) with reactor 2, and changes recorded words for
slots 1 and 127.

The Chief Engineer acknowledgment at `[511, 332]` leads to the
Fusion Power award. The native technology 10 is already owned
during the preceding upgrade stages. The award OK is
`[512, 658]`. The measured Advanced Subatomic Theory card at
`[352, 158, 668, 636]` receives the actual `[510, 239]` click.
The next included native scope is canonical MY2805, target 12
with three labs.

## Hive market notice and Oak production

The owner identified the Chief Economist notice during the
MY2806→MY2807 turn submission. The direct clock is native 706,
modal 1. Its actual OK at `[511, 432]` is inside
`[182, 422, 840, 442]`. Journal action 2113 carries native year
2807. The record preserves these distinct clocks and the
confirmed body OCR. The direct market witnesses retain all seven
native reserve rows and the full headquarters city records. The
Hive alone has deadline 726 and stake 1000, with headquarters
at The Hive, slot 0, tile `[1, 3]`. These are scoped observations
of the original notice and native fields.

At the notice Oak has project 64, 23 minerals, and no Gaian
design 64 actor. Canonical MY2807, native 707, has design 64
Recon Speeder slot 106 at Oak `[4, 38]` and project −3 with
zero minerals. At the verified T710 map, native 711, the design
64 row at Oak is slot 94. A direct colony-route receipt records
home 46. The five old Recon Rovers remain at the measured
production boundaries. Slot numbers are snapshot-local. The
market fields remain as recorded and no winning strategy or
performance effect was independently measured.

Native geometry uses the staggered 40×80 `original-map-tile`
space. Paint and inputs use `viewport-pixels-top-left` in the
1024×768 frame. Frames without measured rectangles retain their
source hashes.

## Owner reproduction

Run from `tools/behavior-tests` with the owner-only T710 seal.
The extractor checks the pinned manifest, native and paint
receipts, terminal and market witnesses, and sealed Save Game
bytes. If the pending and named market frame digests differ,
owner extraction uses Pillow to compare the measured OK region.
The output path must be new.

```sh
python3 -B -m state_trace.post_retirement_t710_extract \
  --root /owner/local/retirement-continuation-710-seal --out /owner/local/t710.json
```

The normalized archive covers 21 stages, 15 distinct native worlds,
52 measured rectangles, and eight recorded clicks. Use
`--expected-sha256 6ff058ddd74fc280e0d41356a311ecb8747725238a2e1398c7717ad7675c8e00`
to check a fresh reproduction.

```sh
python3 -B -m unittest test_post_retirement_t710 test_original_campaign_verify
```
