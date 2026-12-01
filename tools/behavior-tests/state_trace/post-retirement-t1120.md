# Original Crossfire T1110–T1120

The owner-only extractor projects 49 stages, including eleven strict settled maps at native 1111–1121 (MY3211–3221). It preserves all seven faction slots, native city and actor positions, queues, design registry, and terrain and world digests. The physical viewport uses the pinned original campaign dimensions of 1024×768. The final strict sample has 37 cities and 2,007 actors. Gaian research ends at target 48 with 265 labs and no new award. Ten Market notices retain their measured controls, and Hive's terminal treasury is 255,166 with stake 1,112 and deadline 1140.

From `tools/behavior-tests`, project the owner seal and its mirror to distinct outputs and compare the reported digests.

```sh
python -m state_trace.post_retirement_t1120_extract \
  --root "$OWNER_T1120_SEAL" --out "$NORMALIZED_T1120"
```

The owner-only manifest pins 172 members. The extractor checks the size and digest of each consumed member. The output must be outside the seal and is created exclusively. The exact frozen public T1110 archive is read from the adjacent campaign archive directory by default. Use `--prior-archive` for another exact copy and `--expected-sha256` after independently pinning the normalized digest.

The campaign journal retains 45 physical inputs, including ten ordinary Turn Complete inputs. Action 4439 confirms TRACE1110 and resolves through `audit.seam_input` using the frozen measured control. The prior and current top-level save inventories differ only by TRACE1110. The TRACE1120 receipt records 116 byte-exact preexisting files, and the primary cadence has 113 scheduled entries through T1120. The independent Workshop fork's unchanged `OAK010.SAV` inventory metadata stays outside that cadence. TRACE1120 retains the measured named-frame glyph and separate confirmation frame, ordinal 4519 and its 331,468-byte save.

`audit.capital_nutrient` joins the MY3216 notice and actual OK with the recorded capital radius, eight sourced center rows, and seven settled intake samples. The extractor checks all 21 source radius positions against the prior native grid. The pending comparison checks that the center [0,38] is the only sampled tile in that radius that lost bit 1024. The center rows are exposed as `scoped_tiles`. The capital remains in slot 35 with worked mask 8191. Pending intake is 42/2/4 and first settled intake is 40/2/4, which persists through T1120. Oak remains 33/2/3 and the observed dust word stays zero. These observations establish no general nutrient or terrain rule.

`audit.society_grid` joins the three measured Sky Hydroponics Lab, Nessus Mining Station and Orbital Power Transmitter notices to the corresponding prior, pending and settled queues. The notice stages expose the Hive site [17,13] through `original_builders.current_original_cities`. The pinned historical audit records slot 26 at that site, and the current original rows record slot 23. The trace records these three orbital completions at that city. Global orbital counts remain outside this capture.

From MY3212 through MY3221, ten Riot offers and ten Proceed selections each include thirteen measured original elements. The sealed frames match the byte-exact original pre-action frames for all twenty journal points. Proceed at [511,452] lies in [183,442,838,462]. OK at [675,482] lies in [514,472,838,492]. Focus moves from Zoom to Proceed on each observed pair.

The published-archive validator runs without environment variables. To rehearse the typed evidence and the frozen prior seam locally, run:

```sh
PYTHONDONTWRITEBYTECODE=1 \
T1120_SANITIZED_FACTS=/tmp/wasmsmac-owner-sanitized-t1120-facts-dec01.json \
T1120_PRIOR_ARCHIVE="$PUBLIC_T1110_ARCHIVE" \
python -m unittest -v test_post_retirement_t1120
```
