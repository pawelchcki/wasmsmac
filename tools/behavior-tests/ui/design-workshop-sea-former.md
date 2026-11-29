# Original armored Sea Formers production and Kelp Farm

[Case](cases/design-workshop-sea-former.json) · [Original observations](observations/smacx-gog-2.0-design-workshop-sea-former.json)

The pinned original GOG Alien Crossfire runs at 1024×768 as the Gaians
at Citizen difficulty. The existing original coastal fixture uses seed
1 on the 40×80 map with a 31-tile shallow patch. The private starting
Gaian source retains Ecology, adds Doctrine: Flexibility and Industrial
Base as before, and declares an energy bonus of 250 for the normal
Hurry button. Native starting technologies are [1, 6, 36]. The shared
starter sets both original RNGs in the name wizard. All production and
work advance through original controls. [Original coastal fixture](design-workshop-coastal-foil.md)

| Original action | Observed result |
| --- | --- |
| Open Workshop, choose Terraforming Unit, then Synthmetal Armor | The Foil draft changes from the 56-mineral Sea Colony Pod to 32-mineral Sea Formers. Synthmetal raises the quote to 40. Apply commits new slot 68, with Foil chassis 3, Terraforming Unit 18, armor 1, Fission reactor 1, stored cost 5 and the prototyped bit set. |
| Open City Change and select the armored Sea Formers card | Two cards carry the original Sea Formers name. The new slot 68 reports 31 turns and `0-2-4`. Slot 66 reports 23 turns and `0-1-4`. The visible focus follows the native index from 6 to 7. Actual OK changes the city project from Formers 1 to the authored Sea Formers 68. |
| Open Hurry, select full payment and confirm | The Operations Director quotes 220 of 261 credits. Full payment leaves 41 credits, raises minerals from 9 to 40 and paints zero turns. All other factions' treasuries and other world fields remain stable during payment. |
| Close Gaia's Landing, hold the Scout, and end the year | M.Y. 2102 produces runtime 7 with design 68 and home base 0 at (19, 67). The map paints the construction notice and selects the new vessel. The city has one stored mineral and keeps project 68. |
| Move east and inspect Terraform | The unit sails to the Ocean Shelf at (21, 67), spending 3 native movement thirds. The HUD shows Moves 3 and Depth 488 m. The original submenu offers Cultivate Kelp Farm (4 turns), Mining Platform (8), Tidal Harness (4) and Remove Sea Fungus (6). Road options are painted dark. |
| Click Cultivate Kelp Farm and end the next years | The unit stays at (21, 67), starts order 4 at work 2 and uses all 12 movement thirds. The subsequent work counters are 4 and 6 with 3 and 2 turns painted. The M.Y. 2105 research overlay still shows native work 6 and the earlier two-turn HUD. At the settled overlay checkpoint the native movement counter has reset to 0. |
| Accept the existing Explore research priority | The original settles M.Y. 2105 and completes the Kelp Farm. Runtime 7 remains on the shelf, work and order reset to 0, and the final work step spends 12 movement thirds. Tile items change from `0x101002` to `0x109002`, and the HUD independently paints Kelp Farm. |

The trace contains every native unit and base for all seven factions,
the treasuries, both tiles, the city project and the map selection. The
Workshop and City Change records locate controls, frames, and relevant
title, quote and focus glyphs. The production picker retains native
names and painted title presence across all 20 cards. The two Sea
Formers titles and turn estimates are also read from rendered text.
Their stats pair native text with measured glyph bounds. The map trace
locates the ship's HUD and terrain label, the real menu, all Terraform
rows and shortcut ink, and the intervening research controls. Viewport
bounds use physical pixels from the upper left with exclusive right and
bottom edges. Two fresh runs matched all 26 checkpoints with 567 indexed
viewport rectangles, 430 native map-tile points and five camera-origin
points.

The exercised site is one shelf tile beside the producing base. Other
sea improvements, ocean depth restrictions, other coastal maps, and
exact animation timing remain open. Original screenshots and runtime
artifacts stay private.

Use the [original capture dependencies](../state_trace/ai-opening-contract.md#capture)
and shared original Wine bootstrap lock when recording.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/design-workshop-sea-former.json \
  --command 'python3 tools/behavior-tests/ui/workshop_sea_former_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-sea-former' \
  --output /tmp/smac-sea-former.json --timeout 600 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_workshop_sea_former.py'
```
