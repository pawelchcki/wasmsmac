# Original Crossfire T1020–T1030

The owner-only extractor projects this uninterrupted original tranche into 52 stages, including eleven settled maps at native 1021–1031 (MY3121–3131). Each world retains all seven native faction slots, strict workforce, city and actor positions in original map tiles, queues, design registry, and terrain and world digests. Source-label years and native clocks are separate. The final strict sample has 40 cities and 1,099 actors.

From `tools/behavior-tests`, the owner can project the seal twice to distinct outputs and compare the reported digests.

```sh
python3 -m state_trace.post_retirement_t1030_extract \
  --root "$OWNER_T1030_SEAL" --out "$NORMALIZED_T1030" \
  --expected-sha256 60b9aa70da87e01691a8ec1dbe87113d71d392f8fb6df2867fb72a7289ad5832
```

The owner-only manifest pins 193 sources. Each consumed member is checked for its size and digest. The output must be outside the seal and is created exclusively. The extractor reads the exact frozen T1020 archive from the adjacent campaign archive directory by default. Use `--prior-archive` for another copy of that public archive and `--expected-sha256` to check the independently accepted digest `60b9aa70da87e01691a8ec1dbe87113d71d392f8fb6df2867fb72a7289ad5832`.

The journal retains 47 original points, including ten ordinary Turn Complete inputs. Action 3735 confirms the older TRACE1020 save and is indexed through `audit.seam_input` and the verified start stage's `paint_witnesses`. Its paint comes from the exact frozen T1020 archive and is checked against the sealed older Save Game receipt. The current TRACE1030 receipt supplies ordinal 3818, 106 unchanged prior saves, and a 285,152-byte save. Current filename ink is measured, with no separate caret or click point in scope.

The MY3122 science evidence preserves the actual Matter Compression award, its measured linked-technology text and equipment, the two genuine chooser cards, default focus, and the original right-card click selecting Unified Field Theory. The award and chooser have distinct measured frames. Native Gaian ownership adds tech 19, and target and labs move from 19/238 to −1/249 to 20/0. Settled Gaia ends at 20/99 and Hive at 88/1973. No workshop availability or research rule is established by these samples.

The four Survey Pod notices retain their independently measured headlines, OK bounds, and before, after, and following-decision frame receipts. Their native previous, pending, and settled queues use project IDs −41, −41, and −30. The separate native-1031 installed-facility receipt confirms facility 41 at each same Hive site. These are local base facilities. The scope contains no verified global satellite-count or launch measurement.

Ten current market notices retain the original measured headlines and acknowledgments, all seven native channels, and both HQ sites. The final original sample has deadline 1050, stake 1,000, Hive treasury 41,217 and Gaian treasury zero. Ordinary input points remain in the journal. Named capital-riot stages retain native city evidence and have no independently measured control geometry in this scope.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t1030
```
