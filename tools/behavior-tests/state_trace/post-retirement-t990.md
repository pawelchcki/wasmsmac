# Original Crossfire T980–T990 continuation

This uninterrupted route spans native 981–991 and MY3081–3091. It preserves
11 settled worlds, 88 named checkpoints, all seven faction slots, native
actor and city geometry, queues, terrain and world digests, and both
standard original Save Game receipts. All 96 scoped journal entries are
retained, including 86 clicks and ten ordinary Turn Complete actions.
Workforce projection remains strict throughout the current tranche.

- The original MY3090 Hercules recession notice has its exact source
  world, observed glyphs, and OK at [182,422,840,442]. The acknowledged
  [511,432] is journal entry 3476. The audit preserves the historical
  MY3070 onset as a separate witness and retains its exact observed text,
  source, and historical acknowledgment. The two displayed years and
  native clocks are each 20 apart. Native actor counts are independent
  observations and the notices establish no underlying trigger.
- Ten Chief Economist notices and eleven settled Market endpoints retain
  all seven directly read channels, both HQs, and the original source
  and native clocks. The MY3083 pending notice records Hive treasury
  2768 at native 982. Settled native 983 records 692. The previously
  measured deadline 990 passes with active deadline 1009 at native 990
  and 1010 at native 991. The last notice displays MY3110 and has stake
  1000, Hive treasury 8820 and Gaian treasury zero. The Hive HQ remains
  slot zero at (1,3).
- Eleven settled samples preserve zero Gaian treasury and the same two
  city facility sets. The sealed bracket receipt contributes 93 samples.
  Each original row retains the line ordinal and digest, time and input
  cursor, native context and directly measured balances and market fields
  for all seven factions.
- Eight orbital notices carry exact matched control and builder receipts.
  Other orbital frames within a year are grouped by source label and sorted
  by name. Their relative order and click pairing are unavailable in this
  evidence. Riot stages retain the native city at (0,38) and have no inferred
  controls. The 96-entry journal retains its own chronology.
- Native Gaian Nanometallurgy stays target 15 and progresses from 63 to
  165 labs. The per-year stocks show ten added labs per year through MY3089,
  then eleven per year at MY3090 and MY3091. All seven original research
  rows remain in the native worlds and annual research receipt.

The index exposes 96 journal points and 19 linked original controls.
It also includes four historical onset rectangles and the original
MY3070 acknowledgment. The final Save Game has its own six measured
rectangles and receipt. There are 44 HQ points, 132 directly read
installed facility points, eight original orbital builder sites and
20 riot-stage sites.

Native 991 records 40 cities, 593 actors and two living factions.
TRACE990.SAV is 258,840 bytes with SHA-256
`4a50dca36a388d4f5d3cda3632533e785a7f7f657d1f4d6a9d8c0fc04ca73a30`.

Run from `tools/behavior-tests`.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t990
```

The owner can regenerate twice into fresh paths outside the 253-file seal.
The extractor authenticates the manifest, original timeline, used files,
two saves and terminal. The tar digest records owner-verified provenance.
The two owner extractions produce normalized SHA-256
`7c8ede77d51000383d76a7a859895c07c78dd2cd067c2b7a4373f5d6425bbf52`.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m state_trace.post_retirement_t990_extract \
  --root "$T990_SEAL" --out "$T990_FIRST"
PYTHONDONTWRITEBYTECODE=1 python3 -m state_trace.post_retirement_t990_extract \
  --root "$T990_SEAL" --out "$T990_SECOND" \
  --expected-sha256 7c8ede77d51000383d76a7a859895c07c78dd2cd067c2b7a4373f5d6425bbf52
cmp "$T990_FIRST" "$T990_SECOND"
```
