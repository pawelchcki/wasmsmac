# Original Crossfire T940–T950 continuation

This package covers one original campaign from MY3041 to MY3051, native
941–951. It keeps 11 settled maps and 34 named checkpoints across 28
distinct native worlds. All seven faction slots, native actor and city
locations, queues, annual research and both Save Game receipts remain
available. The 41 scoped controller entries include ten ordinary Turn
Complete inputs and 20 measured pre-input links. A separately attested
transport click adds its own measured control and source.

- At Resplendent Oak (4,38), the original Robotic Assembly Plant changes the
  queue from −4 to −19. The 292-credit full payment reduces treasury from 461
  to 169 and raises mineral stock from 14 to 160. Facility 19 is first sampled
  installed at the native 942 completion popup, with one mineral and queue
  −19. The subsequent settled queue is −69 with one mineral. Raw, adjusted and
  surplus ore fields change from 2/2/1 at the popup to 2/3/2 at the settled
  checkpoint, whose native receipt is identical to the reopened city's.
  The panel changes from `002-001` and `= +001` to `003-001` and `= +002*`.
  Capital ore remains 2/2/0 in the paired samples.
- Children of Earth (0,38) grows from eight to nine at native 943, with workers
  six to seven and worked mask 127 to 255. The added native bit 7 is at
  (39,37), from the separate worked-terrain receipt.
- For Great Clustering (33,13), native 946 contains population 10, specialists
  6 and workers 4. The original controller's acknowledgment was already
  dispatched when the strict projection was interrupted. The separate
  `recovered_input` links the actual [511,432] transport to the measured
  pre-input Nessus prompt and the native 947 modal-zero checkpoint. Three
  matching live samples attest population 2, specialists 6 and worked
  mask 17169. The one derived field, workers, is null for that exact original
  row at native 947, including the later pending world at that same native
  turn. Native 948 resumes the strict readback, with population 3,
  specialists 0 and workers 3.
- Laborer's Throng (38,10) is still present in settled MY3049, at slot 27 with
  population 12, project −19 and stock 103. It is absent from both the
  Adaptive Economics award and the settled native 950 world. The city name
  comes from an earlier direct read of the same site. The index records
  the observed presence of this city at each sampled boundary.
- The Gaian award has target −1 and 211 labs. The original Probability
  Mechanics card is measured at [352,158,668,636] and selected through
  [510,278]. Target 29 starts with five labs and ends with 13. The Hive
  authorization for Planetary Energy Grid preserves project −106 and stock
  one at Sparta Command (32,20), with the installed registry empty at both
  observed readbacks. All 40 final city names resolve to their original
  native slots and positions.
- Eleven original Nessus notices retain their distinct frame digests, native
  builders and phase clocks. The two measured Satellite Summary endpoints
  show Hive Nessus 3 to 14, Hive Hydroponics 15 throughout those reports,
  and Gaian Hydroponics and Power one each. Counter output contains column,
  measured OCR, bounds and ink RGB. The archive retains 206 measured
  rectangles, including all 70 report counter locations.

Run the tests from `tools/behavior-tests`.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t950
```

The owner can reproduce twice into unused output paths outside the seal.
The extractor checks the pinned 157-entry manifest, proof, original session,
used source digests, terminal witness and both Save Game receipts. Two
owner extractions were byte-identical with normalized SHA-256
`e6e4a0727d037936aabf64493f68af204b14e56442b7d8c44955265cd718fafb`.
Pass this digest as `--expected-sha256` to verify a new extraction.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m state_trace.post_retirement_t950_extract \
  --root "$T950_SEAL" --out "$T950_FIRST"
PYTHONDONTWRITEBYTECODE=1 python3 -m state_trace.post_retirement_t950_extract \
  --root "$T950_SEAL" --out "$T950_SECOND"
cmp "$T950_FIRST" "$T950_SECOND"
```

Native 951 ends with 40 cities and 367 units. TRACE950.SAV is 247,088 bytes
with SHA-256 `879d7f17f67ae7686927d1f557009d742452b223907b0223713cbc2fcb9319f4`.
[Normalized archive](post-retirement-campaign-observations/citizen-gaian-my3051.json)
