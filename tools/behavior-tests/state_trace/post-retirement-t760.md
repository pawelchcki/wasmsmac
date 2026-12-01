# Original Crossfire continuation from T750 through T760

The extractor is scoped to 15 stages, all 11 settled maps MY2851–MY2861,
22 settled HUD glyphs and both Save Game receipts. It retains all seven
faction slots, two living factions and the same 46 native city sites.
The intended immutable archive is
`state_trace/post-retirement-campaign-observations/citizen-gaian-my2861.json`.
Its SHA-256 and exact distinct-world count are pending owner extraction.

## Original research choice

Settled MY2857 records Gaian target 78 and 104 labs. The actual
Progenitor Psych award at native turn 758 has modal 1, 46 cities and
100 units. Native ownership adds tech 78, the target clears and labs
read 110. Journal action 2251 is the actual OK click `[512, 658]`
inside `[252, 649, 772, 669]`. The OCR is bound to the named frame.

The distinct chooser has five measured cards. Actual click
`[879, 278]` is inside the Organic Superlubricant card
`[791, 206, 970, 587]`. The selected native-758 stage and
settled MY2858 read target 68 with zero labs. The final native-761
stage reads target 68 with 18 labs. The original title rows,
including the trailing punctuation OCR, are retained.

The settled acquisition lists contain only the new human tech ID 78.
Hive target 88 is present in all 11 settled samples. Its lab values
are 1332, 631, 1579, 855, 110, 1041, 298, 1690, 902, 146 and 1120.
These readbacks establish no explanation for the fluctuations or a
repeat-discovery rule.

## Final native witnesses

The verified map is native turn 761, modal 0, with 46 cities and
106 units. The direct colony-route receipt records two Gaian design
64 Recon Speeders with home 45. Slot 55 is at `[6, 38]` and slot 83
is at `[4, 38]`. Both read order 2, and the final native selection
is empty. Actor slots are snapshot-local. Camera, native tile rows,
and the measured MENU glyph are retained in their respective scopes.

Direct market witnesses preserve deadline 726 and stake 1000 for
the Hive, both original headquarters sites, and the final Hive
treasury 815. The direct settled Supercollider registry at native
761 still assigns index 12 to Hive city slot 8 at `[31, 1]`.
Its queue reads project 129 and stock 170. The verified-map queue
agrees with that settled witness. The observations establish no
causal project benefit or general market outcome rule.

Paint and clicks use `viewport-pixels-top-left` in the 1024×768
frame. Native positions use staggered 40×80 `original-map-tile`
coordinates. Frames without measured rectangles retain their
source hashes.

## Owner reproduction

Run from `tools/behavior-tests` with the owner-only T760 seal.
The extractor checks the pinned manifest and proof, source
witnesses and both saved byte receipts. The output path must
be new. The command prints its SHA-256.

```sh
python3 -B -m state_trace.post_retirement_t760_extract \
  --root /owner/local/retirement-continuation-760-seal --out /owner/local/t760.json
```

The normalized archive covers 15 stages, 12 distinct native worlds,
and 40 measured rectangles. Use
`--expected-sha256 d8911b23e594497a99efbe61390f51a320a28ca131fbdd1fd893af0958f74089`
to check a fresh reproduction.
The full archive test runs once the owner adds the JSON.

```sh
python3 -B -m unittest test_post_retirement_t760 test_original_campaign_verify
```
