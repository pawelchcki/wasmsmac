# Original Crossfire T930–T940 continuation

The extractor projects one uninterrupted original route from MY3031 to MY3041.
Its 44 stages include 11 settled maps and 33 named original checkpoints
across 23 distinct native worlds. It keeps all seven faction slots,
native actor and city positions, queues, annual research, two Save Game
receipts, and 234 measured original viewport rectangles.
The 44 scoped journal inputs include ten ordinary Turn Complete actions.
Seventeen inputs link to measured pre-input controls. The trace records
both the notice's displayed year and the actual native clock.

- At Children of Earth (0,38), the original Hab Complex appears at chooser
  option 17. The treasury and mineral stock move from 673 and 1 to 421 and
  64 after full payment of 252. The original next notice is the first
  direct installation witness for facility 24. After Proceed and OK, the
  settled native queue is −69 and the city panel reads Growth 3 Turns.
  By native 935 the city grows from seven to eight, workers increase from
  five to six, specialists stay at two, and worked mask 63 becomes 127.
  Native bit 6 is sampled at (38,38) in each relevant stage's worked-tile
  audit where present. The city still has Hab Complex and population eight
  at native 941.
- The first Hive Nessus notice is pending at native 931. U.N. Headquarters
  (14,60) changes from project −66 and stock 111 to −66 and stock 27, then
  to −65 and stock 22 at settlement. Stored mineral intake is 12, 12, and
  13 at those boundaries. The prior intake comes through the pinned audit
  and its historical receipt. The two later mining notices and the four
  Society Grid Lab notices retain their own source and clocks. Three
  Satellite Summary samples record Hive Lab counts 11, 12, 15 and Nessus
  counts 0, 1, 3. Gaian Lab and Power each remain one. Counter data is
  limited to column, original OCR, bounds and ink RGB. The location index
  keeps each measured report counter and original builder site.
- The Colony (27,1) has 354 minerals on Nano Factory before the notice and
  35 at the native 933 completion notice. Direct original registry
  readbacks place project 92 there at completion, after the acknowledgment,
  and in the final world. The settled follow-up queue is prototype 131,
  ECM Stasis Garrison. Direct native registry coverage starts at completion.

Run the asset-free tests from `tools/behavior-tests`.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t940
```

The owner can reproduce the normalized archive twice into fresh paths outside
the seal. The extractor reads the sealed files in place, checks the pinned
manifest of 161 sources, follow-on proof, original session, terminal and both
save receipts, and exclusively creates the named output. Two owner runs
matched byte-for-byte. The accepted normalized SHA-256 is
`21741c968869419362b9f3838ed753fb1375c65962bbdfdbf69f2edd68d0daca`.
Pass this value as `--expected-sha256` to verify a new extraction.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m state_trace.post_retirement_t940_extract \
  --root "$T940_SEAL" --out "$T940_FIRST"
PYTHONDONTWRITEBYTECODE=1 python3 -m state_trace.post_retirement_t940_extract \
  --root "$T940_SEAL" --out "$T940_SECOND"
cmp "$T940_FIRST" "$T940_SECOND"
```

The final native 941 checkpoint records 41 cities and 327 units.
TRACE940.SAV is 245,308 bytes with SHA-256
`06766a615d4a445776fb8a9b55d8c9aaf58931cae210dadd73cb1f9046092443`.
[Normalized archive](post-retirement-campaign-observations/citizen-gaian-my3041.json)
