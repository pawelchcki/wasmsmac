# Original Crossfire T1090–T1100

The owner-only extractor projects 50 stages, including eleven strict settled maps at native 1091–1101 (MY3191–3201). It preserves all seven faction slots, native city and actor positions, queues, design registry, and terrain and world digests. The 1024×768 physical viewport comes from the pinned original campaign provenance. The final strict sample has 37 cities and 1,674 actors.

From `tools/behavior-tests`, project the owner seal twice to distinct outputs and compare the reported digests.

```sh
python -m state_trace.post_retirement_t1100_extract \
  --root "$OWNER_T1100_SEAL" --out "$NORMALIZED_T1100"
```

The owner-only manifest pins 174 sources. The extractor checks the size and digest of each consumed member. The output must be outside the seal and is created exclusively. The exact frozen public T1090 archive is read from the adjacent campaign archive directory by default. Use `--prior-archive` for another exact copy and `--expected-sha256` after independently pinning the normalized digest.

The journal contains 45 original points, including ten ordinary Turn Complete inputs. Action 4287 confirms TRACE1090 and resolves via `audit.seam_input` using the frozen measured control. The prior and current runtime inventories differ by the sealed TRACE1090 member. The TRACE1100 receipt preserves 114 prior byte-exact files, and the cadence has 111 primary scheduled entries through T1100. The independent Workshop fork's unchanged `OAK010.SAV` inventory metadata stays outside that cadence. The current save is 314,152 bytes, with measured named-frame paint and a separately sourced confirmation frame.

The original MY3195 award records Frictionless Surfaces, Cloaking Device, and the linked Quantum Power label. The sole observed chooser card was Secrets of the Human Brain. The actual choice sets target 48 and labs 0, with 11 at the next settled sample and 58 at the final sample.

`audit.asteroid` joins seven measured native boundaries to the original MY3198 notice and acknowledgment near Proletarian Knot. The preceding Market sample has 40 cities and 2,037 actors. The asteroid notice and first settled sample each have 37 cities and 1,623 actors. The audit preserves the three absent original city records in `missing_city_records`, with only Proletarian Knot named by the source. It exposes the before and pending terrain as `scoped_tiles` and checks 19 contour and 374 climate field changes across the complete grids during extraction. The retained Living Refinery witness uses `project_readback`; Society Grid remains at [17,13] while its native slot changes from 26 to 23.

The original notice reports ten years of global dust. Native sample values are 0 before, then 10, 9, 8, and 7 across the settled readbacks. The pending notice also reads 10, with Gaian energy still 4 and 3. The first settled sample reads energy 3 and 2, as do the remaining samples. The separate `maximum_observed_actors` witness joins the 2,048-actor Market sample to its measured native world, including 33 neutral, 13 Gaian, and 2,002 Hive actors. It records an observed maximum for the captured stages. These samples establish no general engine limit, actor-loss attribution, or dust productivity rule.

Ten Market notices keep their original measured paint and source-qualified input frames. Final Hive treasury is 179,986, stake 1,112 and deadline 1120. Capital-riot and Huddling of the People inputs remain in the journal without independently measured control links.

The two independent owner projections produced the archived digest
`1e7d5f9069e2b121831fe4730070539d114099ca9f8044d5959dcd80521164f5`.
The focused suite verifies the native, physical, research, terrain, and
cadence evidence in that digest and resolves the original site locations.

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_post_retirement_t1100
```
