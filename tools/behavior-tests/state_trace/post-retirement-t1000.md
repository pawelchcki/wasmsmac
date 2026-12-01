# Original Crossfire T990–T1000 continuation

The uninterrupted route spans native 991–1001 and MY3091–3101. It preserves
11 settled worlds, 47 named checkpoints, all seven faction slots, native
actor and city geometry, queues, terrain and world digests, and both
standard original Save Game receipts. The 52 scoped journal records
contain 42 clicks and ten ordinary Turn Complete actions starting at MY3091.
The extractor checks that journal before using its controls. Workforce
projection remains strict, and the 173-member inventory contains no JSONL.

- The original MY3098 Nanometallurgy award adds tech 15 and temporarily
  reports target −1 with 235 labs. The award preserves Deep Pressure Hull,
  Carrier Deck, Repair Bay, Matter Compression, Quantum Machinery, and the
  physical OK. Four offers are represented by their measured glyphs, with
  Secrets of the Human Brain split across two lines. The first card has
  measured focus bounds. The measured Matter Compression input is
  [628,313], followed by native target 19 and zero accumulated labs.
  Its full card outline is unavailable. Annual all-seven research is
  preserved through 29 Gaian labs at MY3101.
- The original Oak haze notice at native 1001 reports −1 energy per square
  for ten years. Its painted lines, OK, actual acknowledgment, and native
  Oak location (4,38) retain their own source. The raw global dust word
  remains zero in the pending and settled samples. Capital intake remains
  42/2/4 while Oak changes from 24/2/3 pending to 24/2/2 settled. The
  notice and stored intakes leave tile-level effects and expiry unmeasured.
- Ten Chief Economist notices and eleven settled Market endpoints retain
  all seven channels and both HQs, including Hive slot zero at (1,3).
  Settled native 1000 has deadline 1019. The next notice, at the same
  native clock, displays MY3120 and has deadline 1020, stake 1000, and
  Hive treasury 8382. Native 1001 has the same deadline and stake and
  Hive treasury 8452. Gaian treasury remains zero in these readbacks.
- Seven orbital notices carry exact matched control and builder receipts.
  Other orbital frames within a year preserve their labels and worlds, with
  uncertain click pairings left open. Riot stages retain the native city
  at (0,38). Geometry is supplied only by the measured controls.
- The named dialog has filename field [362,476,662,496] and the measured
  full `TRACE1000.SAV` glyph at [366,482,459,491]. The original inventory
  has 103 pre-existing saves. The receipt records one confirmation at
  ordinal 3581, separately from the scoped journal. Its input point is
  unavailable. The named and confirmed screens use their own frames.

The location catalogue can use the existing stage paint, input-control
links, builder and Market HQ fields. The Matter Compression click is an
unbound journal point with the audited chooser stage. The Save Game
confirmation is an ordinal under `audit.save_game`.

Native 1001 records 40 cities, 633 actors, and two living factions.
TRACE1000.SAV is 260,920 bytes with SHA-256
`17b39df1944e51055f5c2034c7b3741a54df04e8fa1ca453d580cbe269433e9f`.

Run from `tools/behavior-tests`.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t1000
```

The owner can regenerate twice into fresh paths outside the seal. The
extractor authenticates the manifest, original timeline, used files, two
saves, and terminal. The tar digest records owner-verified provenance.
The normalized archive SHA-256 is
`d068bf578848c0b77d30b91d32d5706824a8bd284321e8401b0f5cc5caff37a3`.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m state_trace.post_retirement_t1000_extract \
  --root "$T1000_SEAL" --out "$T1000_FIRST" \
  --expected-sha256 d068bf578848c0b77d30b91d32d5706824a8bd284321e8401b0f5cc5caff37a3
PYTHONDONTWRITEBYTECODE=1 python3 -m state_trace.post_retirement_t1000_extract \
  --root "$T1000_SEAL" --out "$T1000_SECOND" \
  --expected-sha256 d068bf578848c0b77d30b91d32d5706824a8bd284321e8401b0f5cc5caff37a3
cmp "$T1000_FIRST" "$T1000_SECOND"
```
