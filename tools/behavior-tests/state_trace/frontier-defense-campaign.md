# Original Crossfire Children of Earth and Perimeter Defense

The [normalized record](post-retirement-campaign-observations/citizen-gaian-my2752.json)
contains 16 original stages, seven distinct native worlds, 29 measured
rectangles and 17 actual journal inputs. It starts with the verified T650
scheduled save before the first action and ends with the original city
screen open at native turn 652 / MY2752.

The original camera target is `[0, 38]`. The stack was clicked at
`[240, 456]`. The activation dialog has nine measured actor rows.
The first Colony Pod row was clicked at `[348, 221]`, then OK at
`[360, 589]`. Native selection reads slot 133 after activation.
The original `b` action opens the selected name `CHILDREN OF EARTH`.
The actual naming OK click is `[390, 344]`. The founded Gaian city
is slot 45 at `[0, 38]`, population five, three workers, two Doctors
and initial project 65.

The Perimeter Defense card is measured at `[311, 285, 443, 390]`.
Its actual hit `[377, 336]` changes the chooser's native selection
from index 2 to index 11, facility option 4. The actual production OK
click `[561, 515]` lands inside `[512, 505, 612, 525]`. The native
current project changes from 65 to −4 with zero minerals.

The original hurry quote reads `SPEND 160 ENERGY CREDITS.` Actual
spend and OK clicks are `[510, 408]` and `[510, 460]`. After payment,
Gaian energy reads 205, down from 365, and project minerals read 40,
up from zero. The found, quote and paid facility witnesses all list
`[1, 3, 6, 7]`. The completion modal at native turn 652 first records
`[1, 3, 4, 6, 7]`, with project −4 and two minerals. The actual Zoom
click `[510, 431]` and acknowledgment `[676, 482]` lead to the
city screen, where the measured `PERIMETER DEFENSE` glyph is
`[720, 154, 822, 163]` and current project reads −69 with two minerals.
The route ends there. It supplies no defense survival measurement.

The original baseline separately retains 426 native widget rectangles
for 213 map and HUD widgets, with one local and one projected rectangle
each. Three viewport projections extend outside the visible frame.
Native widget visibility flags are preserved and do not establish painted
geometry. Measured paint and clicks use `viewport-pixels-top-left` in
the 1024×768 frame. Native positions use staggered 40×80
`original-map-tile` coordinates. All seven faction slots and native
unit, city and queue positions are retained.

## Owner reproduction

From `tools/behavior-tests`, pass the owner-only root containing
`campaign/` and `retirement-continuation-650-seal/`. The extractor
checks the pinned original session, T650 save bytes, stage receipts,
paint witnesses and journal actions. It checks the accepted output hash
before creating a new file.

```sh
python3 -B -m state_trace.frontier_defense_campaign_extract \
  --root /owner/local/original-bundle --out /owner/local/frontier-defense.json
```

Accepted SHA-256
`0c88dff6e576a9b5e873068b720d5b77d9ee642080e2622e11f7bc7e3b2736c4`.

```sh
python3 -B -m unittest test_frontier_defense_campaign test_original_campaign_verify
```
