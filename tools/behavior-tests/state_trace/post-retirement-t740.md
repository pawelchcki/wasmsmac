# Original Crossfire continuation from T730 through T740

The extractor is scoped to 19 stages, including all 11 settled
years MY2831–MY2841 and both original Save Game receipts. The
intended immutable archive is
`state_trace/post-retirement-campaign-observations/citizen-gaian-my2841.json`.
Its SHA-256 and final evidence counts are pending owner extraction.

## Hive research and market readbacks

The Secrets of Creation notice belongs to the MY2833 route. Its
direct state is native turn 732, modal 1, with 47 cities and 116
units. The actual OK at `[511, 352]` falls inside
`[181, 342, 841, 362]` and has journal native year 2833.

At settled MY2832 the Hive targets 65 with 623 labs. At the notice
it owns 65, target is cleared, and labs read 1361. The named
acknowledgment reads native 733, modal 0, with 106 units. The Hive
also owns Singularity Mechanics (26) and targets Controlled
Singularity (27) with 377 labs. The direct original definition
witness and all annual native acquisition and selection fields
are retained.

At the observed market boundaries the Hive retains deadline 726
and stake 1000. Both original headquarters sites remain, and
the final Hive treasury is 587. Only Gaia and the Hive are alive
in the recorded worlds. The observed route continues beyond
the deadline. It does not establish a general market outcome rule.

## Oak production and late research

Resplendent Oak at `[4, 38]` changes from project −3 and 31
minerals at MY2838 to project 64 and zero minerals at MY2839.
Direct native witnesses list Recycling Tanks (facility 3) at
native 740 and 741.

The native-740 Advanced Ecological Engineering award records
tech 62 owned, target cleared and 100 labs. The actual OK is
`[512, 658]`. The original two-card chooser receives an actual
`[340, 226]` click on Progenitor Psych, within
`[173, 143, 507, 651]`. The selected and settled stages read
target 78 and zero labs. Settled MY2841 reads eight labs.

## Final city roster and Base Control

Between native 740 and 741, the Hive population-one city at
`[37, 53]` is the only city site that disappears. The native
city count drops from 47 to 46. The cause remains unobserved.
Children of Earth and Oak retain their native sites while
their slots change 45→44 and 46→45, respectively. A separate
direct witness gives the final Recon Speeder slot 57 and home
45. City continuity uses native tiles, and actor slots are
snapshot-local.

The verified T740 map has native turn 741, modal 0, 46 cities
and 86 units. The same-native Oak Base Control frame measures
the city title and Recycling Tanks facility glyph. The
return-map receipt is retained separately. The package records
only the three journaled clicks. A direct MY2841 Supercollider
witness at `[31, 1]` retains queue −82 and stock 170, compared
with stock 64 in T730. Registry index 12 is still unset. The
city slot at that site is 8 in the final witness.

Measured paint and input points use `viewport-pixels-top-left`
in the 1024×768 frame. Native positions use staggered 40×80
`original-map-tile` coordinates. The final projected Oak tile
centre is kept separate from its measured map glyph.

The after-save Base Control opening records one of Oak's three
raw specialist codes changing from 3 to 1. Its closed checkpoint
retains the open checkpoint's normalized world. The numbered save
and verified pre-open frame preserve the original [3, 3, 1] readback.

## Owner reproduction

Run from `tools/behavior-tests` with the owner-only T740 seal.
The extractor checks the pinned manifest and proof, source
witnesses and both saved byte receipts. It creates a new file
and prints its SHA-256.

```sh
python3 -B -m state_trace.post_retirement_t740_extract \
  --root /owner/local/retirement-continuation-740-seal --out /owner/local/t740.json
```

The normalized archive covers 19 stages, 14 distinct native worlds,
and 39 measured rectangles. Use
`--expected-sha256 1cc814fef541f8d2bf9af6fcf3600ef203c7b3ecec3ddbac60545d8aaa8f9d41`
to check a fresh reproduction.
The full archive test runs once the owner adds the JSON.

```sh
python3 -B -m unittest test_post_retirement_t740 test_original_campaign_verify
```
