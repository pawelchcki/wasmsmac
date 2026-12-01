# Original Crossfire T870–T880

This continuation preserves eleven settled worlds from MY2971 through
MY2981 and 21 named original stages. It retains all seven faction slots,
native actor and city locations, queue and project records, grid digests,
measured viewports and both Save Game receipts.

At Children of Earth (0,38), the original Orbital Power Transmitter queue
−67 held five minerals. The hurry quote was 364 from a treasury of 1238.
The full-payment choice [510,408] and OK [510,460] link to distinct
measured frames. Focus preserves the full projected native world.
Payment at native 871 leaves queue −67 with 96 minerals and treasury
874. All 41 stored city intake rows agree before and after payment.

All four Satellite Summary stages retain their 35 painted counter
readings, bounding rectangles and ink colors. Both pre-launch
surveys show zero quantities. Only the Gaian Orbital Power Transmitter
counter changes to one at the first post-launch survey. Its original
amber glyph is [572,126,577,135], and the quantity remains one in the
final survey. The archive preserves the report wording alongside the measured city intakes.

The native 872 completion notice reads queue −67 with one mineral, and
its settled map reads −69 with one mineral. The original Proceed and OK
inputs use their respective measured pre-input frames. Capital and Oak
stored energy reads 3 and 2 before purchase, after payment, and at
completion pending. The first settled map, next year, and T880 read 4
and 3. These are native stored values.

The separate native 879 Oak build changes queue 67 with 31 minerals
to queue −11 with zero. The measured Governor line records Fusion
Speeder Probe Team, and actor 237 appears at (4,38), order and movement
spent both zero. The final direct home witness reads slot 234 and home
40 at the same native site. The final settled map has 41 cities and 240
units. Gaian research reads 18 and 121 labs, and Hive reads 88 and 1081.

The archive retains all 30 scoped journal inputs. The eight Turn Complete
actions on canonical matching map stages link to their measured HUD.
The first two occur on separately named map frames after a report closes.
Those two inputs have no geometry link in this package.

Run from `tools/behavior-tests`. The output is a new normalized file outside
the owner seal. The extractor prints its SHA-256 and accepts
`--expected-sha256` after independent pinning.

```sh
python3 -m state_trace.post_retirement_t880_extract --root "$T880_SEAL" --out "$NORMALIZED_JSON"
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t880
```

The expected public archive path is
`state_trace/post-retirement-campaign-observations/citizen-gaian-my2981.json`.
Save880 has 240784 bytes and SHA-256
`85be837615ee3cb15e51ba85179826b0cd5fd24bc903fb43d1cb77bfc56d3c38`.
Two independent owner extractions produced normalized SHA-256
`174607e19844a8dbd55f460c3197cce55bfd40ebdb466b36bacc01de1c2dda49`.
