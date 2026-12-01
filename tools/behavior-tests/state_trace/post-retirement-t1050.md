# Original Crossfire T1040–T1050

This owner-only extractor projects 52 stages, including eleven settled maps at native 1041–1051 (MY3141–3151). It preserves all seven faction slots, strict workforce, city and actor positions in original map tiles, queues, design registry, and terrain and world digests. The physical viewport inherits the original campaign's 1024×768 dimensions. The final strict sample has 40 cities and 1,365 actors.

From `tools/behavior-tests`, project the owner seal twice to distinct outputs and compare the reported digests.

```sh
python3 -m state_trace.post_retirement_t1050_extract \
  --root "$OWNER_T1050_SEAL" --out "$NORMALIZED_T1050" \
  --expected-sha256 bba50a192312c1943703f1e1a29fdfedc5b2e2ef8f2d56cb5d8144da12ce6f82
```

The owner-only manifest pins 188 sources. The extractor checks each consumed member's size and digest. The output must be outside the seal and is created exclusively. The exact frozen public T1040 archive is read from the adjacent campaign archive directory by default. Use `--prior-archive` for another exact copy and `--expected-sha256` after independently pinning the normalized digest.

The journal contains 46 actual points, including ten ordinary Turn Complete inputs. Action 3892 confirms the older TRACE1040 save, and its geometry comes from the exact frozen T1040 paint witness via `audit.seam_input`. TRACE1050 retains the measured filename ink and caret, a 298,984-byte save and 109 unchanged preexisting files. Its confirmation ordinal 3973 is outside this journal. The cadence audit verifies 106 scheduled primary saves through T1050. The separate fork's `OAK010.SAV` appears in the current inventory, and only its name, size, hash and scope are published. The historical T1040 pre-save inventory is cited by the cadence receipt. It is absent from the current seal.

The original MY3146 award adds human tech 20. The measured four-card chooser and genuine selection establish Super Tensile Solids as target 31 with six labs. The next settled sample has 17 labs and the final one 61. The actual card previews Habitation Dome. Acquisition and construction eligibility for the Dome remain unobserved.

Hive authorization and completion of The Theory of Everything have separate measured notices, source clocks and acknowledgment points. Four native project receipts record registry slot −1→3→3→3 at U.N. Headquarters [14,60], with six additional ordinary queue samples. The route uses `named_project_readback` for the installed site and queued city locations. Project catalogue ID 88 is distinct from research tech 88. Research effects of the project and reasons for later queue changes remain unmeasured.

Ten current Market notices keep the original paint and, where available, separate pre-click frame evidence. The first stake change is recorded at the measured boundary, from 1,000 to 1,033, and final Hive treasury is 96,313 against deadline 1070. The original MY3150 Hercules notice reports a twenty-year expectation. Before, pending, settled, and final neutral actor samples count 7, 9, 6, and 6. Only the pending sample shows the two named neutral units at [3,1]. The native actor and scoped terrain measurements support no causal or periodic interpretation. The Hercules painted frame and pre-click frame are distinct. Capital-riot controls lack independently measured bounds, so their journal points remain unlinked.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t1050
```
