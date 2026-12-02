# Original Crossfire T1410–T1420

The authenticated recovery epoch overlaps the frozen MY3511 map and Save
1834. Eleven strict settlements through MY3521 retain all seven factions,
37 cities per map and the observed actor counts. Journal entries 1842–2032
include ten ordinary turns.

Separate actions 1835–1841 preserve the Oak picker and post-queue bridge.
Quantum Skybase (75) shows “38 TURNS” at Oak and “-NO MINERALS-” in the prior
capital comparison. Oak focus moves from index 2 to 3, then Queue OK 1840
at [562,515] changes queue 74 to 75 with ten minerals. The bridge validates
the other native rows and unchanged registry.

Oak has queue 75 and mineral stocks 10 through 20 across the returned map
and ten ordinary settlements. The capital holds queue 75 and zero minerals.
One sampled design-74 actor remains at [4,38], with slots 2038 and 1984
at the endpoints and two direct home reads of 36 at the later endpoint.
No design-75 actor appears in these samples. Separate rank readings are
absent from the typed projection.

The 59 named Nessus notices are grouped 18, 35 and 6 across MY3512–3514.
Their native and notice clocks, tiles, paint and pending receipt digests
are preserved. Forty-six have exact pre-click links. The other thirteen
keep distinct measured and actual frames. The series counts notices.

Applied Gravitonics ends at 270 labs. Hive reserves reach 360,046 with
stake 1,762 and deadline 1440. Save 2032 at [437,512] verifies 147 earlier
files unchanged.

From `tools/behavior-tests`, use either pinned typed projection with the
exact frozen T1410 archive.

```sh
python -m state_trace.post_retirement_t1420_extract \
  --typed "$T1420_TYPED_FACTS" --prior-archive "$T1420_PRIOR_ARCHIVE" \
  --out /tmp/citizen-gaian-my3521.json
```

The command creates a new file and validates its stored read-back. Both
typed inputs produce 5,675,022 bytes with SHA-256
`947fd41047fec3fcaaa39db6589ab008eaa9f446e4cbeccce173c2e08969a52f`.
With those variables and `T1420_RECOVERY_FACTS` set, run
`python -m unittest -v test_post_retirement_t1420`.
