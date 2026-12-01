# Original Crossfire T1070–T1080

The owner-only extractor projects 47 stages, including eleven strict settled maps at native 1071–1081 (MY3171–3181). It preserves all seven faction slots, native city and actor positions, queues, design registry, and terrain and world digests. The 1024×768 physical viewport comes from the pinned original campaign provenance. The final strict sample has 40 cities and 1,838 actors. Gaian research ends at Frictionless Surfaces, target 14 with 121 labs, and the interval records no new Gaian technology.

From `tools/behavior-tests`, project the owner seal twice to distinct outputs and compare the reported digests.

```sh
python -m state_trace.post_retirement_t1080_extract \
  --root "$OWNER_T1080_SEAL" --out "$NORMALIZED_T1080"
```

The owner-only manifest pins 172 sources. The extractor checks the size and digest of each consumed member. The output must be outside the seal and is created exclusively. The exact frozen public T1070 archive is read from the adjacent campaign archive directory by default. Use `--prior-archive` for another exact copy and `--expected-sha256` after independently pinning the normalized digest.

The journal contains 47 original points, including ten ordinary Turn Complete inputs. Action 4134 confirms the older TRACE1070 save and resolves through `audit.seam_input` using the frozen measured control. The next five points, indices 4135–4139, belong to the same-year availability check. Its sidecar references are under `audit.same_year_extension`. The original picker was cancelled and the extension receipt verifies the unchanged native world when the map closed. Detailed controls and paint remain in the independently normalized sidecar. The first ordinary turn is action 4140.

TRACE1080 retains its named filename and controls, separately identified pre-confirmation frame, receipt ordinal 4213, mode 0600 and 323,580-byte save. Prior inventory comparison and the confirmation receipt account for 112 unchanged files and 109 scheduled primary entries. The separate Workshop fork's `OAK010.SAV` inventory entry stays outside that cadence.

The Space Elevator's native registry changes from −1 in the prior authorization and overlap to slot 3 in the completion modal, first settled sample and terminal sample. The site is Hive U.N. Headquarters [14,60]. The measured completion notice, the actual acknowledgment pre-click image and the following pending screen have separate source references. Queue and installed-city geometry use `named_project_readback`. No project effects were measured.

Ten original Market notices preserve measured paint and source-qualified pre-click frames. The first measured stake transition is 1,033 to 1,072. The n1072 pending and n1073 settled Hive treasuries are both 70,402, and final Hive treasury is 101,725 with stake 1,072 and deadline 1100. Both original HQs and all faction channels are retained. The trace establishes no general stake or treasury rule. Capital-riot controls lack independently measured bounds, so their journal points remain unlinked.

The two independent owner projections produced the archived digest
`8388316d7e76a6e186a0cf86807db3cabf11b1537a2cc8183b49dcb281579aab`.
The focused suite verifies the native, physical, project, market and save
evidence in that digest and resolves the five measured sidecar inputs.

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_post_retirement_t1080
```
