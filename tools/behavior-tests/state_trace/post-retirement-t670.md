# Original Crossfire continuation from T660 through T670

The [normalized record](post-retirement-campaign-observations/citizen-gaian-my2771.json)
contains 14 observed stages, 13 distinct native worlds, and 30 measured
rectangles. It includes all 11 settled years MY2761–MY2771, all seven
faction slots, and the original T660 and T670 Save Game receipts. The
T660 solar modal and settlement retain the same native worlds and frame
and checkpoint hashes as the preceding package. The settled paint has
its own T670 follow-on proof.

## Third Solar Flares observation

The three direct native witnesses retain the same 46 city owner and
tile identities. Stored energy below is the city intake field for
Children of Earth and the sum of that field for each rival's cities.

| Native boundary | Flare word | Children of Earth | Hive | Peacekeepers |
| --- | ---: | ---: | ---: | ---: |
| 661, MY2761 announcement modal | 1 | 3 | 118 | 41 |
| 662, MY2762 settled | 2 | 9 | 118 | 41 |
| 663, MY2763 settled | 0 | 3 | 369 | 132 |

The original notice paints a claim about triple energy next turn.
The observed stored intakes vary by sampled boundary and owner. They
establish no universal arithmetic. Treasuries are retained separately.

## Hercules receded and subsequent settlement

The original Chief Planetologist receded modal is at MY2770, native
turn 670, with 142 actors. The actual OK at `[511, 432]` is inside
`[182, 422, 840, 442]`. The acknowledged state and separate settled
frame share a native world at turn 670, modal 0, with 141 actors.
The sampled counts do not identify a cause for the decline. The owner
reports an earlier approaching notice at displayed MY2750, 20
displayed years before the receded notice. This package begins at
MY2761 and contains only the later receded notice and its surrounding
world samples. It supplies no direct MY2750 notice witness.

Settled research records Hive acquisitions 15, 19, and 33 at MY2762,
MY2766, and MY2771, respectively. The Peacekeepers acquire 42 at
MY2764. A separate direct T670 native city witness records Children
of Earth at slot 45 and tile `[0, 38]`, population 6, with installed
facility 4 (Perimeter Defense). The final settlement reads native
turn 671, 46 cities, and 147 actors.

Paint and input points use `viewport-pixels-top-left` in the
1024×768 frame. Native positions use staggered 40×80
`original-map-tile` coordinates. The T660 and T670 save receipts retain
sizes of 236,992 and 237,416 bytes and full digests. Fresh-load repeat
behavior is unmeasured.

## Owner reproduction

From `tools/behavior-tests`, pass the owner-only T670 seal directory
containing the manifest. The extractor checks both Save Game byte
receipts and the pinned stage and direct witness sources. It checks
the accepted output digest before creating a new file.

```sh
python3 -B -m state_trace.post_retirement_t670_extract \
  --root /owner/local/retirement-continuation-670-seal --out /owner/local/t670.json
```

Accepted SHA-256
`32ff360da32ff0aeab69cbd07aca221be28f97c06ee86ad08533de19f1010fc2`.

```sh
python3 -B -m unittest test_post_retirement_t670 test_post_retirement_t660 \
  test_original_campaign_verify
```
