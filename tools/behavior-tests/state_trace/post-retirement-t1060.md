# Original Crossfire T1050–T1060

The owner-only extractor projects 46 stages, including eleven settled maps at native 1051–1061 (MY3151–3161). It retains strict workforce, all seven faction slots, native city and actor positions, queues, design registry, and terrain and world digests. The 1024×768 physical viewport comes from the original campaign provenance. The final strict sample has 40 cities and 1,521 actors. Gaian research ends at target 31 with 171 labs and no new award in this tranche.

From `tools/behavior-tests`, project the owner seal twice to distinct outputs and compare the reported digests.

```sh
python -m state_trace.post_retirement_t1060_extract \
  --root "$OWNER_T1060_SEAL" --out "$NORMALIZED_T1060"
```

The owner-only manifest pins 168 sources. The extractor checks each consumed member's size and digest. The output must be outside the seal and is created exclusively. The exact frozen public T1050 archive is read from the adjacent campaign archive directory by default. Use `--prior-archive` for another exact copy and `--expected-sha256` after independently pinning the normalized digest.

The journal retains 42 original points, including ten ordinary Turn Complete inputs. Action 3973 is the older TRACE1050 confirmation. Its rectangle resolves through `audit.seam_input` and the verified start stage's frozen T1050 `paint_witnesses`. TRACE1060 has measured filename ink and no separate measured caret. Confirmation ordinal 4047 is outside the journal. The retained inventory receipt records 110 unchanged preexisting files and 107 scheduled primary saves. The separate fork's `OAK010.SAV` is represented by name, size, hash and scope. The previous menu inventory is an audit reference, and its file is absent from the current seal.

The original MY3161 Market notice has native clock 1060. The first strict settled sample at 1061 records Hive treasury 31,785 after 127,071 pending, with stake 1,033, deadline 1080 and the same measured Hive HQ. The settled value exceeds the floored quarter by 18. The sealed earlier audit records three other pairs and a separate unchanged n1034 pair. These samples establish no reserve mechanism or periodic rule. All ten current Market notices keep measured paint, exact native channels and source-qualified pre-click evidence.

At the Leader's Horde [19,5], the measured queue is −41/140 before, −41/16 pending, −30/29 settled, and design 133/71 at the end. The genuine OK point resolves to the measured original rectangle. The acknowledgment after-frame matches the separately named next pending view. The terminal witness confirms local facility 41 at the same native site through `audit.survey_pods.observations[0].terminal_city`, and the notice uses `original_builders.current_original_cities`. This is a local facility observation. The scope contains no verified global launch, separate OK label glyph bounds, or independently measured capital-riot control rectangles.

The two independent owner projections produced the archived digest
`dddb18fbdc71188e03fdc51e468cadd0e49c0006254af531f4fd488aba171d46`.
The focused suite reads the normalized archive and checks its native,
physical, reserve and cadence evidence.

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_post_retirement_t1060
```
