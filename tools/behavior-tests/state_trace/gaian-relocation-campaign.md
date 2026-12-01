# Original Crossfire Gaian relocation at MY2737

The [normalized record](gaian-relocation-campaign-observations/citizen-gaian-my2737-relocation.json)
contains eight observed stages, four distinct native worlds, six measured
rectangles and seven selected journal actions from one continuous original
campaign. It retains all seven faction slots, native actor and city
locations, and packed rows for three scoped native tiles.

Between the ordinary MY2736 and MY2737 settlements, the two Gaian cities
at `[19, 67]` and `[13, 67]` disappear from the native roster. Both tiles'
territory owner changes from 1 to 7. At the first MY2737 settlement,
Gaia has zero cities and nine actors at `[5, 29]`. The selected actor is
slot 131 there and slot 139 at the ready boundary. The observed cause of
the city loss is unknown. The owner reports divergence in separate fresh
repeats of the preceding route. Those repeats are outside this archive.

The supplemental original Save Game `BR636.SAV` was recorded before
founding at T636 / native turn 637 / MY2737. It is 236,656 bytes. The
ready and save-confirmed stages have identical full native checkpoints
and different frame receipts. The save procedure uses the observed
Ctrl+S and click at `[437, 512]`. That click has a journal point and no
measured button rectangle in this package.

The selected Colony Pod at slot 139 opens the name dialog with the
original `b` action. The selected name paints `CHIRON PRESERVE`. The
actual `[390, 344]` click is inside the measured name OK rectangle
`[272, 334, 508, 354]`. The next native world has consumed the Pod and
contains Gaian city slot 45 at `[5, 29]`, with population 5, three workers,
two Doctors and project 65. The original report OK at `[511, 432]`
falls inside `[182, 422, 840, 442]`. That acknowledgment and Escape
leave the founded native world and faction roster unchanged. The modal
closes and the selection mode changes on return to the map.

The separate original founding witness reads rules word 6158 and
`home_base_id = -1` for all eight surviving Gaian actors. The generic
native actor rows have no home field. Native tiles use the staggered
40×80 `original-map-tile` space. Measured paint and input points use
`viewport-pixels-top-left` in the 1024×768 frame. Frames without measured
rectangles retain their receipts.

## Owner reproduction

From `tools/behavior-tests`, pass the owner-only campaign root with
`campaign/`, `gaian-relocation-636-pre-input-seal/`, and
`gaian-relocation-636-save-seal/`. The extractor checks both pinned
manifests, the founding frame and native witness, the original action
journal prefix, and the supplemental save bytes. It checks the accepted
output digest before creating a new file.

```sh
python3 -B -m state_trace.gaian_relocation_campaign_extract \
  --root /owner/local/original-bundle --out /owner/local/relocation-normalized.json
```

Accepted SHA-256
`2e772912cadbf9dd54047d1f746bfd255a2588ea061178610f4222dc4f501224`.

```sh
python3 -B -m unittest test_gaian_relocation_campaign test_original_campaign_verify
```
