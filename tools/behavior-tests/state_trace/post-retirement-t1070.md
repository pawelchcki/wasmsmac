# Original Crossfire T1060–T1070

The owner-only extractor projects 54 stages, including eleven settled maps at native 1061–1071 (MY3161–3171). It preserves all seven native faction slots, strict workforce, city and actor positions in original tiles, queues, design registry, and terrain and world digests. The viewport inherits the pinned original campaign dimensions of 1024×768. The strict final sample has 40 cities and 1,661 actors.

From `tools/behavior-tests`, project the owner seal twice to distinct outputs and compare the reported digests.

```sh
python -m state_trace.post_retirement_t1070_extract \
  --root "$OWNER_T1070_SEAL" --out "$NORMALIZED_T1070"
```

The owner-only manifest pins 188 sources. The extractor checks each consumed member's size and digest. The output must be outside the seal and is created exclusively. The exact frozen public T1060 archive is read from the adjacent campaign archive directory by default. Use `--prior-archive` for another exact copy and `--expected-sha256` after independently pinning the normalized digest.

The journal has 49 original points, including ten ordinary Turn Complete inputs. Action 4047 confirms the older TRACE1060 save, and its measured control resolves through `audit.seam_input` and the verified start stage's frozen T1060 `paint_witnesses`. TRACE1070 retains its named filename and controls, separately identified pre-confirmation frame, receipt ordinal 4134, mode 0600 and 314,376-byte save. The inventory and receipt support 111 unchanged preexisting files and 108 scheduled primary entries. The separate fork's `OAK010.SAV` inventory entry stays outside the primary cadence.

The Super Tensile Solids award adds human tech 31. The actual four-card chooser and source-selected Frictionless Surfaces card resolve to target 14, with labs zero upon selection and 11 at the next settled sample. The award’s measured Habitation Dome, Space Elevator, Pulse 8 Armor, and linked Matter Editation paint are kept as observations of that screen.

Society Grid's three original notices preserve their distinct headline measurements, actual acknowledgments, Hive site [17,13] and prior, pending, and settled queues. They do not measure a global orbital count. The Discipline Tubes local Survey Pod notice preserves the raw OCR and visual transcription, the source-bound builder at [9,1], and queue rows. This interval has no terminal installed-facility receipt for that site. Location indexing uses `original_builders.current_original_cities` for the four notice sites.

The Hercules recession notice follows the separately authenticated onset by 20 native years. Four original neutral actor snapshots preserve the observed counts 2, 4, 3 and 2. The Space Elevator authorization preserves the original click and both direct native project samples. U.N. Headquarters [14,60] has queue −97/4946 and the registry value stays −1. The route exposes the queued site through `named_project_readback`, with no installed site.

Ten measured Market notices preserve original source frames, native channels, and both HQs. The final Hive treasury is 63,462, with stake 1,033 and deadline 1090. Capital-riot controls lack independently measured bounds, so their journal points remain unlinked.

The two independent owner projections produced the archived digest
`d069452f86f5f5be37dec840add233d9431253be78e5d76c54e2fa844564ba1e`.
The focused suite reads the normalized archive and checks its native,
physical, production, research and cadence evidence.

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_post_retirement_t1070
```
