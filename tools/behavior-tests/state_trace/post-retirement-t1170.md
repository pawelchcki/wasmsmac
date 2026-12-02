# Original Alien Crossfire MY3261–MY3271

This source-only projection follows one original process across native
turns 1161–1171. It retains 11 full strict settled worlds with original
city, actor, queue, registry and research data for all seven factions.
Pending stages retain original source hashes, native clocks, per-owner
census and normalized-world digests. The actual verified terminal and the
last strict settlement have separate receipts. The terminal has 37 cities
and 2048 actors, with 13 Gaian and 2035 Hive actors.

The 76-row controller journal overlaps the timeline journal by 74 rows.
The frozen T1160 archive supplies the previous save confirmation. The
current scope contains 43 input receipts, including ten ordinary Turn
Complete actions. Each in-scope single click retains its original
pre-click frame digest. The new TRACE1170 save closes at action 5297
[437,512] and has an independent named frame. A bounded RGB match is
required before reusing a named-frame control on the actual pre-click
frame. The original save's mode, bytes and cadence receipts are checked.

At Resplendent Oak [4,38], native queue 72 retains the original Trance
Scout Infantry design. MY3263, MY3267 and MY3271 each have two distinct
pending checkpoints at stock 7, followed by stock 1 at settlement.
The 11 settled and six rollover pending samples all have 2048 actors,
with zero Gaian design-72 actors. The three direct companion receipts
retain seven native tiles, observed actors, camera words and calculated
canvas centers. Neither unit birth nor a cost or allocator mechanism
was observed in this route. The separate TRACE1160 fork is outside scope.

Morgan Collections [1,53], native slot 8, has two measured original
orbital build notices and acknowledgments. The MY3270 Sky Hydroponics
Lab pending queue is −65/15499 and first settles to −66/15499. The
MY3271 Nessus Mining Station pending queue is −66/15805 and first
settles to −67/15805. The terminal original registry still places
the Ascetic Virtues at the same city. These phases do not measure
orbital report totals. Original notice OCR retains the closing brace
on the MY3270 headline.

Location integration can reuse route paint, input control links,
original builders, named-project readbacks and Market witnesses.
The three local scope records are under audit.oak_trance.rollovers.
Their native tile coordinates and calculated canvas centers are
distinct from measured rectangles in the 1024×768 original viewport.

From tools/behavior-tests, run the projection against the owner-only
seal and its recovery copy. Supply the frozen public T1160 archive as
the seam. Each output must be a new file outside the seal. Use the
first output digest as --expected-sha256 for the second run. The
extractor checks the 24 MB output ceiling.

```sh
python -m state_trace.post_retirement_t1170_extract \
  --root "$T1170_SEAL" --out "$T1170_OUTPUT" --prior-archive "$T1160_ARCHIVE"
python -m unittest -v test_post_retirement_t1170
```

For the asset-free rehearsal, set T1170_TYPED_FACTS to the typed
evidence and T1170_PRIOR_ARCHIVE to the frozen public archive before
running the focused tests.

The independently verified source and recovery projections match
`9a864c87cf4a8e791fddb782e3e899bd65bd1ac52c22ea2d7f54ca538a1eeb1d`
at 5,762,143 bytes. The index emits 31,401 points and 78 rectangles. All
43 actual inputs retain their original transport receipts and 33 retain
pre-click frame digests. Both orbital acknowledgments and the Save Game
confirmation link to their measured original controls.
