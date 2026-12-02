# Original Crossfire T1420–T1440

One authenticated recovery epoch spans the frozen MY3521 anchor and the
MY3531 and MY3541 endpoints. Each window retains 11 strict settlements,
including its overlapping anchor, and ten ordinary turns. Each map has
37 cities and 2,048 actors across seven faction slots. Capital queue 75
holds zero minerals. Oak queue 75 goes from 20 to 30 to 40 minerals,
with no design-75 actor in the sampled maps.

At MY3528 the Applied Gravitonics award records labs 336 → 341 and the
cleared target. The measured award lists Graviton Gun and Controlled
Singularity. Action 2083 selects Sentient Econometrics from three original
offers, with six labs on the first readback. The adjacent Oak stock
difference is retained as a separate observation. The selected native
snapshot is cross-checked against the strict map and represented by a
source receipt and settled-stage reference.

At MY3538 the original Sunspot notice records modal 1, Commlink and
session 0, peer 2, Gaia reserve 0, and Hive reserve 407,222. Action 2155
and the measured paint retain separate frame digests. The earlier exact
paint reference remains attached. Communications use and expiry are
outside the observed scope.

From `tools/behavior-tests`, use the supplied typed projections and the
frozen P350 archive. Use the first normalized output as the second seam.

```sh
python -m state_trace.post_retirement_t1430_t1440_extract --turn 1430 \
  --typed "$T1430_TYPED_FACTS" --prior-archive "$T1430_PRIOR_ARCHIVE" \
  --out /tmp/citizen-gaian-my3531.json
python -m state_trace.post_retirement_t1430_t1440_extract --turn 1440 \
  --typed "$T1440_TYPED_FACTS" --prior-archive /tmp/citizen-gaian-my3531.json \
  --out /tmp/citizen-gaian-my3541.json
```

With those environment variables plus `T1430_RECOVERY_FACTS` and
`T1440_RECOVERY_FACTS`, run
`python -m unittest -v test_post_retirement_t1430_t1440`.
Both typed projections produce these exact archive pins.

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| T1430 | 5,163,932 | `06a3014132a0518a68c9841bfc04dcb9b8fee2897af9edce27a87453f59c2bd0` |
| T1440 | 5,156,787 | `5326c8d845fee6ad7d14c95001a3afc4c067507a54092b415a4739ede695dd91` |
