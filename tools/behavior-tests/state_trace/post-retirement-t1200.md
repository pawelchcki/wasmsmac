# Original Alien Crossfire MY3291–MY3301

This primary trace follows one original process across native turns
1191–1201. Eleven strict settled worlds retain native city and actor
locations, queues, registry, terrain digests and research for all seven
factions. Compact pending stages retain their native clock, source
digests, per-owner census and normalized-world fingerprint. The verified
terminal and last strict settlement have separate receipts.

The 72-row action map overlaps the timeline journal by 70 rows. It retains
41 actual input receipts, including ten ordinary Turn Complete actions.
Each single click has an original pre-click frame. The observed scope
contains ten Market notices and ten Civil Disorder offer/Proceed pairs.
The owner-side extractor runs the existing original notice reader on the
20 Civil Disorder still frames whose hashes match their pre-click frames.
The reader uses Pillow and the repository's offline OCR path. The MY3292 Market
named frame differs from its pre-click frame. The control link requires
exact RGB equality in the measured OK rectangle. A failed region match
leaves the separately sourced paint and click intact.

Gaian Quantum Machinery remains selected (native target 69), with labs
138–248 across eleven actual settled samples. The original independent
Market companions and native worlds agree on modal 0, Commlink 0,
session 0 and peer slot 2 throughout. The prior MY3290 restored menu is
a frozen T1190 reference. This tranche contains no new menu, call, or
communications notice.

Oak [4,38] remains on queue 72. At MY3295 and MY3299, each sampled Market
and Civil Disorder pause shows stock 7, and settlement shows stock 1.
The local native companions preserve seven tile, actor and camera
readbacks for each pair. The terminal queue has stock 5. No Gaian design-72
actor is present in the sampled worlds. The terminal Ascetic Virtues
registry still points to Morgan Collections [1,53], native slot 8.
These observations do not measure an allocator or orbital outcome.

The exact T1190 archive supplies the prior save confirmation. TRACE1200
confirms at action 5533 [437,512]. Named and actual pre-click frame sources
are separate, with matched RGB control regions only where supported.
The extractor checks the save digest and unchanged prior inventory.

Existing route paint, input control links, original Market witnesses and
the named project readback expose geometry. Independent settled diplomacy
is recorded with its sources under audit.oak_trance.settled. The local
tile and camera rows are under audit.oak_trance.rollovers. Native tile
positions and calculated canvas centers are distinct from original
1024×768 painted viewport rectangles.

From tools/behavior-tests, run the projection independently against each
owner-only sealed copy. Supply the frozen public T1190 archive as the seam.
Set `SMAC_UI_WINDOWS_PYTHON_ROOT` to the verified original observation runtime.
Write each result to a new file outside the seal. Both owner copies produced
SHA-256 `4b87553c570a6d6d7dca0dcff86ee67af15f8d037827b780eb197d0791e7d90c`
for a 5,792,092-byte archive. The extractor checks the 24 MB output ceiling.

```sh
python -m state_trace.post_retirement_t1200_extract \
  --root "$T1200_SEAL" --out "$T1200_OUTPUT" --prior-archive "$T1190_ARCHIVE"
python -m unittest -v test_post_retirement_t1200
```

For the asset-free rehearsal, set T1200_TYPED_FACTS to the typed evidence
and T1200_PRIOR_ARCHIVE to the frozen archive before running the focused
tests.
