# Private original T380 Commlink replay

The uninterrupted Gaian campaign supplies the question. Sunspot disruption
was reported at MY2479. At T380/MY2481 the actual Commlink listed five living
opponents, and two clicks on Lal left the list open with native session and
modal both zero. The end notice was later observed at MY2495. This pilot
checks the same point after Load Game. It records UI and native state
at that boundary. The sunspot mechanism and its persistence remain outside
the measured fields.

The [pilot](original_sunspot_reload.py) requires the owner-only campaign and
saves root, the verified settled prefix through MY2481, and exactly
`TRACE380.SAV` with SHA-256
`a9bf215f37327bc6f441c92495933f8566aa824420fd9844a16e822ac455c434`.
T380 denotes completed turns, so the native turn is 381. The existing
[reload adapter](original_campaign_reload.py) runs unchanged. Its native
comparison and rechecks of the original and copied Save Game complete
before the pilot receives its still-live original driver. The pilot also
requires equality of queues, designs, tiles and actor locations. The reload
receipt carries the diplomacy and peer-slot comparisons separately.

In the fresh loaded process, the pilot measures the original Commlink
button on the closed map and preserves it as `open_input`. It opens the
list once and reads the native list window plus actual numbered contact
glyphs, Council control and votes label at 1024×768. The open-list reader
does not reread the map button, since a genuine tooltip can cover other HUD
paint.
It requires a unique measured Lal row bound to alive native slot 7, then
clicks the center of that glyph once. It keeps five post-click frames and
samples the native Commlink word, window visibility, modal, session and
peer slot without dismissing or retrying any response. If the list remains
open, it attempts to measure its paint again. An observed Lal session,
a list open with no session at the sampled boundaries, and any other
native state remain distinct. A sampled no-session result alone cannot
establish sunspot suppression or show which game state persisted.

Two genuine owner replays completed with byte-identical private observation
JSON (SHA-256 `9794fa55992912d7991c5ba050dcd8b40346dbd88bb0ef00b3ea773f3179f26c`).
They matched the settled world, opened the five-contact list and measured Lal
at `[897,441,922,448]`. The live hit was `[909,444]`. All five samples retained
the visible list, native commlink/modal/session/peer values of zero, and
the exact native world. The load receipt separately measures the peer-slot
reset. This hit belongs to the replay. The uninterrupted source click
at x923 has its own coordinates.

The contact crop ends at x970, before the adjacent TRUCE text. The protocol
requires the actual five painted rows, Council, `VOTES: 14`, the closed
baseline, one live Lal click, and five complete samples. Sample indices only
identify observation order. They do not measure response latency.

Two fresh original replays match the closed baseline, the opened Commlink
and all five post-click samples. The native world matches the loaded save.
The last-dialog peer changes from 7 to 0 on Load. Lal's original name glyph
at `[897,441,922,448]` supplies the click at `[909,444]`. The list remains
open and native modal and session stay zero at every sampled boundary.
The earlier uninterrupted campaign used a different point in the same row.
These are sampled states from the original loaded world.

[Case inputs](cases/original-sunspot-reload-t380.json) ·
[Original observations](observations/smacx-gog-2.0-original-sunspot-reload-t380.json)

## Owner invocation

Use the accepted original reload prerequisites, including
`SMAC_UI_WINDOWS_PYTHON_ROOT`, pinned assets and Wine, and the original
screen/OCR helpers. Use a separate existing owner-only output parent,
outside the input root. Repeat the command independently for a second
original process. The pilot creates a new private subdirectory for each
run and emits no published observation.

```sh
cd tools/behavior-tests
python3 -B -m state_trace.original_sunspot_reload \
  --root /owner/verified-campaign-root --artifacts /owner/private-pilot-output \
  --assets /path/to/original --wine /path/to/wine
```

The [declarative one-case suite](cases/original-sunspot-reload-t380.json)
uses explicit `--protocol`. It accepts only the pinned case and emits
normalized JSON on stdout, with live driver metadata and the measured
source fingerprint. The private output directory still keeps the frames
and detailed receipt. Direct mode remains available without the switch.

```sh
python3 -B compare.py record \
  --cases state_trace/cases/original-sunspot-reload-t380.json \
  --command 'python3 -B -m state_trace.original_sunspot_reload --protocol --root /owner/verified-campaign-root --artifacts /owner/private-pilot-output --assets /path/to/original --wine /path/to/wine' \
  --output /owner/private-pilot-output/t380-normalized.json \
  --repeat 2 --jobs 1 --timeout 600
```

Files include the accepted private reload receipt and
`sunspot-reload-observation.private.json`. Offline tests use no original:

```sh
python3 -B -m unittest test_original_sunspot_reload test_original_campaign_grid
```
