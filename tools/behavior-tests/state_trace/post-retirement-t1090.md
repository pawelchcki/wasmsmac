# Original Crossfire T1080–T1090

The owner-only extractor projects 46 stages, including eleven strict settled maps at native 1081–1091 (MY3181–3191). It preserves all seven faction slots, original city and actor positions, queues, design registry, and terrain and world digests. The 1024×768 physical viewport comes from the pinned original campaign provenance. The final strict sample has 40 cities and 1,953 actors. Gaian research ends at target 14 with 231 labs, with no new award.

From `tools/behavior-tests`, project the owner seal twice to distinct outputs and compare the reported digests.

```sh
python -m state_trace.post_retirement_t1090_extract \
  --root "$OWNER_T1090_SEAL" --out "$NORMALIZED_T1090"
```

The owner-only manifest pins 163 sources. The extractor checks the size and digest of each consumed member. The output must be outside the seal and is created exclusively. The exact frozen public T1080 archive is read from the adjacent campaign archive directory by default. Use `--prior-archive` for another exact copy and `--expected-sha256` after independently pinning the normalized digest.

The journal contains 42 original points, including ten ordinary Turn Complete inputs. Action 4213 confirms TRACE1080. Its measured control is linked via `audit.seam_input` using the frozen T1080 paint witness. TRACE1090 retains the measured filename ink and caret, a separate pre-confirmation frame, receipt ordinal 4287, and its 329,560-byte save. The current receipt records 113 unchanged preexisting files, and the scoped inventory supports 110 scheduled primary saves through T1090. TRACE1080 is the newly scheduled member since the prior tranche. The earlier runtime inventory itself is outside this seal, so the extractor checks the retained TRACE1080 against its sealed digest and does not repeat a full historical inventory comparison. The unchanged separate Workshop fork entry `OAK010.SAV` stays outside primary cadence.

The MY3188 severe hail notice names the Hive Hole of Aspiration at native slot 25, [1,7]. `audit.hail` joins seven original boundaries to the same named city and the 21 measured radius positions, with per-phase native rows. `scoped_tiles` exposes the two affected tiles at each stage. The extractor checks all seven native grids for the exact Solar census 9, 9, 7, 7, 7, 7, 7, and verifies that the loss boundary changes only Solar bit 64 in the two affected rows at [0,6] and [3,5]. The prior Market frame, hail paint frame, actual input frame and following screen keep distinct source references. The audit separately reports 506 contemporaneous item changes. The samples establish no attribution for those changes or general hail rule.

Ten Market notices keep their original measured paint and source-qualified input frames. Final Hive treasury is 140,474, stake is 1,072 and deadline is 1110. The archive retains all faction channels and both original HQs. Capital-riot controls lack independently measured bounds, so their journal points remain unlinked.

The two independent owner projections produced the archived digest
`30f075fd25af24e9f5dd75bd800ab99362876f90bcbf77aa66a419276d8a903e`.
The focused suite verifies the native, physical, solar, and cadence
evidence in that digest and resolves the original radius locations.

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_post_retirement_t1090
```
