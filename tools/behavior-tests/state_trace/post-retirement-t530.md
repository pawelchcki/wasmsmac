# Original Crossfire continuation through T530

The [normalized record](post-retirement-campaign-observations/citizen-gaian-my2631.json)
contains 24 observed stages and 17 distinct native projections from one
continuous original campaign. It covers 11 settlements (MY2621–MY2631),
11 capital production stages and two MY2627 unrest notices. Its first
settlement, native world and T520 save receipt match the end of the T520
package exactly. Its T530 seam is MY2631, native turn 531, with 35 cities,
86 units and the 230,576-byte `TRACE530.SAV` receipt.

At Gaia’s Landing, the native current project changes from 66 to −3
after the Recycling Tanks selection, with zero minerals. The original
hurry option quotes 128 energy credits. Committed OCR retains the
`ENERAY` reading, and recorded selection moves from Never Mind to the
full-payment option. At the paid readback, Gaian energy is 441, down
from 569, and project minerals are 32, up from zero. The native
facility readback still lists only Headquarters at that stage.

At the MY2622 build notice and subsequent capital readback, facility
bit 3 is present. The later capital project is −69 (Stockpile Energy)
with zero project minerals. Measured mineral intake/use changes from
`000 - 000` to `001 - 000` and the displayed surplus from `+000` to
`+001` between the two city readbacks. These measurements describe the
recorded states at those edges.

At MY2627 the original Operations Director paints the protest about
the lack of a Children’s Crèche. A separate Psych Chaplain modal paints
the subsequent Drone Riots notice. The protest OK was clicked at
`[511, 432]`. The riot Proceed and OK clicks were at `[510, 452]`
and `[676, 482]`. The archive retains the exact glyphs, controls and
associated bounds. The sequence does not isolate a cause for the riot.

Separately, at MY2627 the settled Hive record acquires technology 40
and selects 36, and the Peacekeepers acquire 50 and select 76. Drone
Mound (Hive slot 26 at `[23, 5]`) moves from project 140 with 52
minerals at MY2626 to project −24 with 22 at the subsequent boundaries.
It reaches 30 minerals by MY2631. The waiting list is empty at these
readbacks. These are concurrent observations about rival state.

The archive retains all seven native faction slots, city and unit
locations, queue coordinates, and native terrain grid digests. Native
locations use the staggered 40×80 `original-map-tile` space.
UI rectangles and input points use `viewport-pixels-top-left` in the
measured 1024×768 frame. There are 24 distinct frame digests and 20
distinct native checkpoint digests. The capital locator and pre-turn
boundary have frame receipts and no measured rectangles. Inputs
without corresponding measurements remain journal points. Fresh-load
repeat behavior and actor-to-viewport projections are unmeasured.

## Owner reproduction

From `tools/behavior-tests`, pass the owner-only root containing
`campaign/`, `saves/`, and `retirement-continuation-530-seal/`.
The extractor checks the pinned manifest and proof receipts, verifies
the campaign and save bytes through MY2631, and writes normalized
JSON to a new file only after checking the accepted output hash.

```sh
python3 -B -m state_trace.post_retirement_t530_extract \
  --root /owner/local/original-bundle --out /owner/local/t530-normalized.json
```

Accepted SHA-256
`a4a2dfb7f207e6c665af1b26aa70a509a75c1f29f6350e6dc05ddc0cc2272028`.

```sh
python3 -B -m unittest test_post_retirement_t530 test_post_retirement_t520 \
  test_post_retirement_t510 test_original_campaign_verify
```
