# Original Crossfire continuation from T690 through T700

The extractor is scoped to 19 stages, including all 11 settled maps
MY2791–MY2801 and eight named original boundaries. The immutable
archive will be written to
`state_trace/post-retirement-campaign-observations/citizen-gaian-my2801.json`
after owner-private extraction. Its digest and distinct-world count
are pending that run.

## House of Martyrs epidemic notice

The MY2792 original notice and its acknowledgment share native turn
692, with 47 cities and 153 actors. The notice describes a radius and
medical-facility exemption. The direct city context compares all 47
current and previous city rows. It retains these measured population
changes.

| City | Native tile | Previous → notice |
| --- | --- | --- |
| Morgan Antimatter | [4, 76] | 14 → 13 |
| House of Martyrs | [14, 24] | 10 → 5 |
| Chairman's Burrow | [23, 1] | 9 → 10 |
| People's Endeavor | [37, 5] | 6 → 7 |
| Seat of Proper Thought | [20, 28] | 7 → 4 |
| Sheng-ji Yang Base | [18, 24] | 5 → 3 |

The native snapshots do not establish which individual population
changes the epidemic caused. All actor and city rows are retained
in their corresponding worlds.

## Hunter-Seeker and Peacekeeper elimination

The Hunter-Seeker completion and the subsequent Peacekeeper notice
both have direct native turn 694, modal 1, though their source stems
contain MY2795. The latter acknowledgment has journal native year
2795. The dismissed state advances to native 695. These clocks
are retained separately.

The Hunter-Seeker Algorithm is directly installed at registry index
15 in Hive city slot 9, `[31, 1]`, at completion. The previous
MY2794 queue reads project −85 with 297 minerals. Completion reads
−85 with nine, then the Peacekeeper notice and settled MY2795 read
171 with nine. Direct registry witnesses cover those three stages.

Maritime Control Center remains registered at index 10 in city
slot 5, `[4, 76]`. Across the notices, that city changes owner 7→2,
population 12→11 and project/minerals −11/64→171/0. Lal goes from
alive with that one city and two Shard Squads (slot 112 at `[6, 56]`,
slot 120 at `[22, 68]`) to inactive with no cities or actors. No
combat animation was observed. The exact takeover mechanism beyond
the named original notice is unmeasured.

## Sunspots restoration and final seam

The restoration modal reads native turn 701, 47 cities and 161
actors. The acknowledged and final verified direct worlds match,
with modal 0 and 158 actors. The earlier independently measured
MY2781 activation is 20 Mission Years before the MY2801 restoration.
This package contains the restoration and measures no intervening
contact availability.

The four acknowledgment hits are `[511, 432]`, `[511, 498]`,
`[511, 432]` and `[511, 432]`, in journal order. The extractor
checks each pending versus named frame OK crop for byte-identical
RGB and the same measured crop SHA-256. Only the recorded semantic
OCR rows are emitted. Rectangles and clicks use
`viewport-pixels-top-left` in the 1024×768 frame. Native positions
use the staggered 40×80 `original-map-tile` space.

At T700 both Gaian cities remain, Children of Earth at population 7
and Resplendent Oak at population 5 with project 65 and 18 minerals.
Gaia's active target is Fusion Power (10) with 52 labs. Settled Hive
research records tech 14 and target 25 at MY2795, then tech 25 and
target 69 at MY2798. All seven slots and the T690/T700 Save Game
byte receipts are retained.

## Owner reproduction

Run from `tools/behavior-tests` with the owner-only T700 seal
directory. The extractor validates the pinned manifest and follow-on
proof, the native and frame witnesses, and both saved byte receipts.
Pillow is used only for the regional RGB check during owner
extraction. The output path must be new.

```sh
python3 -B -m state_trace.post_retirement_t700_extract \
  --root /owner/local/retirement-continuation-700-seal --out /owner/local/t700.json
```

The normalized archive covers 19 stages, 15 distinct native worlds
and 38 measured rectangles. Use `--expected-sha256` with
`755666b7f850749e16161bc7a499f737994c0b7b694b2a5227635abffe5a47c2`
to check a fresh reproduction.

```sh
python3 -B -m unittest test_post_retirement_t700 test_original_campaign_verify
```
