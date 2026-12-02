# Original Crossfire T1440–T1460

One authenticated recovery epoch spans the frozen MY3541 anchor, MY3551
and MY3561. Each window retains 11 strict settlements and ten ordinary
turns, with 37 cities and 2,048 actors across seven faction slots. Save
2262 and Save 2340 preserve 150 and 151 earlier files respectively.

The five MY3549 samples record Oak stock [47,47,47,47,0] and design-75
flags [1,1,1,1,5], with the final sample prototyped. The sampled actor
census holds and no design-75 actor appears. In the next window Oak stock
rises from 2 to 12 with flags 5 throughout. The capital holds queue 75
at zero minerals across both windows. The MY3550 Hercules forecast is
80 observed years after the earlier approach notice.

The MY3555 Sunspot restoration retains the earlier exact paint reference,
the native modal readback, and actual acknowledgment 2288. The route
contains no Commlink opening or functional timer measurement. The MY3559
Sentient Econometrics award retains its unlock paint and 336 → 347 labs.
Action 2322 selects the sole observed offer, Centauri Empathy, with zero
labs on the native readback and 24 at the final settlement. The MY3560
Market notice retains raw turn 1459 and painted M.Y. 3579, with Hive
stake 2,508 and reserve 464,374 pending. All seven pending and subsequent
settled Market fields are retained with their source receipts.

From `tools/behavior-tests`, use the supplied typed projections and the
frozen P352 archive. Use the first normalized output as the second seam.

```sh
python -m state_trace.post_retirement_t1450_t1460_extract --turn 1450 \
  --typed "$T1450_TYPED_FACTS" --prior-archive "$T1450_PRIOR_ARCHIVE" \
  --out /tmp/citizen-gaian-my3551.json
python -m state_trace.post_retirement_t1450_t1460_extract --turn 1460 \
  --typed "$T1460_TYPED_FACTS" --prior-archive /tmp/citizen-gaian-my3551.json \
  --out /tmp/citizen-gaian-my3561.json
```

With those environment variables plus `T1450_RECOVERY_FACTS` and
`T1460_RECOVERY_FACTS`, run
`python -m unittest -v test_post_retirement_t1450_t1460`.

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| T1450 | 5,163,448 | `8307f157a8ac1c965497f29ab3962eff79a4e3ff18d5dac91bea3da4a05a8d82` |
| T1460 | 5,167,335 | `b94012bc10f3fb0cb419053fda5d4d8fef84fca7331ebf13974c0f3411fbac96` |
