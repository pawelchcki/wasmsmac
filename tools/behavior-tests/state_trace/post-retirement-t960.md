# Original Crossfire T950–T960 continuation

The uninterrupted route covers native 951–961 and MY3051–3061. It contains
11 settled maps, 38 named checkpoints, all seven faction slots, native
city and actor positions, and both Save Game receipts. The 51 journal
inputs include 48 physical pointer actions and three keys. Ten of the
pointer actions complete ordinary turns. The 22 geometry links identify
measured original controls in the pre-input stages.

- Opening, cancelling and reopening Social Engineering preserves the
  sampled world and specialist state. Native local and viewport widget
  bounds are kept with the six arrows and three locks, separately from
  measured paint. A single Labs increase and OK changes the Gaian
  allocation from 50/0/50 to 40/0/60 with the same selected policies.
  Capital stored labs increase from three to four, and Oak stays at five.
  The two original Laboratory report digits read eight and nine.
  The Social estimate reads 28 turns before the change and 25 after it.
  The first ordinary settlement has target 29, accumulated labs 22
  from 13, and Gaian treasury 112 from 119. The Hive policy and pending
  policy exchange their third-axis values and reciprocal ratings, and
  Hive treasury changes from 1094 to 1453 on that observed turn.
- The three Hive Market notices occur at native 952, 957 and 960.
  The directly sampled stake, native deadline and treasury are
  1374/972/16, 1337/977/230 and 1374/980/444. The painted deadlines
  read MY3072, MY3077 and MY3080. All seven market rows and both HQ
  records remain attached to their observed stages. The Hive HQ is
  slot zero at (1,3). The samples leave the intervening market mechanics
  unresolved.
- The first Hive Power Transmitter notice names U.N. Headquarters
  (14,60). Stored energy at the site is 34 before and during the notice,
  then 35 at settlement. Three measured surveys show Hive Power
  0, 1, 13, Nessus 14, 15, 15, and Labs 15 throughout. Thirteen measured
  Power notices retain their own builders, native phase rows and frame
  digests. Normalized counters retain column, original OCR, bounds and
  ink RGB.
- Sparta Command (32,20), Hive slot one, has queue −106 and stocks
  1, 67, 165 and 303 at successive settled samples. The completion
  checkpoint bears the MY3055 source label and still has native clock
  954, with a positive installed Planetary Energy Grid registry and
  queue −106/51. Settled native 955 retains the registry and reads
  Pressure Dome, queue −26/51. The primary evidence is from the same
  uninterrupted original process. The earlier authorization is a
  historical source witness outside the eleven settled worlds.
- Children of Earth grows from ten to eleven. The directly observed
  worker adds tile (2,36) at MY3059. Both original city worker snapshots,
  their native map positions, and the original source receipt are indexed.

Final native 961 records 40 cities, 428 units, and two living factions.
Gaian Probability Mechanics ends at 103 labs and Hive Transcendent Thought
at 3600. TRACE960.SAV is 250,260 bytes with SHA-256
`d1e2247f0df7f24c7cd77e472170edd3cf010225646bd4f5d4b1619cf5497315`.

Run from `tools/behavior-tests`.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t960
```

The owner can regenerate twice into fresh output paths outside the seal.
The extractor checks the pinned 173-entry manifest, proof, original
session, referenced sources, final terminal and both Save Game receipts.
The two independent owner extractions produce normalized SHA-256
`db4c4cc1288c9707c8c4e3178a474f76e6f618e89a7f05bd1c915409fb9de15b`.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m state_trace.post_retirement_t960_extract \
  --root "$T960_SEAL" --out "$T960_FIRST"
PYTHONDONTWRITEBYTECODE=1 python3 -m state_trace.post_retirement_t960_extract \
  --root "$T960_SEAL" --out "$T960_SECOND" \
  --expected-sha256 db4c4cc1288c9707c8c4e3178a474f76e6f618e89a7f05bd1c915409fb9de15b
cmp "$T960_FIRST" "$T960_SECOND"
```
