# Original Crossfire T1100–T1110

The owner-only extractor projects 45 stages, including eleven strict settled maps at native 1101–1111 (MY3201–3211). It preserves all seven faction slots, native city and actor positions, queues, design registry, and terrain and world digests. The physical viewport uses the pinned campaign dimensions of 1024×768. The strict final sample has 37 cities and 1,837 actors. Gaian research ends at target 48 with 155 labs and no new award. Ten measured Market notices retain their native channels and source-qualified controls. Hive's final treasury is 214,884, with stake 1,112 and deadline 1130.

From `tools/behavior-tests`, project the owner seal and its mirror to distinct outputs and compare the reported digests.

```sh
python -m state_trace.post_retirement_t1110_extract \
  --root "$OWNER_T1110_SEAL" --out "$NORMALIZED_T1110"
```

The owner-only manifest pins 182 members. The extractor checks the size and digest of each consumed member. The output must be outside the seal and is created exclusively. The exact frozen public T1100 archive is read from the adjacent campaign archive directory by default. Use `--prior-archive` for another exact copy and `--expected-sha256` after independently pinning the normalized digest.

The campaign journal retains 40 physical inputs, including ten ordinary Turn Complete inputs. Action 4366 confirms TRACE1100 and resolves through `audit.seam_input` using the frozen measured control. The prior and current top-level save inventories differ only by TRACE1100. The TRACE1110 receipt records 115 byte-exact preexisting files, and the primary cadence has 112 scheduled entries through T1110. The independent Workshop fork's unchanged `OAK010.SAV` inventory metadata stays outside that cadence. TRACE1110 retains measured named-frame paint, a distinct confirmation frame, ordinal 4439, and its 322,628-byte save.

`audit.dust` links the abatement notice and measured OK to the original world and pre-click frame. The opening weather row cites the pinned earlier asteroid audit because its standalone receipt is outside this seal. At settled n1107 the dust word is 1 and Gaian city energy is 3 and 2. At the n1108 pending notice the dust word is zero and energy is still 3 and 2. First settled n1108 reads energy 4 and 3, which persists through the terminal observations. City intake rows retain their native slots and tiles.

`audit.recovery.transport_controls` retains original messages 8–11. Messages 8 and 9 overlap campaign inputs 4381 and 4383. Messages 10 and 11 are independent accepted click receipts with no campaign journal ordinal. The associated riot offer and Proceed-focused frames resolve through `audit.recovery.riot_frames`. The latter has no native checkpoint. Both independently sampled complete worlds are checked against settled MY3204, with 37 cities and 1,722 actors, before the next genuine Turn Complete at 4387. No additional riot rectangles are inferred.

The recovery audit preserves the three typed mapped-span results and the scoped stock restoration receipt. Two sampled spans matched the pinned stock file and the third differed at 879 bytes. The receipt records 1,652 restored stock members, one withheld path for the custom map, and 123 unchanged save payloads. These comparisons establish no full-mapping identity or cause of the mismatch. The ordinary original checkpoint guards still apply.

The two independent owner projections produced the archived digest
`f777b441fc205cb6f6531f7db1a2a9a4c3e50761ed76974e1fec7893552a9545`.
The original riot paint reader independently measured 13 elements in
both the offered and Proceed-focused frames. The original owner and
recovery copies produced the same typed geometry digest
`e186230fff99e9e9920ed09c54d6dc4b0798e8b739a372369e90fa6627fb2afc`.
The location index links the two separate Windows acknowledgments to
those measured controls. The original campaign journal retains its gap.

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_post_retirement_t1110
```
