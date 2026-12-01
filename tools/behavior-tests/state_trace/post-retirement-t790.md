# Original Crossfire continuation from T780 through T790

The extractor is scoped to 18 stages, all 11 settled maps MY2881–MY2891,
all seven faction slots and both Save Game receipts. The
[normalized archive](post-retirement-campaign-observations/citizen-gaian-my2891.json)
contains 12 distinct native worlds and 148 measured rectangles.

## Natural birth and Terraform menu

At MY2885, Children of Earth is Gaian city slot 44 at `[0, 38]`,
building project 70 with 30 minerals. The ordinary MY2886 native-786
boundary (785 completed turns) keeps project 70 and reads zero minerals.
The selected new actor is Gaian design 70, slot 141 with home 44, at
`[0, 38]`. Movement spent and work are both zero. Its HUD measures
`Fungicidal Fusion`, `Formers`, `(0-1-2*2, Fungicidal)` and
`Moves: 2` as separate glyph regions.

The original Menu click `[60, 539]` intersects the measured MENU
glyph. The Terraform entry is clicked at `[27, 447]`. Its opened
menu paints Remove Fungus (3 turns) and Plant Fungus (6 turns).
The journal records Escape. The actor order, work and native terrain
match the earlier samples after the menu closes.

The direct tile survey checks all 1,600 native terrain rows. None of
the 149 Gaian-owned tiles has the fungus bit. The grid has 87 fungus
tiles overall. The nearest to the birthplace by wrapped Manhattan
distance on the native staggered coordinate grid is Hive-owned
`[38, 48]`. That distance is a terrain ranking and no movement cost
is measured.

## Great Clustering and final verification

The Great Clustering epidemic is a separate original notice at native
787, modal 1. The pending OCR reports a two-square radius. Its excerpt
and broad measurement region are tied to the pending frame only.
The extractor compares the measured OK crops between the pending and
named frames. Actual click `[511, 432]` falls inside
`[182, 422, 840, 442]`. The earlier Manufacturing Warrens outbreak has its own original observation.

The verified map is native turn 791, modal 0, with 46 cities and
148 units. The design 70 row at `[0, 38]` now reads slot 140,
home 44 and held order 2, with zero movement spent and work.
The slot numbers remain snapshot-local. The capital retains project
70 and ten minerals. Gaian research reads Orbital Spaceflight
target 77 and 78 labs. The Hive reads target 88 and 2206 labs.
The all-seven research receipt shows no new technology ownership IDs
in this settled scope.

Native positions use the staggered 40×80 `original-map-tile` space.
Clicks and paint use `viewport-pixels-top-left` in the 1024×768 frame.
The extractor retains direct home and camera readbacks independently
from paint.

## Owner reproduction

Run from `tools/behavior-tests` with the owner-only T790 seal.
The extractor checks the pinned manifest's 60-source inventory,
the proof, stage witnesses, and both saved byte receipts. Owner
extraction uses Pillow for the epidemic OK crop comparison.
It creates a new file and prints its SHA-256.

```sh
python3 -B -m state_trace.post_retirement_t790_extract \
  --root /owner/local/retirement-continuation-790-seal --out /owner/local/t790.json
```

Use `--expected-sha256 c98da61ea43d774c5d90f18043bbf85c71111a61fa963c068350796243a76ecc`
to check a fresh reproduction.

```sh
python3 -B -m unittest test_post_retirement_t790 test_original_campaign_verify
```
