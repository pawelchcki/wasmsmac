# Original Mining Platform replacement and delivered minerals

[Case](cases/design-workshop-mining-platform.json) · [Original observations](observations/smacx-gog-2.0-design-workshop-mining-platform.json)

The pinned original GOG Alien Crossfire runs at 1024×768 with the
unchanged Gaian coastal fixture. Each fresh run exactly checks 21
armored Sea Former checkpoints and 10 Tidal Harness checkpoints.
The continuation begins in M.Y. 2106 with the authored Sea Former
runtime 7, design 68, ready at (21, 67). Gaia's Landing is working
the existing Tidal Harness at that tile with native worked mask 5.
[Sea Former authoring and launch](design-workshop-sea-former.md) · [Tidal Harness and city use](design-workshop-tidal-harness.md)

| Original action | Observed result |
| --- | --- |
| Select Construct Mining Platform (8 turns) on the worked shelf | The Planetary Ecologist explicitly names the Tidal Harness as the improvement to be replaced. The original initially selects Cancel action. |
| Cancel, reopen, and focus Continue | Cancel preserves the entire observed world, selected unit, tile, city and treasuries. Reopening presents the same warning. Moving focus preserves the native state and highlights Continue. |
| Confirm Continue and use ordinary Turn Complete | Work starts with order 6, work 2, and movement spent 12. The original reveals the eight-turn HUD countdown. The old Tidal item remains present as native work reaches 4, 6, 8, 10, 12 and 14. |
| Pass the actual Biogenetics and Social Psych interruptions | The M.Y. 2109 and M.Y. 2113 research awards leave the worker and Tidal Harness on the same tile during their visible overlays. The original Biogenetics route includes the next research priorities, monument Back and gallery Close. Closing the Social Psych notice completes the job in M.Y. 2113, clears the work counter and order, and spends 12 movement thirds. The site's items change from `0x101042` to `0x101012`, and the tile pane paints Mining Platform. |
| Reopen Gaia's Landing | The city still works mask 5. The earlier same worked Tidal tile showed three nutrients, one mineral and four energy. The completed Mining Platform city's resource panel shows three nutrients, two minerals and two energy. The active Sea Formers project 68 shows 14 turns. |
| Close the city and advance to M.Y. 2114 | The assignment persists. Stored minerals grow from 12 to 14, treasury from 61 to 62 and research accumulation from 0 to 1. The same Sea Former is selected again at (21, 67) with movement spent 0 and Moves 4 painted. |

The trace measures the original menu and command row, replacement
choices, focus, year controls, split order lines and countdown,
resource totals and the worked mineral token, plus the research
caption, links, approval controls, and monument navigation exercised by
the original route. Bounds use viewport pixels from the upper left
with exclusive right and bottom edges. Native records include all
seven factions, all units, city stocks, treasuries, and the three
local shelf records. The two adjacent shelf records remain identical
through completion. The live table also adds Recon Rover slot 321 in
M.Y. 2111 while authored slot 68 stays unchanged. Two fresh originals
matched all 23 new checkpoints, with 706 viewport rectangles and
468 native map-tile points. These counts exclude the 31 reverified
prefix checkpoints.

This case covers one worked shelf and a completed Tidal-to-Mining
replacement. Terrains with resource bonuses, alternative city
assignments, and animation and audio timing remain open. Original
screenshots and runtime artifacts stay private.

Use the [original capture dependencies](../state_trace/ai-opening-contract.md#capture)
and shared original Wine bootstrap lock when recording.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/design-workshop-mining-platform.json \
  --command 'python3 tools/behavior-tests/ui/workshop_mining_platform_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-mining-platform' \
  --output /tmp/smac-mining-platform.json --timeout 600 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_workshop_mining_platform.py'
```
