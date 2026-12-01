# Original Crossfire continuation from T610 through T620

The [normalized record](post-retirement-campaign-observations/citizen-gaian-my2721.json)
contains 14 observed checkpoints, 12 distinct native projections and 31
measured rectangles. It includes 11 settled maps from MY2711 to MY2721,
plus the MY2717 award, two-card chooser and selected boundary. The award
and chooser share a native projection and have distinct frames. The
selected boundary shares the settled MY2717 projection and has no
measured rectangles.

At MY2716 the Gaian target is Intellectual Integrity (37), with 139
accumulated labs. At the actual MY2717 award and chooser, technology 37
is owned, the native target is cleared (−1), and labs read 143. The
original award OK at `[252, 649, 772, 669]` was clicked at `[512, 658]`.
The two chooser cards read Progenitor Psych and Cyberethics. The
Cyberethics card at `[513, 143, 849, 651]` was clicked at `[671, 210]`.
The selected and settled stages read target 53 and one accumulated lab.

The settled AI research rows record Hive acquisition 10 and target 68
at MY2714, Peacekeeper acquisition 15 and target 18 at MY2716, and Hive
acquisition 68 and target 66 at MY2719. Hive unit counts across
MY2718–MY2721 are 129, 117, 107 and 102. In that interval the Gaian,
Peacekeeper and neutral counts remain 8, 20 and 1, respectively.
The other four faction slots have zero units. No cause was directly
observed for the decline.

All seven faction slots and native unit, city and queue positions are
retained. Tiles use the staggered 40×80 `original-map-tile` space.
The full terrain is represented by a digest. The measured rectangles and
click points use `viewport-pixels-top-left` in the 1024×768 frame. The
T610 / MY2711 and T620 / MY2721 Save Game receipts preserve the recorded
sizes (236,340 and 236,772 bytes) and digests. The final settlement reads
native turn 621, 47 cities and 131 units. Fresh-load repeat behavior is
unmeasured.

## Owner reproduction

Run from `tools/behavior-tests`. Supply the owner-only T620 seal directory
containing the manifest. The extractor checks the pinned manifest and
sealed receipt hashes, the agreed frame and native sources for measured
paint, the actual saved bytes, and the normalized output hash. It creates a
new output file.

```sh
python3 -B -m state_trace.post_retirement_t620_extract \
  --root /owner/local/retirement-continuation-620-seal \
  --out /owner/local/t620-normalized.json
```

Accepted SHA-256
`07e6423e7310e69b4b242897b996158f7b16e6bd246e88e6f3eb98746e76dd71`.

```sh
python3 -B -m unittest test_post_retirement_t620 test_original_campaign_verify
```
