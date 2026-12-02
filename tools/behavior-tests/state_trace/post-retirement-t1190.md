# Original Alien Crossfire MY3281–MY3291

This primary trace follows one original process across native turns
1181–1191. Eleven strict settled worlds retain native city and actor
locations, queues, registry, terrain digests and research for all seven
factions. Compact pending stages retain native clocks, per-owner census,
original source digests and a normalized-world fingerprint. Final
settlement has 37 cities and 2048 actors, with 13 Gaian and 2035 Hive actors.

The 84-row action map and timeline journal overlap by 82 rows. The
49 physical input receipts include ten ordinary Turn Complete actions.
Each single click retains its original pre-click frame digest. The frozen
T1180 archive supplies the previous save confirmation. The current
TRACE1190 confirmation is action 5461 [437,512]. Named and actual
pre-click frame sources remain distinct. The projection checks the genuine
save bytes, production cadence and exact prior runtime inventory.

The original MY3290 restoration and historical MY3280 disruption are ten
observed native and displayed years apart. The historical action stays
outside the current journal. Both notice frames, original painted lines
and acknowledgment frames retain their source hashes. A current control
link across frames requires byte equality in the measured RGB region.

At MY3281 and MY3290, the original Commlink toggles at [961,539].
The extractor checks exact RGB equality of the two named open-list crops,
each 140×163 pixels at [884,356,1024,519], and exports their common digest.
The measured lines read Yang, Treaty, Council and Votes 28. Each
before/open/closed native readback retains modal 0, Commlink 0, session 0,
and peer slot 2. The recorded actions never call a leader. The comparison
is limited to the visible list region and sampled native fields.

Three original notices bind Morgan Collections [1,53], slot 8, to the
Sky Hydroponics Lab, Nessus Mining Station and Orbital Power Transmitter
queue stages. The native previous, pending and first-settled samples are
kept separately. Orbital OK geometry is retained when the actual button
region matches the earlier measured original RGB region. The notices
and queue observations supply no orbital report totals. At Oak [4,38],
MY3283, MY3287 and MY3291 each have two pending stock-7 checkpoints and a
stock-1 settlement. No Gaian design-72 actor is present in the sampled
worlds. The separate allocation fork is outside scope.

Location integration can reuse route paint, input control links, original
builders and Market witnesses. The native Oak scopes are under
audit.oak_trance.rollovers. The Commlink crop and glyphs use measured
1024×768 viewport pixels. Calculated native canvas centers remain distinct.

From tools/behavior-tests, run the projection independently against each
owner-only sealed copy. Supply the frozen public T1180 archive as the seam.
Write each result to a new file outside the seal. Use the first verified
digest as --expected-sha256 for the second run. The extractor checks the
24 MB output ceiling.

```sh
python -m state_trace.post_retirement_t1190_extract \
  --root "$T1190_SEAL" --out "$T1190_OUTPUT" --prior-archive "$T1180_ARCHIVE"
python -m unittest -v test_post_retirement_t1190
```

For the asset-free rehearsal, set T1190_TYPED_FACTS to the typed evidence
and T1190_PRIOR_ARCHIVE to the frozen archive before running the focused
tests.
