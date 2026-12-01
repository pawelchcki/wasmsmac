# Original Crossfire T1010–T1020

The owner-only extractor projects this uninterrupted original tranche into 48 checkpoint stages, including eleven settled maps at native 1011–1021 (MY3111–3121). It uses the campaign's strict workforce, seven-faction research, original actor and city tile coordinates, design registry, queues, and terrain and world digests. Native and source-label years are separate on named stages. The final strict sample has 40 cities and 928 actors. There are 44 measured journal points, including ten ordinary Turn Complete inputs.

From `tools/behavior-tests`, the owner runs the following against the sealed directory.

```sh
python3 -m state_trace.post_retirement_t1020_extract \
  --root "$OWNER_T1020_SEAL" --out "$NORMALIZED_T1020" \
  --expected-sha256 38a8a1831dbf5f0da9803454227b0ba69e131d250d951245db4bd350dd294f68
```

The root and accessed evidence files must be owner-only. The manifest pins 166 sources, and the extractor checks size and digest on each file it consumes. The output must be outside the seal and is created exclusively. Run twice with distinct output paths and compare the reported digests before freezing the archive. The normalized output SHA-256 is `38a8a1831dbf5f0da9803454227b0ba69e131d250d951245db4bd350dd294f68`. The extractor reads the frozen public T1010 normalized archive next to the campaign projections by default. `--prior-archive` accepts its exact-byte equivalent at another public path.

Action 3657 is the previous tranche's real TRACE1010 confirmation. The new seal supplies the click and the old Save Game receipt, and the frozen T1010 archive supplies the older named-frame paint. The link lives in `audit.seam_input` and resolves through the first verified map's `paint_witnesses`, independently of current-stage `input_control_links`. T1020's named frame measures the filename glyph and separate caret. Its receipt supplies actual ordinal 3735 and 105 unchanged prior saves. The scoped journal provides no point for 3735.

The reserve audit retains six separately witnessed seven-faction market readbacks. Historical n983 and n1000 settled frame and world references remain audit links because those source files are outside this seal. Both sides of the n1017 pair are in scope. The three pending-to-settled Hive balances are 2768→692, 26985→6746 and 37025→9256 at their respective unchanged stake and deadline. This establishes three arithmetic equalities at the paired samples. The route also records ten current notice deadlines and the final n1021 deadline 1040, stake 1000 and Hive treasury 17818. The journal and exact notice bounds support ten current acknowledgment links.

The annual census cross-checks owner and Hive design counts against native actor and location rows and every recorded design 131 queue site and mineral stock against the native queues. Hive grew from 751 to 908 sampled actors and its design 131 roster from 455 to 572. Gaian Matter Compression labs rose 128→238 across the eleven settled samples, and the original Hive target 88 ended at 1922 labs. Annual city receipts retain the checked byte at offset 292 and its native row digest, plus city coordinates and stored intake. Capital energy 4, Oak energy 3, both checked bytes zero, and globally stored dust zero are observed throughout. The extractor emits the selected byte only.

The named riot and orbital checkpoints preserve their native stages. This scope supplies no independent measured control rectangles for those named phases, so their journal points remain unlinked. It also supplies no new generalized market mechanism, production attribution, or climate rule.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t1020
```
