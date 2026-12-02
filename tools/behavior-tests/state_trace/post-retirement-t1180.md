# Original Alien Crossfire MY3271–MY3281

This source-only projection follows one original process across native
turns 1171–1181. Eleven strict settled worlds retain native city and actor
locations, queues, registry, terrain digests and research for all seven
factions. Compact pending stages retain their phase clock, source digests,
per-owner census and normalized-world fingerprint. The verified terminal
and the last strict settlement have separate receipts.

The 80-row action map overlaps the timeline journal by 78 rows. It retains
46 physical input receipts, including ten ordinary Turn Complete actions.
The prior TRACE1170 save confirmation comes from the exact frozen archive
and receipt. Current TRACE1180 confirmation is action 5377 at [437,512].
The named and actual pre-click frames have different source hashes. A bounded
RGB match is required to carry named-frame geometry to the pre-click frame.

The seven Quantum phases preserve the original Chief Engineer announcement,
the separate award panel, the two research cards and the selection of Quantum
Machinery. Actions 5356–5358 link to measured controls on their exact
pre-click frames. Ten native design slots differ between the selected riot
sample and the Engineer sample. The extractor compares raw native actor,
city and terrain rows within that pair and records the result. Registry
slots carry no inferred faction attribution. The original slot-72 recipe
is unchanged across the pair, with the flags field observed at 261 and 5.

The MY3280 Sunspot notice preserves the original OCR, including “SPOFTY,” and
four distinct native communications samples. The named notice geometry and
the action 5364 pre-click frame each retain their own source. No observed
Commlink attempt or measured disruption duration is part of this tranche.

Oak [4,38] remains on queue 72. Its stock rolls from 7 to 1 in the MY3275
and MY3279 settled sequence. The MY3279 selected riot, Engineer, award and
chooser samples still show stock 7. The first sampled zero-modal selection
and the strict settlement both show stock 1. No Gaian design-72 actor is
present in the sampled worlds. The separate allocation fork is outside
this campaign. Three direct Oak companion receipts retain seven native tiles
each, independent of any painted viewport controls.

Existing route paint, input control links and Market witnesses supply
measured 1024×768 viewport geometry. The three direct local Oak scopes
are under audit.oak_trance.native_home_observations. Native tile coordinates
and calculated canvas centers are stored separately.

From tools/behavior-tests, run the projection independently against each
owner-only sealed copy. Supply the frozen public T1170 archive as the seam.
Write each result to a new file outside the seal. Use the first verified
digest as --expected-sha256 for the second run. The extractor checks the
24 MB output ceiling.

```sh
python -m state_trace.post_retirement_t1180_extract \
  --root "$T1180_SEAL" --out "$T1180_OUTPUT" --prior-archive "$T1170_ARCHIVE"
python -m unittest -v test_post_retirement_t1180
```

For the asset-free rehearsal, set T1180_TYPED_FACTS to the typed evidence
and T1180_PRIOR_ARCHIVE to the frozen public archive before running the
focused tests.

The independently verified source and recovery projections match
`bd0598cb9dddd35593e8a4a3d9a6fd2a0008f2af0d24f73e37f7355504110338`
at 5,770,850 bytes. The index emits 31,395 points and 90 rectangles. All
46 original physical inputs retain their original transport receipts and 36
retain pre-click frame digests. The measured Sunspot OK and three text lines
also match the actual original pre-acknowledgment regions exactly.
