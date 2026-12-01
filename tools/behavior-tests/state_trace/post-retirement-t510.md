# Original Crossfire continuation through T510

The [normalized archive](post-retirement-campaign-observations/citizen-gaian-my2611.json)
records one primary continuation of the original Gaian campaign after
retirement. Its 15 actual stages comprise 11 settled maps (MY2601–MY2611),
the MY2603 award, picker and selection, and the MY2610 perihelion notice.
They reference 13 distinct native projections. The award and picker share
one projection, and the selection shares the MY2603 settled projection. The
stage records retain their own modal flags and source receipts.

The MY2603 award paints **Optical Computers**. Native ownership adds tech
72 and the Gaian research target clears. The recorded OK click at
`[512, 658]` and card click at `[865, 389]` fall within the measured
controls. The subsequent native target is **Advanced Military Algorithms**
(id 17). The archive preserves exact OCR reads, including
`ADVANCED MILITARY ALNNRITHME`, partial lines and null reads.

Between MY2608 and MY2609, Hive registry slot 140 changes from **Tachyon
Rover** to **Trained Tachyon Speeder**. Chassis, weapon, armor, reactor and
capacity stay fixed. Cost, ability bits, obsolete value and flags change.
Drone Mound (base slot 26, native tile `[23, 5]`) changes its current
project from −3 to 140 and carries 18, 20 and 22 minerals on MY2609,
MY2610 and MY2611, respectively. Its waiting list is empty at each of
those stages. Hive tech 37 and Peacekeeper tech 81 are acquired in the same
settled interval. These observations establish co-occurrence only.

All seven faction slots are retained in each native projection. Actor,
city and queue tiles are staggered `original-map-tile` coordinates on
the 40×80 map. The projection retains a full grid digest and per-actor
tile visibility masks. It contains no enumerated private grid. Measured
UI rectangles and the two input points use `viewport-pixels-top-left`
at 1024×768. Each settled map has two measured HUD rectangles. The
selection and perihelion notice have frame receipts and native state,
with no measured UI rectangles. The archive supplies no actor-to-screen
projections or inferred UI geometry.

The owner's source verification tied `TRACE500.SAV` to MY2601
(228,840 bytes) and `TRACE510.SAV` to MY2611 (228,900 bytes).
The normalized receipts retain both full SHA-256 values. This is a
continuous original trace. Fresh-load repeat behavior is unmeasured.

## Reproduce the projection

From `tools/behavior-tests`, the owner can run the extractor offline
against the original owner-only bundle. It expects `campaign/`, `saves/`
and `post-retirement-follow-on-510.private.json` under the supplied
root. The existing campaign verifier checks the complete settled
history through MY2611 and the actual saved bytes. The extractor then
checks pinned proof, stage, frame and paint receipts and writes only the
normalized JSON. Output must be a new file. The extractor checks the
accepted output SHA-256 before creating it.

```sh
python3 -B -m state_trace.post_retirement_t510_extract \
  --root /owner/local/original-bundle --out /owner/local/t510-normalized.json
```

Accepted SHA-256
`a7aec88bd0c6c8ba18ce61f8cb9c9e5fc1da6e9e45cc102ae4150afdd3bd3d2e`.

The asset-free archive checks run from the same directory.

```sh
python3 -B -m unittest test_post_retirement_t510 test_original_campaign_verify test_retirement_campaign_record
```
