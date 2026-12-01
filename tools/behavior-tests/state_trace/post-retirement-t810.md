# Original Crossfire T800–T810

This package covers one uninterrupted original campaign from the T800
overlap at MY2901 to the T810 verified map at MY2911. Eleven settled maps
and eight named stages preserve all seven faction slots, native actor
and city locations, queue and research readbacks, tile grid digests, and
both numbered Save Game receipts. The [normalized archive](post-retirement-campaign-observations/citizen-gaian-my2911.json)
contains 13 distinct native worlds and 49 measured rectangles.

- At native 801, the Cultivate Farm click [315,11] falls inside
  [140,1,491,21]. Gaian design 70 at (0,32), home 44, has native order 4
  and work 2 after assignment. Work reads 4 and 6 on subsequent turns.
  At native 804, work and order are 0, the Farm bit 0x8000 is set and the
  complete target tile row matches the occupied pre-Plant row in the
  pinned 16-stage cycle receipt. The restored Farm glyph is
  [147,667,174,676]. Historical cycle references come from the sealed
  summary. The extractor reads the matching T810-scope witnesses.
- At native 802, the separate selected design 70 appears at Children of
  Earth (0,38), slot 155, home 44, after capital queue 70 minerals fall
  from 30 to 0. The Formers at (0,32) is still doing Farm work. Final
  held slots and locations are snapshot readbacks.
- The actual native 810 perihelion notice reports an expectation of
  elevated native activity for 20 years. The pending OCR preserves its
  original right brace. The original ACK [511,432] links to the named
  notice only after the measured OK region matches the pending frame in
  RGB. Sealurk 168 and Locusts of Chiron 169 at (26,6) occur in this
  pending sample and are absent from its flanking settled samples.
  Spore Launcher 105 at (4,6) is present in all three. These are three original snapshot boundaries.
- The final native 811 census is 46 cities and 168 units. Gaian research
  target 66 has 84 labs and Hive target 88 has 2258. The annual readbacks
  show no newly owned technology IDs. Journal inputs opening the menu
  are retained without assigning earlier stage control bounds.

Run from `tools/behavior-tests`. The output is a new normalized file
outside the owner seal. The extractor prints the SHA-256 and accepts
`--expected-sha256 cff36ab88645f0e899a150a200877f617543291a7ccb437ec0028470868c15fe`.

```sh
python3 -m state_trace.post_retirement_t810_extract --root "$T810_SEAL" --out "$NORMALIZED_JSON"
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t810
```

The original Save810 receipt records 238540 bytes and SHA-256
`5912eead4e9bb76d3d1f345ed9b920b073a8b70fcebb355e84aabc786c4c3a7f`.
