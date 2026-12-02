# Original Crossfire T1330–T1340

The authenticated recovery epoch overlaps the frozen MY3431 map and Save
1030. It retains 11 strict settlements through MY3441 with seven factions,
37 cities and 2,048 actors each. Journal entries 1035–1120 include ten
ordinary turns. Separate actions 1031–1034 record the Satellite Summary
and the exact return. Its 35 painted counters retain viewport bounds and
transcriptions as displayed readings. Pixel masks are omitted.

The MY3437 Mind/Machine Interface award records 319 prior labs and 324
at the award with target cleared. Action 1077 acknowledges the measured
award, then action 1078 selects Digital Sentience (33) from four measured
offers. The original immediate readback is six labs.

The Hive authorized Cloudbase Academy (105) at The Hive [1,3] and Cyborg
Factory (87) at Sparta Command [32,20], in that order during the same
original turn. The two completion notices and the first strict MY3441
map preserve each installed registry location. All four acknowledgment
links use matching pre-click frames. The MY3441 Industrial Boom shows
its ten-year wording and retains the sampled native records. Action 1113
and the painted notice have separate frame receipts. Expiry is outside
this tranche. Raw city record bytes are omitted.

The final map records Oak queue 74 with ten minerals, Digital Sentience
with 50 labs, and Hive reserves 127,534 with stake 1,701 and deadline 1360.
Save 1120 at [437,512] verifies 139 earlier files unchanged.

From `tools/behavior-tests`, use either pinned typed projection with the
exact frozen T1330 archive.

```sh
python -m state_trace.post_retirement_t1340_extract \
  --typed "$T1340_TYPED_FACTS" --prior-archive "$T1340_PRIOR_ARCHIVE" \
  --out /tmp/citizen-gaian-my3441.json
```

The command creates a new file and validates its stored read-back. Both
typed inputs produce 5,181,336 bytes with SHA-256
`4eea22bbbed9a4a4d8c01967a3b936485e6149d4c696c2baa4e7a28f7f9f824b`.
With those variables and `T1340_RECOVERY_FACTS` set, run
`python -m unittest -v test_post_retirement_t1340`.
