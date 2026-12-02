# Original Alien Crossfire T1230–T1240

The continuing recovery epoch contains 11 strict settlements from MY3331
through MY3341. Its incoming world and frame match the frozen T1230 terminal
settlement, anchored to Save action 196. The journal keeps all 81 rows
(197–277), including ten ordinary turns and the separate key-only Save
opening. Native city and actor positions, queues and seven faction research
rows remain distinct from painted viewport measurements.

The MY3333 Neural Grafting award, two-card chooser and Field Modulation
selection retain their original source receipts. Action 213 selects target
79 at zero labs. The receipt attests that the other six faction rows,
actor locations, queues and prototype registry stayed equal across the
choice. The original Neural Amplifier authorization and completion retain
the Hive builder at native [1,3], slot 0, and distinct pending and settled
readbacks. Their click journal clocks are MY3334 and MY3335, respectively,
while their notice receipts are labeled MY3335 and MY3336.

Ten Market and ten Civil Disorder receipts retain measured paint and exact
matched pre-click frames. Save action 277 at [437,512] records TRACE1240.SAV
in the former runtime destination and 129 unchanged preceding files.
Named and actual Save frames remain separate, with the original typed
RGB matching regions. The later Workshop route is outside this scope.

From tools/behavior-tests, run once per typed bundle with the same frozen
T1230 archive and new output paths.

```sh
python -m state_trace.post_retirement_t1240_extract \
  --typed "$T1240_TYPED_FACTS" --prior-archive "$T1240_PRIOR_ARCHIVE" --out "$OUTPUT"
python -m state_trace.post_retirement_t1240_extract \
  --typed "$T1240_RECOVERY_FACTS" --prior-archive "$T1240_PRIOR_ARCHIVE" --out "$MIRROR_OUTPUT"
cmp "$OUTPUT" "$MIRROR_OUTPUT"
python -m unittest -v test_post_retirement_t1240
```

Export the three input variables for the focused tests. Both typed sources
reproduce 5,145,724 bytes, SHA-256
1c4570edf6430efb1f7583cd3b2261e3237bd3ebe0b1ec985f4957fda9a0173b.

The [additional measured original geometry](recovered-campaign-observations/citizen-gaian-my3341-geometry.json) retains 260 Civil Disorder boxes on twenty actual pre-click frames. It also retains the three original Hive reserve readbacks across MY3340 settlement, the MY3341 Chief Economist notice, and MY3341 settlement. The observed reserve rises from 162,678 to 163,693 before the actual acknowledgment and settles at 40,923, the floor of a quarter of the pending reserve. The three original samples bound the transition in time. Independent owner copies produced geometry SHA-256 `38b127c85d31241ebd2390270a72a07f0f074b24870c19b88cebea3bbc3610be`.
