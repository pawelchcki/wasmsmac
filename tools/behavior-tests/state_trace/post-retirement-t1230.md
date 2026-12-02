# Original Alien Crossfire T1220–T1230

The continuing recovery epoch contains 11 strict settlements from MY3321
through MY3331. The first world and frame match the frozen T1220 terminal
settlement, anchored to its actual Save at recovery action 115. The current
journal preserves indices 116–196, ten ordinary turns, 35 clicks and one
key-only input. Native world locations, queues and seven faction research
rows remain distinct from painted viewport measurements.

Ten Market and ten Civil Disorder receipts bind to their matching actual
pre-click frame digests. The MY3328 and MY3329 Market measurements retain
their own years even though their matched actions record the preceding
native year. The MY3330 Hercules notice preserves measured text, OK bounds
and the recorded point. Its named frame has no exact journal-frame match,
so it carries no action ordinal. The frozen MY3310 forecast is a separate
historical observation, twenty displayed mission years earlier. Neither
notice measures an ecological result.

Hive reserve reads 490220 at the MY3323 settlement and 122825 at MY3324.
Stake remains 1701, and the deadline advances from 1242 to 1243. The second
value is 270 above one-quarter of the first. These are settled endpoints
with no measured within-turn operation or cause.

The actual Save action 196 at [437,512] records TRACE1230.SAV in the former
original runtime directory and preserves 128 preceding files. The named
and actual frame hashes, matched RGB regions and original transport
receipt remain independently identifiable.

From tools/behavior-tests, run once per typed bundle with the same frozen
T1220 and T1210 archives, using new output paths.

```sh
python -m state_trace.post_retirement_t1230_extract \
  --typed "$T1230_TYPED_FACTS" --prior-archive "$T1230_PRIOR_ARCHIVE" \
  --historical-archive "$T1230_HISTORICAL_ARCHIVE" --out "$OUTPUT"
python -m state_trace.post_retirement_t1230_extract \
  --typed "$T1230_RECOVERY_FACTS" --prior-archive "$T1230_PRIOR_ARCHIVE" \
  --historical-archive "$T1230_HISTORICAL_ARCHIVE" --out "$MIRROR_OUTPUT"
cmp "$OUTPUT" "$MIRROR_OUTPUT"
python -m unittest -v test_post_retirement_t1230
```

Export the four input variables above for the focused tests. Both typed
sources reproduce 5,131,145 bytes with SHA-256
0e7cd2a576fc58f872d7793184f5bcd9fe204e24ce2d5154252664a9269d69f1.

The [additional measured geometry](recovered-campaign-observations/citizen-gaian-my3331-geometry.json) retains 260 original Civil Disorder boxes on the twenty actual pre-click frames. It also binds the receded Hercules notice to original action 182 by matching the bounded text and OK pixels in two distinct original frames. Both owner copies independently produced geometry digest `6af5664839578abaabbbc5e820e21e4656c26ecfe168a1aed5e45f6e3d329cd1`.
