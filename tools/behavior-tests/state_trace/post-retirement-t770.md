# Original Crossfire continuation from T760 through T770

The extractor is scoped to 14 stages, including all 11 settled maps
MY2861–MY2871, the native epidemic and acknowledged stages, and the
verified T770 map. The [normalized archive](post-retirement-campaign-observations/citizen-gaian-my2871.json)
contains 12 distinct native worlds and 28 measured rectangles.

## Manufacturing Warrens epidemic

The original MY2870 report names Manufacturing Warrens and describes a
three-square radius and an exemption for hospitals or other advanced
medical facilities. The original measurements contain the same 46 city
sites at settled MY2869 and the notice. The direct city context retains
all 46 full before and during city rows, original names and the measured
installed facility IDs.

| Native site | City | Population before → notice |
| --- | --- | ---: |
| [29, 9] | Social Engineering Den | 6 → 3 |
| [29, 13] | Manufacturing Warrens | 6 → 3 |
| [33, 13] | Great Clustering | 7 → 3 |
| [25, 13] | Plex Anthill | 7 → 4 |
| [24, 28] | Fort Superiority | 8 → 7 |
| [4, 10] | Paradise Swarming | 6 → 7 |

Four nearby sites and two more distant sites changed population by the
notice. The source keeps the announcement, population and installed
facility records as separate observations.

At the notice, native turn 770 is modal 1 with 124 units. Actual
journal action 2279 clicks `[511, 432]` inside measured OK
`[182, 422, 840, 442]`. Named and pending frame hashes remain separate.
The owner extractor checks their measured OK regions for RGB equality.
The acknowledged native-770 map has modal 0 and 121 units.

## Final observed world

The verified T770 frame is native turn 771, modal 0, with 46 cities
and 122 units. All seven faction slots remain in the native records.
Gaia and the Hive are alive. Final native target and lab readbacks
are 68 / 78 and 88 / 1922 respectively. The direct annual research
receipt is checked for all seven slots at each settled boundary.

Hive market deadline 726 and stake 1000 remain recorded, and its
headquarters is at `[1, 3]`. The canonical native-771 registry assigns
Supercollider index 12 to Hive city slot 8 at `[31, 1]`, whose queue
reads project 164 and stock 83. The verified-map queue agrees with
the settled witness. Two direct Gaian Recon Speeder rows have home 45
at `[6, 38]` (slot 55) and `[4, 38]` (slot 80). Slot numbers are
snapshot-local. Paint and clicks use `viewport-pixels-top-left` in
the 1024×768 frame. Map positions use the staggered 40×80
`original-map-tile` space.

Both save byte receipts are checked. The final T770 Save Game is
236,148 bytes. The recovery-save receipt references a confirmation
index and fallback controls. Action 2279 is the physical click in this archive.

## Owner reproduction

Run from `tools/behavior-tests` with the owner-only T770 seal.
The extractor checks the pinned manifest and proof, source witnesses,
regional RGB evidence with Pillow, and both saved byte receipts.
It creates a new file and prints its SHA-256.

```sh
python3 -B -m state_trace.post_retirement_t770_extract \
  --root /owner/local/retirement-continuation-770-seal --out /owner/local/t770.json
```

Use `--expected-sha256 69da61433b9c40872e08920a36977f4235544b4169465ad5235a395b9b39dacc`
to check a fresh reproduction.

```sh
python3 -B -m unittest test_post_retirement_t770 test_original_campaign_verify
```
