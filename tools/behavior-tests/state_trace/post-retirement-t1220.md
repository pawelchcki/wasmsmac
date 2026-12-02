# Original Alien Crossfire T1210–T1220

The continuing recovery epoch contains 11 strict settlements from MY3311
through MY3321 and ten ordinary turns. MY3311 matches the frozen T1210
terminal world and frame, with the original Save at recovery action 37
as its incoming anchor. The current journal retains exactly indices
38–115. All seven original faction research rows, native actor and city
locations, queues and registry are retained at each settlement.

The ten Market and ten Civil Disorder receipts retain native checkpoint
and measured viewport sources separately. All 30 recorded notice
activations match their actual pre-click frame digests. Civil Disorder
bounds describe the observed region and the individual controls retain
their measured points. A mismatching frame leaves a measurement
unlinked.

At MY3321 the typed qualified filename length is 48. The trace retains
the truncated visible glyph rectangle without publishing the text.
Ctrl+C leaves clipboard sequence 2→2. Cancel action 113 at [586,512]
returns to the same native map with the inventory guard intact. The
qualified request was never confirmed. The separate fallback Save
action 115 at [437,512] records TRACE1220.SAV, 333600 bytes, in the
former original runtime's save directory. The typed proof records
127 unchanged preceding files. Both actions preserve the distinct
named and actual frame digests and the four typed RGB region matches.
Dialog transport receipts retain their source order without assigning
extra clicks to the qualified attempt.

From tools/behavior-tests, run once per typed bundle with the same frozen
T1210 archive. Write to new output files. No raw files are needed.

```sh
python -m state_trace.post_retirement_t1220_extract \
  --typed "$T1220_TYPED_FACTS" --prior-archive "$T1220_PRIOR_ARCHIVE" --out "$OUTPUT"
python -m state_trace.post_retirement_t1220_extract \
  --typed "$T1220_RECOVERY_FACTS" --prior-archive "$T1220_PRIOR_ARCHIVE" --out "$MIRROR_OUTPUT"
cmp "$OUTPUT" "$MIRROR_OUTPUT"
python -m unittest -v test_post_retirement_t1220
```

Export T1220_TYPED_FACTS, T1220_RECOVERY_FACTS and T1220_PRIOR_ARCHIVE
for the focused tests. Both typed inputs reproduce 5,094,353 bytes
with SHA-256
c6cef2c0fe57e23bbbe45cbf20e40d03eaa964a3f60de20e48be76e743b96c63.

The [measured original Civil Disorder geometry](recovered-campaign-observations/citizen-gaian-my3321-geometry.json) retains 260 boxes across the twenty actual pre-click frames. Each offer and focused Proceed phase has its own original frame and control. The original Market OK and both Save choices keep their separately measured controls. Independent owner copies produced the same geometry digest `62e23d5cdd514e83426a5c01676a6835d557e94f25819679089de466fd09d72c`.
