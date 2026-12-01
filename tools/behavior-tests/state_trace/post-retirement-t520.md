# Original Crossfire continuation through T520

The [normalized record](post-retirement-campaign-observations/citizen-gaian-my2621.json)
contains 14 distinct observed boundaries from one continuous original
campaign, with a different native projection at each boundary. It starts at the
identical T510 / MY2611 settlement and save receipt, then covers MY2612–MY2621
and three original MY2616 modals. The final T520 / MY2621 save is
`TRACE520.SAV`, 230,000 bytes. Both full save digests are retained.

The industrial-collapse notice paints a minerals penalty and a ten-year
duration. Those are statements in the notice. This route does not measure a
ten-year penalty. The measured collapse OK rectangle is `[182, 422, 840, 442]`.
Both support notices paint Zoom to Base Control `[183, 420, 838, 440]`,
Proceed `[183, 442, 838, 462]`, Don't Show as Popup `[184, 472, 508, 492]`,
and OK `[514, 472, 838, 492]`. The five actual clicks were collapse OK
`[511, 432]`, then Proceed `[510, 452]` and OK `[795, 481]` for each
support notice. Bounds and clicks use the measured 1024×768
`viewport-pixels-top-left` space. The archive has no separate focus
measurement or paint sampled between Proceed and OK.

The Colony Pod and design 66 **Laser Penetrator** both appear at the native
Gaia's Landing tile `[19, 67]` at MY2615, at the collapse notice, and
at the Colony Pod support notice. The next Laser Penetrator support boundary
has no Gaian Colony Pod in the native roster and still has the Laser Penetrator
at slot 13, previously seen at slot 14. Both designs are absent from the Gaian
roster on the MY2616 settled map. The original notices report disbanding.
The native snapshots bracket the roster changes, without isolating which
input or internal transition caused them. Slot numbers are snapshot-local.

The MY2618 settled Peacekeeper record adds **Mind/Machine Interface** (41)
and changes the research target from 41 to 50. Throughout this package the
Hive's native Workshop registry slot 140 remains **Trained Tachyon Speeder**.
Drone Mound (base slot 26, tile `[23, 5]`) retains current project 140 with
an empty waiting queue. Native minerals rise from 22 at MY2611 to 42 at
MY2621, with 32 at each MY2616 boundary. The Workshop observations here
come from native registry and queue readbacks. No Workshop UI was measured.

Each world preserves all seven faction slots, native actor and city
coordinates and visibility readbacks, queue coordinates, and a full native
grid digest. The public projection contains no individual terrain rows
beyond the recorded actor, city and queue references. Native coordinates
use the staggered 40×80 `original-map-tile` space. The measured modal and
HUD rectangles are independent of these coordinates. Fresh-load repeat
behavior is unmeasured.

## Owner reproduction

From `tools/behavior-tests`, pass the owner-only bundle containing
`campaign/`, `saves/`, and `post-retirement-follow-on-520.private.json`.
Extraction verifies the full original campaign and saved bytes through
MY2621, checks the pinned proof, frame, native and paint receipts, and
writes only accepted normalized bytes to a new output file.

```sh
python3 -B -m state_trace.post_retirement_t520_extract \
  --root /owner/local/original-bundle --out /owner/local/t520-normalized.json
```

Accepted SHA-256
`5426527a27c38ecb9dd58da6749b58b4c10589fb875c269e98e81490b83efa71`.

```sh
python3 -B -m unittest test_post_retirement_t520 test_post_retirement_t510 test_original_campaign_verify
```
