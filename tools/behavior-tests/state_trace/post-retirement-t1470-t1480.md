# Original Crossfire T1460–T1480

One authenticated recovery epoch spans the frozen MY3561 anchor, MY3571
and MY3581. Each window retains 11 strict settlements and ten ordinary
turns, with 37 cities and 2,048 actors across seven faction slots.
Capital queue 75 stays at zero minerals. Oak queue 75 increases from
12 to 22 to 32. Design 75 retains flags 5 and its prototyped state,
with no design-75 actor in the sampled maps. Target 58 ends at 144
and 264 labs.

The 20 original Market notices retain their painted deadlines and
actual acknowledgments. Native Hive deadlines advance from 1481 to
1500 with stake 2,508. Each pending all-faction readback matches its
following strict sample. Prior strict readbacks remain separate.
The MY3572 action and measurement have different frame hashes.
Final Hive reserves are 490,032 and 510,577. Gaia remains at zero.

The MY3570 Hercules recession receipt links the observed MY3550
approach twenty mission years earlier and the similar MY3490 paint.
Actual acknowledgment 2401 and the measured recession frame retain
separate digests. The evidence covers the notices and sampled states.

Save 2415 and Save 2488 each use [437,512] and preserve 152 and 153
earlier files respectively.

From `tools/behavior-tests`, use the pinned typed projections and the
frozen P354 archive. Use the first normalized output as the second seam.

```sh
python -m state_trace.post_retirement_t1470_t1480_extract --turn 1470 \
  --typed "$T1470_TYPED_FACTS" --prior-archive "$T1470_PRIOR_ARCHIVE" \
  --out /tmp/citizen-gaian-my3571.json
python -m state_trace.post_retirement_t1470_t1480_extract --turn 1480 \
  --typed "$T1480_TYPED_FACTS" --prior-archive /tmp/citizen-gaian-my3571.json \
  --out /tmp/citizen-gaian-my3581.json
```

With those environment variables plus `T1470_RECOVERY_FACTS` and
`T1480_RECOVERY_FACTS`, run
`python -m unittest -v test_post_retirement_t1470_t1480`.

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| T1470 | 5,181,252 | `e4d7be738405b454f1e757ed3241844ff394d698d3d4201b38a8f241c47360d5` |
| T1480 | 5,180,434 | `a0d78cf7968db077556c4c1e3b89be34e06d644a7c93a48ee6c0fbdbef33e7ea` |
