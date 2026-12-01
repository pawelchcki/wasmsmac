# Original Crossfire T1000–T1010 continuation

The uninterrupted route spans native 1001–1011 and MY3101–3111. The
48 stages include 11 settled worlds and 37 named checkpoints. All seven
faction slots, native actor and city locations, queues, registry, and
terrain and world digests remain in the archive. The 43 scoped journal
records contain 33 clicks and ten ordinary Turn Complete actions.
Workforce projection remains strict and the seal contains no JSONL.

- The first journal entry, 3581 [437,512], is the prior original
  TRACE1000.SAV confirmation. It is linked once through
  `audit.seam_input` to the earlier measured named frame and OK rectangle
  [364,502,510,522]. The first ordinary turn submission is 3582. The
  current TRACE1010.SAV is recorded by confirmation ordinal 3657, whose
  input point is unavailable in this evidence. The second named frame
  has measured field [362,476,662,496], filename glyph [366,482,459,491],
  and separate caret [462,481,463,492]. The original inventory records
  104 pre-existing saves and their byte-exact persistence.
- The severe hail notice names Hive U.N. Headquarters, native slot 3 at
  (14,60). The exact two measured lines belong to the named hail frame.
  The original acknowledgment [511,432] links to the measured OK, and the
  pre-input frame digest is preserved separately. The five original
  grids have Solar Collector counts 17, 17, 11, 11, 11. The owner-side
  extractor recomputes the full-grid bit-64 sets and verifies the six
  affected tiles against all five native rows. At (13,59), item bit 2
  changes at the same boundary. The output preserves that observed change
  and leaves its cause unassigned.
- Eleven settled Oak haze receipts match the original city coordinates
  and their respective source hashes. Each annual owner-side read
  authenticates the 308-byte city record before selecting offset 292.
  The normalized archive keeps the selected byte, row digest, intakes
  and the two direct 21-tile radius witnesses. Oak's byte is 10 through 0.
  Global stored dust is always zero and the capital's stored energy is
  always 4. Oak's stored energy is 2 while positive and still 2 at the
  zero-byte pending boundary in native 1011. Its settled energy is 3.
  The cadence has no observed expiry notice. The selected byte has no
  assigned engine semantics beyond the recorded sequence.
- Ten Chief Economist notices and eleven settled Market endpoints retain
  all seven channels and both original HQs. Final native deadline is
  1030 at stake 1000, with Hive treasury 25764 and Gaian treasury zero.
  Neither the riot nor the unmatched orbital frames have inferred
  controls. Annual native research ends at Gaian target 19 and 128 labs,
  Hive target 88 and 1866 labs.

Catalogue integration can use stage paint, `scoped_tiles`, standard
Market HQ paths, and `input_control_links`. The seam link resolves to
`paint_witnesses` on the opening verified stage. The two measured radii
are under `audit.haze.radius_tiles`. Save Game confirmation ordinal 3657
is under `audit.save_game`.

Native 1011 records 40 cities, 772 actors and two living factions.
TRACE1010.SAV is 268,148 bytes with SHA-256
`b93b80c1ea3c1b2077551e5bb7fa88eb42bf3b4ebc22c8122bdcc4d9d6ff9bef`.

Run from `tools/behavior-tests`.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t1010
```

The owner can regenerate twice into fresh paths outside the 161-file seal.
The extractor authenticates the manifest, original timeline, used files,
two saves and terminal. The tar digest records owner-verified provenance.
The normalized archive SHA-256 is
`4bae27258d7b39bc507a71db49b01e67b9a060be372adb10f497316ebdd2c588`.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m state_trace.post_retirement_t1010_extract \
  --root "$T1010_SEAL" --out "$T1010_FIRST" \
  --expected-sha256 4bae27258d7b39bc507a71db49b01e67b9a060be372adb10f497316ebdd2c588
PYTHONDONTWRITEBYTECODE=1 python3 -m state_trace.post_retirement_t1010_extract \
  --root "$T1010_SEAL" --out "$T1010_SECOND" \
  --expected-sha256 4bae27258d7b39bc507a71db49b01e67b9a060be372adb10f497316ebdd2c588
cmp "$T1010_FIRST" "$T1010_SECOND"
```
