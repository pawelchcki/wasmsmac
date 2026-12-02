# Original Sea Former raises deep ocean to shelf

[Case](cases/design-workshop-sea-floor-raise.json) · [Observations](observations/smacx-gog-2.0-design-workshop-sea-floor-raise.json)

This GOG Alien Crossfire replay starts with the accepted Citizen coastal
Sea Former fixture. The original game loads a private map copy with one
declared contour byte changed at `(23, 67)` from 50 to 36. The Gaian
starting source grants Environmental Economics as in the earlier
[sea-floor trace](design-workshop-sea-floor.md) and raises its declared
credit bonus from 250 to 350. The original Scenario Editor remains
inactive and unused. The installed game assets and stock rules remain
read-only.

The original Workshop creates armored Foil Former design 68 again. The
same original City Change choice and 220-credit full Hurry produce unit
7 in Gaia's Landing at `(19, 67)`. The recording verifies 19 inherited
checkpoints with the declared technology, reserve, and Tree Farm offer.
The launch reaches `(21, 67)`, then an actual east move reaches the deep
Ocean at `(23, 67)`, 1162 m deep, with two moves painted in the unit pane.

| Original action | Measured result |
| --- | --- |
| Open the original deep-site Terraform menu | `TERRAFORM UP (12 TURNS)` is active at `[140, 250, 450, 270]`. Its shortcut glyph is `]`. |
| Open the Planetary Ecologist quote | Raise costs 128 credits from 142 in reserve. The Cancel row `[272, 340, 749, 360]` has initial focus. |
| Focus Expend at `[272, 362, 749, 382]` | The focus changes while the native work, site, roster and all seven treasuries stay fixed. |
| Click original OK at `[272, 392, 749, 412]` | Gaian treasury falls to 14. Order 20 begins at work 2 with all 12 movement thirds spent. The site stays at contour 36. |
| Advance eleven ordinary turns through MY2113 | The unit remains at `(23, 67)` with its native owner, home and design. Work rises to 22 before clearing to zero at completion. Contour rises to 56 and the original HUD paints Ocean Shelf at 162 m. The other sampled local tiles keep their fields. |

The replay preserves the MY2105 research-priorities notice, MY2112
Biogenetics and its follow-up controls, measured original menu and quote
geometry, camera projections and native world data for all seven factions.
Viewport measurements use a top-left origin and exclusive right and
bottom edges at 1024×768. A separate exploratory original run with the
250-credit starting bonus reached the same deep site and quoted 128 at
a reserve of 42. That quote offered OK only and left native work at zero.
The published two-run contract covers the funded branch. It leaves the
shortfall pilot and raw original artifacts private.

Use the [original capture dependencies](../state_trace/ai-opening-contract.md#capture)
and the shared Wine bootstrap lock when recording.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/design-workshop-sea-floor-raise.json \
  --command 'python3 tools/behavior-tests/ui/workshop_sea_floor_raise_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/original-deep-raise' \
  --output /tmp/original-deep-raise.json --timeout 600 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_workshop_sea_floor_raise.py'
```
