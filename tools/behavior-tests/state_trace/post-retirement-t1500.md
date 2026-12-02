# Original Crossfire T1490–T1500

The authenticated recovery epoch overlaps P360 at MY3591 and Save 2629.
Eleven strict maps preserve seven faction slots, 37 cities each, and
the observed actor counts. The journal spans 2630–2774 with ten ordinary
turns. Save 2774 at [437,512] records 333,600 bytes and 155 earlier files
verified unchanged.

The five MY3597 Oak samples read [47,47,47,47,0] minerals, 48 observed
years after the earlier reset. Design 75 retains flags 5 and no sampled
actor uses it. Oak ends at queue 75 with four minerals. The capital
holds queue 75 and zero minerals throughout.

The MY3600 Haze notice links to action 2760. Capital byte 292 reads
0, 10, 10 and 9 across prior, pending, first strict and next strict
samples. Stored energy reads 3, 3, 2 and 2. Oak remains at byte 0 with
[31,2,2] intake. Global dust is zero in the paired samples.

The 34 new Nessus notices cover 28 sites in MY3592 and six in MY3593.
Thirteen match their actual pre-click frames. The other 21 preserve both
frame receipts separately. The earlier series retains its own P360
provenance. These are counts of notices.

The first Market action retains journal year MY3591 and raw native
turn 1491 in the MY3592 notice scope. MY3599 records Hive 172,954
pending and 43,238 settled, an observed floor-quarter relationship.
Other pending and strict Market samples agree across all seven factions.

From `tools/behavior-tests`, use either pinned typed projection and the
frozen P360 archive.

```sh
python -m state_trace.post_retirement_t1500_extract \
  --typed "$T1500_TYPED_FACTS" --prior-archive "$T1500_PRIOR_ARCHIVE" \
  --out /tmp/citizen-gaian-my3601.json
```

With those variables plus `T1500_RECOVERY_FACTS`, run
`python -m unittest -v test_post_retirement_t1500`. Both projections
produce 5,270,259 bytes with SHA-256
`cd2979f83d454dcb6316db166976e4096bbff6ba2fda88bc81d6311f0e47523a`.
