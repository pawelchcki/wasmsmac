# Original Crossfire continuation from T740 through T750

The extractor is scoped to 18 stages, including all 11 settled
years MY2841–MY2851, 22 settled HUD glyphs and both Save Game
receipts. The intended immutable archive is
`state_trace/post-retirement-campaign-observations/citizen-gaian-my2851.json`.
Its SHA-256 and exact distinct-world count are pending owner extraction.

The T740 verified map is a source anchor. Actions 2208 and 2209
open and close Oak Base Control in the preceding T740 package.
The T750 seal lacks those corresponding post-input frames. This
extractor leaves both inputs in the earlier package's scope.

## Hive research and Supercollider

The Secrets of the Manifolds notice belongs to the MY2843 route.
Its direct state is native 742, modal 1, with 46 cities and 84
units. The actual OK at `[511, 352]` falls inside
`[181, 342, 841, 362]` and has journal year 2843. The Hive changes
from target 84 and 859 labs to owning 84 with target cleared and
1518 labs. At the acknowledged and settled native-743 stages it
also owns 86 (String Resonance) and targets 56 (Threshold of
Transcendence) with 222 labs. The settled MY2845 and MY2847
acquisitions include 56 and 88 (Transcendent Thought), respectively.
The final target is still 88 with 1332 labs. No victory follows
from the recorded research fields in this scope.

The MY2844 Supercollider completion notice has direct native turn
743 and journal year 2844. The measured build line is
`[389, 413, 722, 428]` and the actual OK click `[511, 452]`
lands in `[182, 442, 840, 462]`. The project site is Hive
Proletarian Knot, native city slot 8 at `[31, 1]`.

| Observed boundary | Registry index 12 | Current project | Stock |
| --- | ---: | ---: | ---: |
| Settled MY2843 | −1 | −82 | 192 |
| Completion notice, native 743 | 8 | −82 | 1 |
| Settled MY2844 | 8 | 162 | 1 |
| Settled MY2851 | 8 | 147 | 36 |

The last direct registry witness belongs to the canonical settled
frame. The final verified native queue agrees with it. Market
witnesses continue to show deadline 726, stake 1000 and Hive
headquarters at `[1, 3]). This route supplies no general market
outcome rule.

## Hercules and final actor locations

The third Hercules receded modal is at native 750 with 91 units.
Actual OK is `[511, 432]` inside `[182, 422, 840, 442]`. The
separate acknowledged native-750 stage has modal 0 and 89 units.
The samples supply no causal account of the count difference.

The final verified map is native 751, modal 0, with 46 cities,
92 units and living faction slots 1 and 2. Both Gaian city
sites remain. Direct colony-route data records the active
Recon Speeder slot 91 at Oak `[4, 38]` and slot 57 at
`[6, 38]` with order 2. Both use design 64 and home 45.
These are snapshot-local actor slots. Native camera and tiles
are retained separately from the MENU glyph.

Native positions use the staggered 40×80 `original-map-tile`
space. Paint and inputs use `viewport-pixels-top-left` in the
1024×768 frame. Frames without measured rectangles retain their
source hashes.

## Owner reproduction

Run from `tools/behavior-tests` with the owner-only T750 seal.
The extractor checks the pinned manifest and proof, source
witnesses and both saved byte receipts. The output path must
be new. The command prints its SHA-256.

```sh
python3 -B -m state_trace.post_retirement_t750_extract \
  --root /owner/local/retirement-continuation-750-seal --out /owner/local/t750.json
```

The normalized archive covers 18 stages, 14 distinct native worlds,
and 36 measured rectangles. Use
`--expected-sha256 40a740be87c8c2b7d9f009d4024cea2e8c9b9d76efe647d41cb91b77b3bacdf1`
to check a fresh reproduction.
The full archive test runs once the owner adds the JSON.

```sh
python3 -B -m unittest test_post_retirement_t750 test_original_campaign_verify
```
