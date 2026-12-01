# Private original T400 Lal first-response replay

The uninterrupted original reached recovered communications and opened a
Belligerent Lal session at MY2501. The
[T400 pilot](original_sunspot_recovered_reload.py) separately asks what
the original does after a fresh Load Game. The direct mode preserves
the actual attitude, dialog text and session outcome even if they differ
from a previous run.

The pilot verifies the owner-only settled prefix through MY2501 and
`TRACE400.SAV` SHA-256
`a5d278fc1d16495d641a3474fc124f7300ae76beae65f45f696f6fa3726c6b49`.
T400 is the completed-turn count and the saved native clock is 401. It
runs the unchanged accepted reload adapter and checks its complete native
match plus queues, designs, tiles and actor locations. The reload receipt
preserves the independent diplomacy and peer-slot comparisons.

After load, the same original process opens Commlink through the measured
closed-map control. It reuses the [T380 list reader](original_sunspot_reload.py)
to check the native window and read its actual numbered contacts, Council
control and vote count. It clicks only a uniquely measured Lal glyph
tied to living native slot 7 and inside the native list. The T380
coordinates are not reused as a fallback.

The pilot samples the exact original native session, modal, peer slot,
Commlink state and native world comparison after the one click. When a
visible registered portrait dialog appears, it preserves the first
observed sample, the actual native widget bounds and whatever heading,
body lines and controls the wide original paint reader can independently
measure. The private frames retain an unexpected modal, unreadable paint
or a list that remains open. Sampling gives ordered boundaries only. The
pilot sends no reply, acknowledgement, retry or further turn input.

## Owner invocation

Use the accepted reload runtime, including
`SMAC_UI_WINDOWS_PYTHON_ROOT`, pinned assets and Wine, and the original
screen/OCR helpers. Use an existing owner-only output parent outside the
owner-only campaign input root. The command creates a new private
directory each time.

```sh
cd tools/behavior-tests
python3 -B -m state_trace.original_sunspot_recovered_reload \
  --root /owner/verified-campaign-root --artifacts /owner/private-pilot-output \
  --assets /path/to/original --wine /path/to/wine
```

Look for `sunspot-t400-observation.private.json` in the printed directory.
Direct mode keeps private diagnostics and emits no protocol record.

## Repeat-backed recording mode

Two owner-run direct captures agreed. They measured Lal’s glyph at
`[897,441,922,448]` and clicked its center `[909,444]`. The first
visible dialog was at sample 0, with `PEACEKEEPERS - BELLIGERENT`,
measured body text and OK at `[211,505,811,525]`. All five samples
showed native commlink 0, modal 1, session 1, peer 7 and an unchanged
native world. The reload independently measured a peer-slot reset
from 7 to 0.

The [accepted normalized archive](observations/smacx-gog-2.0-original-sunspot-reload-t400.json)
contains two independent fresh original repetitions accepted by
`compare.py record`. The archive is byte-preserved with SHA-256
`48f853d9154253ebac860207d26da716b2777ee37c6177111352661e9c7587b9`.
Its measured adapter fingerprint is
`19402796d8da3b8fab245d18f20542d0b624cf984f32021c82dbc74cd06195db`.
The metadata identifies the pinned original executable, Wine 11.20,
Tesseract 5.5.2, and the exact reload, Commlink and campaign sources.

The closed-map input was `[961,540]`. The open list contained five
contacts and painted `VOTES: 14`. After the one Lal click, all five
ordered samples kept the first dialog visible and the Commlink list
closed. The native world, queues, designs, tiles and actor locations
matched the saved world. The native peer slot changed from 7 to 0 at
load, then from 0 to 7 at the measured call. The other reported reload
diplomacy fields matched.

At sample 0 the heading glyphs occupy `[401,116,620,126]`. Three
separately read body lines and the actual OK face are recorded in
top-left 1024×768 client pixels. The OK widget’s native local rectangle
is `[33,400,633,420]`. Its viewport rectangle and the painted face are
both `[211,505,811,525]`. The archive keeps those separate fields and
retains the native widget rectangles at each of the five samples.

The [one-case suite](cases/original-sunspot-reload-t400.json) binds the
original executable, save, accepted reload adapter and exact T380
Commlink reader source. With `--protocol`, the recorder requires the
actual closed baseline, live Lal hit, first visible dialog and all five
native samples. It preserves the first measured paint and the native
widget local and viewport rectangles. Private frame names, save paths,
and diagnostics stay outside the normalized response. Sample indices
give observation order only. The recorded OK control is never clicked.

```sh
python3 -B compare.py record \
  --cases state_trace/cases/original-sunspot-reload-t400.json \
  --command 'python3 -B -m state_trace.original_sunspot_recovered_reload --protocol --root /owner/verified-campaign-root --artifacts /owner/private-pilot-output --assets /path/to/original --wine /path/to/wine' \
  --output /owner/private-pilot-output/t400-normalized.json \
  --repeat 2 --jobs 1 --timeout 600
```

Offline tests need no original runtime:

```sh
python3 -B -m unittest test_original_sunspot_recovered_reload test_original_sunspot_reload test_original_campaign_grid
```
