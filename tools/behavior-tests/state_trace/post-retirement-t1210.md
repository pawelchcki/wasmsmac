# Original Alien Crossfire T1200–T1210

The first runtime supplies MY3301–3307 and six ordinary turns. The
continuing recovery runtime supplies MY3307–3311 and four ordinary turns.
Both MY3307 settlements are retained under distinct epoch IDs. The two
stock autosave Load receipts separately authenticate the boundary. The
first load is validation-only and contributes no settlement or journal
entries. The second load starts the continuing runtime. The compared
extended fields agree except for the inactive diplomacy peer slot 2→0.
The archive keeps both selector and summary frame receipts and measured
controls, with no manufactured Load action ordinal.

The 12 epoch-scoped settlements represent 11 distinct years and 11 unique
normalized world bodies. Every settlement retains native city and actor
locations, queues, registry and all seven research rows. Native tile
visibility is unavailable in this typed schema. Its terrain digest and
direct native positions are retained. The 85 journal rows include ten
ordinary turns, 37 clicks, and one keypress. The current Save at recovery
action 37 has a distinct named frame, original pre-click frame, Save
receipt and transport digest. The owner proof attests the previous
runtime save-directory destination and 126 unchanged prior files. The
extractor checks the typed receipt, with filesystem mode and actual save
bytes left to owner-side attestation.

The MY3306 Quantum Machinery award, chooser and Neural Grafting selection
retain their original native fields and sourced click points. The typed
bundle contains no measured card count, list of all offers or card bounds.
The MY3308 Nessus and MY3310 Hercules notices retain their measured
headlines, native scope, OK geometry and source-specific point. Neither
notice frame matches the journal pre-click digest, so neither acquires
an inferred action index. The Hercules text is an original forecast.

From tools/behavior-tests, run the extractor once per owner-projected typed
bundle using the same frozen T1200 archive. Each output must be a new file.
The only upstream reads are the typed JSON and frozen public archive.

```sh
python -m state_trace.post_retirement_t1210_extract \
  --typed "$T1210_TYPED_FACTS" --prior-archive "$T1210_PRIOR_ARCHIVE" --out "$OUTPUT"
python -m state_trace.post_retirement_t1210_extract \
  --typed "$T1210_RECOVERY_FACTS" --prior-archive "$T1210_PRIOR_ARCHIVE" --out "$MIRROR_OUTPUT"
cmp "$OUTPUT" "$MIRROR_OUTPUT"
python -m unittest -v test_post_retirement_t1210
```

Export T1210_TYPED_FACTS, T1210_RECOVERY_FACTS and T1210_PRIOR_ARCHIVE for
the focused tests. The reproduced normalized output is 5,081,251 bytes,
with SHA-256
6452936e3589bd24029b043cf4ab8193f077edc26ef9fa04e9cb9904f8594ef0.

The [separate measured geometry](recovered-campaign-observations/citizen-gaian-my3311-geometry.json) keeps the actual MY3306 award and all three painted research cards on their original pre-click frames. It also checks equal RGB regions in the named and actual Save frames and in the MY3310 Hercules notice and actual action 23 frames. The original Nessus region match remains incomplete. The two complete original archives independently produce the same supplemental geometry digest `12d7a324fdc888458f7d4278dd876632ba893857183a25d55b6fd1cc31dae8f4`.
