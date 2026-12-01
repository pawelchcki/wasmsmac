# Original Crossfire T960–T970 continuation

This uninterrupted route covers native 961–971 and MY3061–3071. The
normalized archive contains 11 settled maps, 43 named checkpoints, all seven
factions, native city and actor positions, queues, and terrain and world
digests. The 51 scoped controller inputs include ten ordinary Turn Complete
actions. The owner-reported tar digest is provenance. Extraction authenticates
the pinned directory manifest and used files.

- Six Hive Market notices display MY3082, MY3084, MY3087, MY3088, MY3089,
  and MY3090. Their original native turns are 962, 964, 967, 968, 969,
  and 970. Stakes are 1358, 1342, then 1000 in each later notice. The
  six notices carry original painted lines and OK bounds. Market witnesses
  preserve all seven channels and both installed HQ sites. Settled MY3067
  lacks a strict market witness. The later pending native 967 Market notice
  has its own strict sample.
- The already-dispatched orbital acknowledgment is `recovered_input`.
  It remains outside the ordinary journal. The epidemic acknowledgment,
  Riot Proceed and Riot confirmation have both ordinary journal records and
  independent transport witnesses. The epidemic report says six squares
  and states a hospital or advanced medical facility exception. The
  same-site population changes are observations across these boundaries.
  Two strict refusals and three equal byte-table digests support the bounded
  projection. Slots 14, 20 and 27 have unavailable workers on specific
  native 967 receipts. All three are still unavailable at the next Geosync
  notice, only slot 27 is unavailable at the next Nessus notice, and the
  later Market notice is strict at the same native clock. The following
  settled native 968 has its own strict recovery receipt.
- Orbital builds retain measured control proof where the original
  receipt matches the regions of a measured frame. The later Riot and
  Hercules checkpoints retain their original worlds and omit rectangles
  where the sanitized source lacks a narrow control receipt. The
  Hercules stage carries no inferred orbit interval or effect.
- Both original Energy Banks endpoints preserve the displayed budgets at
  Children of Earth and Resplendent Oak. Reserves move from 49 to 0.
  Displayed income, maintenance, loans and net are 9, −16, 0 and −7/year at
  both endpoints. The separate fresh T960 load provides only the independent
  baseline for checking the two installed facility sets against live T970.
  The original manual Save Game confirmation and later budget inputs have
  separate source records.

The location index records 58 original input points, with 22 linked to
measured controls. It includes the three separately documented transports,
manual Save confirmation, and five later budget inputs. It also exposes
34 headquarters sites, four report city sites, 24 installed facility sites,
18 repeated raw workforce observations, three affected-city sites, eight
observed population-change sites, and 14 native orbital builders.

Native 971 records 40 cities, 513 actors and two living factions. Gaian
target 29 progresses from 103 to 193 labs over the ten ordinary turns.
TRACE970.SAV is 254,680 bytes with SHA-256
`6c15250e1faad34aa7ddecdefea7e537fa54a15e263199f1de3e8d166748745e`.

Run from `tools/behavior-tests`.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t970
```

The owner can regenerate twice into fresh output paths outside the seal.
Both owner extractions produce normalized SHA-256
`2da221ece3f646bff8e31112198883cae5f1e2f7a8ebdc76af2041ac7922f7ae`.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m state_trace.post_retirement_t970_extract \
  --root "$T970_SEAL" --out "$T970_FIRST"
PYTHONDONTWRITEBYTECODE=1 python3 -m state_trace.post_retirement_t970_extract \
  --root "$T970_SEAL" --out "$T970_SECOND" \
  --expected-sha256 2da221ece3f646bff8e31112198883cae5f1e2f7a8ebdc76af2041ac7922f7ae
cmp "$T970_FIRST" "$T970_SECOND"
```
