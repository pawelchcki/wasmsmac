# Original Crossfire T1030–T1040

The owner-only extractor projects one uninterrupted original campaign into 46 stages, including eleven settled maps at native 1031–1041 (MY3131–3141). It keeps all seven native faction slots, strict workforce, city and actor positions in original map tiles, queues, design registry, and terrain and world digests. Source-label years and native clocks are separate. The final strict sample has 40 cities and 1,310 actors. The Gaian research target stays 20, with labs 99→209 and no new technology award in the observed tranche.

From `tools/behavior-tests`, project the owner seal twice to distinct outputs and compare the reported digests.

```sh
python3 -m state_trace.post_retirement_t1040_extract \
  --root "$OWNER_T1040_SEAL" --out "$NORMALIZED_T1040" \
  --expected-sha256 2eefe890f7dbce0ca44d3cdd47465150e8978540453e90fdd480d61086e92d61
```

The owner-only manifest pins 168 sources. The extractor checks each consumed member's size and digest. The output must be outside the seal and is created exclusively. The exact frozen public T1030 archive is read from the adjacent campaign archive directory by default. Use `--prior-archive` for another exact copy and `--expected-sha256` after independently pinning the normalized digest.

The journal contains 42 actual points, including ten ordinary Turn Complete inputs. Action 3818 confirms the older TRACE1030 save. Its link uses `audit.seam_input` and the verified start stage's `paint_witnesses` from the exact frozen T1030 archive and sealed older Save Game receipt. TRACE1040 has independently measured filename ink and caret, a 296,124-byte save, and 107 unchanged prior saves. The current confirmation ordinal 3892 has no point in the scoped journal.

The Children of Earth population message shares the exact MY3140 Market notice frame and is recorded as HUD text. The four measured capital rows stay at population 14, with 12 workers, two specialists, worked mask 8191, and nutrients 66, 66, 80, and 94. The terminal read confirms Hab Complex installed and Habitation Dome absent. No Dome construction was attempted.

The Yang Mine notice links its actual OK click to the measured pending frame and preserves its acknowledgment after-frame and separate following pending view. The native queues at [21,9] are −41/130, −41/3, and −30/17. A separate terminal receipt confirms local facility 41 at the same Hive site. The notice stage uses `original_builders.current_original_cities`. The later facility uses `audit.survey_pods.observations[0].terminal_city`, with `base`, `city_name`, `labels`, and `installed_facility_ids`. The capital's terminal witness uses `audit.population_boundary.terminal_city.installed_facility_bits` for the two checked IDs. The scope contains no verified global launch or satellite-count observation.

Ten current Market notices keep measured controls, their native channels and both HQs. Final original deadline is 1060, stake 1,000, Hive treasury 67,589, and Gaian treasury zero. The sealed earlier reserve audit retains its three source-qualified pairs. At the further seventeen-year interval, the n1033 pending and n1034 settled Hive treasury is 48,758 in both, with stake 1,000 and deadline 1053. These observations establish no periodic reserve rule or cause. Capital-riot controls lack independently measured bounds, so their journal points remain unlinked.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t1040
```
