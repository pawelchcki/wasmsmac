# Original Crossfire continuation from T670 through T680

The extractor is scoped to the 11 settled years MY2771–MY2781,
the MY2781 Sunspots notice, its acknowledged map and the final verified
T680 map. The immutable archive path is
`state_trace/post-retirement-campaign-observations/citizen-gaian-my2781.json`.
The owner will populate it after private re-extraction. The archive
digest and exact distinct-world and paint counts are pending that run.

The notice is native turn 681, modal 1, with 46 cities and 168 units.
The archive preserves the four semantic OCR blocks, including the
observed leading pipes. The trailing `EEE` OCR fragment is omitted.
The sole scoped input is journal index 2025, the actual OK click at
`[511, 432]` inside `[182, 422, 840, 442]`. The text reports potential
communications disruption for up to 20 turns. The route contains
no contact attempt or measured disruption duration.

The acknowledged, settled and verified boundaries are native turn
681, modal 0, with 46 cities and 168 units. Gaian credits and labs read
270 and 44 at the notice, then 272 and 46, with target 30 throughout.
Children of Earth is Gaian city slot 45 at `[0, 38]`, population 7,
at each MY2781 boundary. The acknowledged and verified direct readbacks
must agree exactly and have separate frame hashes. The terminal witness
is checked against the direct world, original executable and source
hashes. Its context and raw receipt are excluded from normalized output.

The final verified map records camera target `[14, 58]`, camera
origin `[3, 45]`, and the measured MENU glyph. The native world-map
hit area and the measured white current-frame rectangle retain their
distinct meanings in the 1024×768 `viewport-pixels-top-left` space.
The measured input point `[800, 657]` stays in the geometry record.
Its subsequent click belongs to the separate Resplendent Oak episode.

All seven faction slots and native actor, city and queue coordinates
are retained in the staggered 40×80 `original-map-tile` space.
The overlapping MY2771 settlement retains the Hive acquisition of
technology 33. At MY2774 the Hive acquires 31 and selects 75. At MY2779
it acquires 75 and selects 34. The original T670 and T680 Save Game
receipts retain sizes of 237,416 and 238,516 bytes and full digests.

## Owner reproduction

From `tools/behavior-tests`, pass the owner-only T680 seal directory
containing the pinned manifest and follow-on proof. The extractor
checks native, frame and measured-source linkages and both saved
byte receipts before creating the normalized file.

```sh
python3 -B -m state_trace.post_retirement_t680_extract \
  --root /owner/local/retirement-continuation-680-seal --out /owner/local/t680.json
```

The normalized archive has SHA-256
`cb027877ec1983376b5c8aa42a74aecbb9db9f7da0b3819e5a555cc8cf1b6e16`.
Use `--expected-sha256` to check a fresh reproduction.

```sh
python3 -B -m unittest test_post_retirement_t680 test_post_retirement_t670 \
  test_original_campaign_verify
```
