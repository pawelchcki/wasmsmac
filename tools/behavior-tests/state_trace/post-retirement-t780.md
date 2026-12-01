# Original Crossfire continuation from T770 through T780

The extractor is scoped to 33 stages, all 11 settled maps MY2871–MY2881,
all seven faction slots and both original Save Game receipts. The
[normalized archive](post-retirement-campaign-observations/citizen-gaian-my2881.json)
contains 14 distinct native worlds and 76 measured rectangles.

## Fungicidal Fusion Formers

The original Workshop records the measured ability rows, the painted
Fungicide Tanks focus and the applied new design. The focused stage
still reads ability word 0. The confirmed preview reads design 70,
chassis 1, weapon 18, armor 0, reactor 2 and ability 8192. The original
preview OCR includes `COST: 32`. The archive retains all measured
cost OCR attempts. The original apply boundary registers Fungicidal
Fusion Formers and changes design 66's obsolete word from 0 to 2.

Children of Earth is Gaian city slot 44 at `[0, 38]`. The actual design
70 production card is `[176, 69, 308, 174]` and its actual click is
`[242, 120]`. Production OK changes project −69 to 70 while retaining
two minerals. The optional Hurry dialog quotes 210 energy, with 841 in
reserve. The actual Escape leaves the native queue at project 70 with
two minerals and treasury 841. Both proposed payment centres are
retained as proposed geometry. The journal records Escape.

The 11 settled capital queue samples start at project −69 with two
minerals, then show project 70 with 4, 6, 8, 10, 12, 14, 16, 18, 20
and 22 minerals. The archive ends while this design is still in production.

The archive retains 20 journal actions. The earlier recovery-save
click 2283 is outside this Workshop scope. Clicks 2294 and 2295 retain
their actual journal points without an asserted painted control bound.
Other click-to-control links point to measured pre-input witnesses.
Native camera and tile data remain separate from visual measurements.

## Research and final verification

At native turn 778, the actual Organic Superlubricant award adds tech
68 and clears the target at 120 labs. Journal 2316 activates OK at
`[512, 658]` within `[252, 649, 772, 669]`. The distinct four-card
chooser retains the original `RRAIN` OCR. Journal 2317 selects Orbital
Spaceflight at `[390, 278]`, within `[276, 206, 507, 587]`. The native
target is 77 with zero labs immediately after the choice and 18 at T780.
The Hive's final target and lab readback is 88 / 1624. The extractor
checks annual research against the separate all-seven receipt.

The verified map is native turn 781, modal 0, with 46 cities and
133 units. Native locations use staggered 40×80 `original-map-tile`
coordinates. Paint and inputs use `viewport-pixels-top-left` in the
1024×768 frame. Frames without measured rectangles retain their
source hashes.

## Owner reproduction

Run from `tools/behavior-tests` with the owner-only T780 seal.
The extractor checks the pinned manifest's 115-source inventory,
the follow-on proof, stage witnesses, and both saved byte receipts.
It creates a new file and prints its SHA-256.

```sh
python3 -B -m state_trace.post_retirement_t780_extract \
  --root /owner/local/retirement-continuation-780-seal --out /owner/local/t780.json
```

Use `--expected-sha256 3928b0bee44e61de6f416ef9c412ec7af852792ecab8eb808f9b30542162c782`
to check a fresh reproduction.

```sh
python3 -B -m unittest test_post_retirement_t780 test_original_campaign_verify
```
