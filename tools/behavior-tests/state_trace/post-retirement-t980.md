# Original Crossfire T970–T980 continuation

The original route spans native 971–981 and MY3071–3081. It retains 11 settled worlds, 65 named checkpoints,
both original Save Game receipts, and all 78 scoped journal
entries, including 68 clicks and 10 ordinary Turn Complete actions. Full
native worlds preserve the seven faction slots, city and actor positions,
queues, terrain digest, and world identity. Workforce projection is strict
throughout this tranche.

- At MY3075 the Probability Mechanics award changes the native Gaian target
  and labs from 29/220 to −1/224 and adds owned technology 29. The award
  preserves the Tachyon Field, Probability Sheath (6), and Nanometallurgy
  glyphs and the measured OK. The original picker displays Nanometallurgy,
  Planetary Economics, Unified Field Theory, and Field Modulation. The
  evidence has measured title glyphs for all four and the full focused
  Nanometallurgy card. The [153,312] click selects native target 15 with five
  accumulated labs. The native annual values are preserved through 63 labs
  at MY3081. Net stock gains on target 15 are nine at MY3076–3077 and ten
  at MY3078–3081. The source establishes those gains and leaves the rate
  mechanism unresolved.
- Nine original Chief Economist notices carry measured paint and all-seven
  Market channels. Eleven settled market endpoints carry direct readbacks,
  including the T970 seam. The final notice displays MY3100 and records
  deadline 1000, stake 1000, and Hive treasury 1219, followed by settled
  2199. The original HQ is The Hive, slot 0 at (1,3). Gaian reserves are
  zero, and both Gaian city facility sets match throughout the eleven
  measured settlements.
- Orbital and riot checkpoints retain their original source labels and full
  worlds. Five repeated Society Grid orbital notices have exact measured
  control and builder receipts. Other orbital frames within a year are
  grouped by source label and sorted by source name. Their relative order
  and click pairing are unavailable in this evidence. The journal itself
  retains exact chronology. Riot stages retain the native city at (0,38)
  and have no inferred control rectangles.

The index exposes 78 actual input coordinates with 16 control links,
42 original HQ points, 132 named installed facility points, five native
orbital builder sites and 20 riot-stage sites. The six measured Save Game
rectangles retain their separate frame digest and Save Game receipt.
Research locations include all four title glyphs and the focused card.

Native 981 records 40 cities, 571 actors, and two living factions.
TRACE980.SAV is 257,696 bytes with SHA-256
`811f2dda21e1a34015d33cb79517dbf749af77fa8fcd99d721cf3695f9c87002`.

Run from `tools/behavior-tests`.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t980
```

The owner can regenerate twice into fresh paths outside the 199-file seal.
The extractor authenticates the manifest, original timeline, used files,
two saves and terminal. The tar digest records owner-verified provenance.
The two owner extractions produce normalized SHA-256
`fe18ae837bfe1153f421c16a1bb02125e0a81462f9bde7bc72d39ea101dc90d7`.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m state_trace.post_retirement_t980_extract \
  --root "$T980_SEAL" --out "$T980_FIRST"
PYTHONDONTWRITEBYTECODE=1 python3 -m state_trace.post_retirement_t980_extract \
  --root "$T980_SEAL" --out "$T980_SECOND" \
  --expected-sha256 fe18ae837bfe1153f421c16a1bb02125e0a81462f9bde7bc72d39ea101dc90d7
cmp "$T980_FIRST" "$T980_SECOND"
```
