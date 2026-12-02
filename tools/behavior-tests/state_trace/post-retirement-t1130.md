# Original Crossfire T1120–T1130

The extractor projects eleven strict settled worlds at native 1121–1131 (MY3221–3231). Full route worlds carry all seven faction slots, native positions, queues, design registry and terrain digest. The physical viewport uses the pinned 1024×768 campaign dimensions. The final strict sample has 37 cities and 2,048 actors, including 13 Gaian and 2,035 Hive actors. Gaia ends at research target 61 with 91 labs. Hive ends at target 88 with 4,681 labs, treasury 282,230, stake 1,112 and deadline 1150. The archive identifies the cumulative figures as owner-reported across the full campaign.

From `tools/behavior-tests` in the pinned original observation environment, project the owner seal and its mirror to distinct outputs and compare the reported digests.

```sh
python -m state_trace.post_retirement_t1130_extract \
  --root "$OWNER_T1130_SEAL" --out "$NORMALIZED_T1130"
```

The owner-only manifest pins 826 members. The extractor checks the size and digest of each consumed member. Output must be outside the seal and is created exclusively. The exact frozen public T1120 archive is read from the adjacent campaign archive directory by default. Use `--prior-archive` for another exact copy. Use `--expected-sha256` after independently pinning the normalized digest.

`original_journal` carries all 253 current entries in original order. `original_inputs` carries its 140 physical actions. `audit.transport` joins those actions to the ordered accepted transport receipts. `audit.click_frames` carries source-qualified pre-click frames for click actions. `input_control_links` contains only measured control geometry tied to witnessed actions. The earlier TRACE1120 confirmation is part of the frozen seam provenance. TRACE1130 confirmation 4772 stays in the current journal, and its distinct named and pre-click frames are both preserved. The lower-level original journal witness shares 251 exact rows with this tranche. Its leading two rows belong to the earlier save. The action and transport audit supplies the two current save rows. The save receipt records 117 unchanged preexisting files and 114 scheduled primary entries.

The MY3223 award is native n1123 with 281 labs. The actual four-card chooser and click establish Planetary Economics 61 with six labs. `audit.storm` records the observed paired Gaian energy phases and four measured Satellite Surveys. The paused pair reads 4 and 3. The next settled samples read 3 and 2, then 9 and 6, then 3 and 2. `audit.oak_industrial_collapse` retains the separate notice and settled Oak mineral sample of 1 after the earlier 2. The report counters, notices, and city observations carry their individual receipts.

`audit.orbital` has 78 distinct notices and acknowledgment indices. Twelve independently named notices retain native city geometry in `original_builders.current_original_cities` and sourced queue phases. The other 66 keep their frame and native source digests, normalized world fingerprint, owner census, and measured-control receipt without assigning a city. These observations contain no immediate pre-storm count, inferred count for a missing phase, or demonstrated allocation limit. The four reports each retain the original locations of four controls, nine rule lines and 35 counter glyphs. Counter OCR stays attached to its observed region and faction. All 78 orbital notice frames retain their measured dialog, title, illustration, OK face, OK glyph and headline locations. Each original acknowledgment is linked to its own exact pre-action frame. The compact notices retain the original pending-decision ordinal and the subsequent original click ordinal separately.

The published-archive validator runs without environment overrides. To rehearse the typed evidence and the frozen prior seam locally, run:

```sh
PYTHONDONTWRITEBYTECODE=1 \
T1130_SANITIZED_FACTS=/tmp/wasmsmac-owner-sanitized-t1130-facts-dec01.json \
T1130_PRIOR_ARCHIVE="$PUBLIC_T1120_ARCHIVE" \
python -m unittest -v test_post_retirement_t1130
```
