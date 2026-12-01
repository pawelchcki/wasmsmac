# Original Crossfire Hercules perihelion notices

The [normalized record](perihelion-campaign-observations/citizen-gaian-hercules-perihelion.json)
has six stages and six native projections from one continuous original
campaign. It preserves 17 measured rectangles and the two native modal
readbacks.

| Mission Year | Observed boundary | Native turn | Modal | Cities | Units |
| --- | --- | ---: | ---: | ---: | ---: |
| 2669 | Settled map | 569 | 0 | 42 | 129 |
| 2670 | Approaching perihelion notice | 570 | 1 | 42 | 135 |
| 2670 | Settled map | 570 | 0 | 42 | 134 |
| 2689 | Settled map | 589 | 0 | 39 | 121 |
| 2690 | Receded from perihelion notice | 590 | 1 | 39 | 124 |
| 2690 | Settled map | 590 | 0 | 39 | 124 |

The two original Chief Planetologist notices occur 20 Mission Years
apart in this run. Both actual OK clicks are `[511, 432]` inside
`[182, 422, 840, 442]`. The approaching notice preserves the OCR
right brace in `HERCULES (ALPHA CENTAURI B}`. Its paint receipt comes
from an independently frozen later measurement of the same sealed
original frame. The receded notice's paint receipt was sealed
alongside its frame and native read. The extractor binds both paint
receipts to their original frame hashes.

The notices describe expected native-life activity. The adjacent
native census records the six observed worlds and supplies no causal
account of those changes or universal spawn behavior. All seven
faction slots and the native actor and city positions use the staggered
40×80 `original-map-tile` space. Paint and clicks use
`viewport-pixels-top-left` in the 1024×768 frame. The separate T570 /
MY2671 and T590 / MY2691 Save Game receipts carry the actual sizes and
full hashes. Those save boundaries are distinct from the notice stages.

## Owner reproduction

From `tools/behavior-tests`, pass the owner-only campaign root containing
`campaign/`, `retirement-continuation-570-seal/`, and
`retirement-continuation-590-seal/`. The MY2670 late paint receipt is
read from `campaign/`. The extractor checks both pinned manifests,
source receipts and sealed save bytes, then checks the normalized
output hash before creating a new file.

```sh
python3 -B -m state_trace.perihelion_campaign_extract \
  --root /owner/local/original-bundle --out /owner/local/perihelion-normalized.json
```

Accepted SHA-256
`7bfea1d8bbdfbab9574b3ad152385bc957dd2c023f0edd260b85ea59344574ac`.

```sh
python3 -B -m unittest test_perihelion_campaign test_original_campaign_verify
```
