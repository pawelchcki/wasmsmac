# Original Crossfire T1130–T1140

The extractor preserves eleven strict settled worlds at native 1131–1141 (MY3231–3241), with all seven faction slots, native positions, queues, design registry and terrain digests. The physical viewport uses the pinned 1024×768 campaign dimensions. The terminal map is modal 0 with 37 cities and 2,048 actors, including 13 Gaian and 2,035 Hive actors. Gaia finishes at target 61 with 181 labs and zero reserves. Hive finishes at target 88 with 1,894 labs, treasury 307,519, stake 1,112 and deadline 1160. The archive identifies the cumulative figures as owner-reported across the full campaign.

From `tools/behavior-tests` in the pinned original observation environment, project the owner seal and its mirror to distinct outputs and compare the reported digests.

```sh
python -m state_trace.post_retirement_t1140_extract \
  --root "$OWNER_T1140_SEAL" --out "$NORMALIZED_T1140"
```

The owner-only manifest pins 289 members. The extractor checks each consumed member's size and digest. Output must be outside the seal and is created exclusively. The exact frozen public T1130 archive is read from the adjacent campaign archive directory by default. Use `--prior-archive` for another exact copy. Use `--expected-sha256` after independently pinning the normalized digest.

`original_journal` carries all 80 authoritative current rows. The follow-on proof starts with two prior-save entries and shares 78 exact rows with the authoritative action audit, which supplies the two current save entries. `original_inputs` and `audit.transport` retain the 45 real actions and accepted receipt digests. The extractor checks the private controller target for equality and exports only the stable-window result. TRACE1140 confirmation 4852 remains in the current journal. The save is 333,600 bytes and the receipt verifies 118 unchanged earlier files and 115 scheduled primary saves. The separate Workshop fork's save stays outside primary cadence.

`audit.collapse` retains 18 scoped Oak observations and the 21 equal radius rows once. Each numeric offset-292 value comes from the authenticated 308-byte original city record. Pending n1137 pairs byte zero with mineral intake one. The first settled n1137 sample pairs byte zero with mineral intake two. The n1137 pending record is the capital riot offer. The recorded interval contains no separate observed expiry notice. Historical Oak receipts outside the current route retain their own source digests.

`audit.creche` records the separate original Oak protest and measured acknowledgment. The native definition identifies facility 2, its installed bit is absent, and the checked city and queue fields agree across the pending and settled samples. The notice reports increased drone activity. The direct drone count is unavailable.

`audit.orbital` preserves the two Morgan Collections notices, acknowledgment frame hashes and prior, pending and settled queue rows linked to the same Hive tile [1,53], slot 8. City geometry is exposed through `original_builders.current_original_cities`. Both Morgan notices and twenty capital-riot inputs bind their acknowledgments to independently measured original pre-action frames. The original TRACE1140 confirmation also retains its separately measured OK and Cancel faces and glyphs.

The preceding original TRACE1130 confirmation has a [supplemental measured layout](post-retirement-location-evidence/citizen-gaian-my3231-save-confirmation.json). Its four regions come from the original action 4772 pre-click frame and a byte-exact private mirror. The earlier named Save frame and its original archive digest remain preserved. The same location update exposes both independently sourced paused storm city intake sites.

The published-archive validator runs without environment overrides. To rehearse the typed evidence and frozen prior seam locally, run:

```sh
PYTHONDONTWRITEBYTECODE=1 \
T1140_SANITIZED_FACTS=/tmp/wasmsmac-owner-sanitized-t1140-facts-dec01.json \
T1140_PRIOR_ARCHIVE="$PUBLIC_T1130_ARCHIVE" \
python -m unittest -v test_post_retirement_t1140
```
