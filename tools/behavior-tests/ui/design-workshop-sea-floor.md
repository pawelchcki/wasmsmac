# Original Sea Former height eligibility and paid lowering

[Case](cases/design-workshop-sea-floor.json) · [Observations](observations/smacx-gog-2.0-design-workshop-sea-floor.json)

This original GOG Alien Crossfire route uses the pinned 1024×768
armored Sea Former fixture. The same private Gaian source, which
adds Doctrine: Flexibility, Industrial Base and a 250-credit starting
bonus, also grants Environmental Economics. The original source
rules supply the height prerequisite and unmodified 12-turn duration.
The trace replays 21 original authoring and production checkpoints
from the sealed Sea Former route. The native technology list adds
ID 59, City Change adds Tree Farm, and the original height actions
appear in the Terraform menu. [Sealed production route](design-workshop-sea-former.md)

| Original input | Observed result |
| --- | --- |
| Click Terraform UP on the Ocean Shelf at (21,67) | The light-tone 12-turn option produces a height refusal for the sea-going unit. The actor remains selected. Its order, movement, all seven treasuries and measured terrain stay fixed. The map HUD obscures both edges of the transient notice. |
| Click Terraform DOWN and accept the default Cancel | The Planetary Ecologist quotes 36 credits with 42 in reserve. The Cancel choice keeps the actor, treasury and terrain unchanged. |
| Reopen Terraform DOWN, focus Expend and confirm | The original charges 36 credits, leaving 6. The Sea Former starts native order 21 at work 2, spends all 12 movement thirds and remains at (21,67). The HUD paints Terraform DOWN and 12 turns to go. |
| Use ordinary Turn Complete and the original research controls | Two native work points accrue at each settled year boundary. The original pauses for Explore priorities in M.Y. 2105, then for Biogenetics and its follow-up in M.Y. 2112. The original city keeps project 68 and the same empty waiting queue. |
| Settle M.Y. 2113 and inspect the former's tile | Native work and order clear. The work site falls from contour 50 to 36 and paints Ocean at 1188 m. The occupied neighboring Gaia's Landing tile falls from 64 to 42 and changes region 1 to 65. The HUD independently paints Ocean Shelf at 864 m on the same city tile. The original retains the city, Scout and Sea Former at their prior native positions. |

Physical bounds use a top-left origin and exclusive right and bottom
edges. The trace preserves both height menu rows and bracket glyphs,
the refusal, quote and focus, work and treasury HUD, involved research
controls, native camera and viewport projections for the original city
and former, local tiles, and every native base, unit and faction at the
recorded states. The native roster adds a Recon Rover in slot 321 from
M.Y. 2111. The authored Sea Former design stays fixed. The route covers the declared adjacent coastal sites,
with ordinary work and no post-start scenario edits. Raw images and
runtime artifacts remain private.

Use the [original capture dependencies](../state_trace/ai-opening-contract.md#capture)
and shared Wine bootstrap lock when recording.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/design-workshop-sea-floor.json \
  --command 'python3 tools/behavior-tests/ui/workshop_sea_floor_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-sea-floor' \
  --output /tmp/smac-sea-floor.json --timeout 600 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_workshop_sea_floor.py'
```
