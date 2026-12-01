# Original Crossfire continuation through T540

The [normalized record](post-retirement-campaign-observations/citizen-gaian-my2641.json)
contains 34 observed stages, 18 distinct native projections and 262 measured
paint rectangles from one continuous original campaign. The MY2631
settlement matches T530 on every shared field, including the native world,
frame and checkpoint receipts. T540 adds its measured road target row to
that settlement. The T530 save receipt matches exactly. The T540 seam is
MY2641, native turn 541, with 36 cities, 97 units and the 231,464-byte
`TRACE540.SAV` receipt.

## Workshop, production and research

The original draft readback is **Rover Formers**, slot 67, Speeder chassis
1 and weapon 18. The slot is absent from the draft-stage native registry
and present, marked prototyped, at the apply boundary. At Gaia’s Landing
the native queue changes to project 67 with zero minerals. The original
hurry choices record the focus moving to full payment. The projected
choice rectangles do not carry the full quoted text. The measured
payment edge is 320 energy, from 487 to 167, with 40 project minerals
after payment. The design has no native actor through the paid boundary.

At the MY2632 breakthrough, the native world adds the design 67 actor
at `[19, 67]`. Gaian ownership adds Advanced Military Algorithms (17)
and the target clears. The later selected and settled stages read back
Superconductor (target 7). The technology chooser has a source frame
receipt and no measured paint rectangles in this projection.

## Road and authorization

The road receipts track the same MY2632 actor at native slot 86 with home
base 0 from `[19, 67]` to `[21, 67]`. Movement spent reads 0 at birth,
3 after moving and 6 after the Build Road input. The painted row is
`[140, 101, 491, 121]` and the input is `[230, 111]`. At the same-year
road-ordered checkpoint the target's native items change from 537957378
to 537957382, adding mask 4. In MY2633 the design/home/tile readback has
movement spent 0 and slot 85. The slot change is retained. The road
target row stays identical from MY2633 through T540.

The Maritime Control Center notice paints Brother Lal's authorization.
The notice is recorded under MY2641 with native turn 540 and modal 1.
The settled MY2641 checkpoint has native turn 541 and modal 0. Both
contain Peacekeeper base slot 8 at `[4, 76]`, current project −80 with
four minerals. The evidence establishes authorization and a queued
project. Completion remains unmeasured.

## Coordinate and source scope

Every native world preserves all seven faction slots, native actor and
queue coordinates in the staggered 40×80 `original-map-tile` space,
and a full terrain digest. Measured paint uses absolute
`viewport-pixels-top-left` in the 1024×768 frame. The archive separately
retains 452 native widget rectangles, comprising 239
`original-element-local` and 213 `viewport-pixels-top-left` projections.
Three projected rectangles are outside the visible viewport. Native
visibility flags remain as recorded. Widget projections do not establish
paint, including when a native visibility flag is true.

The archive retains 24 distinct native checkpoint hashes and 32
distinct frame hashes. Several stage receipts share a source. Later actor
slots are snapshot-local. Fresh-load repeat behavior is unmeasured.

## Owner reproduction

From `tools/behavior-tests`, pass the owner-only root containing
`campaign/`, `saves/`, and `retirement-continuation-540-seal/`.
The extractor checks the pinned manifest and proof receipts, verifies the
campaign and save bytes through MY2641, and writes normalized JSON to a
new file only after checking the accepted output hash.

```sh
python3 -B -m state_trace.post_retirement_t540_extract \
  --root /owner/local/original-bundle --out /owner/local/t540-normalized.json
```

Accepted SHA-256
`aa22535c9e96a7e50a2640cab20891e1a23ab6dd943292aa12ffdabd77bc6fc5`.

```sh
python3 -B -m unittest test_post_retirement_t540 test_post_retirement_t530 \
  test_post_retirement_t520 test_post_retirement_t510 test_original_campaign_verify
```
