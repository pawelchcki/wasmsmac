# Original Former behavior in Classic and Alien Crossfire

This inventory follows all 19 land actions, seven sea actions and ten Former
commands from the original Alien Crossfire coverage matrix. Evidence uses the
pinned GOG base-game `terran.exe` and expansion `terranx.exe`. Each archived
Classic case has two independent matching runs for its declared trace. The cases use
synthetic original starting maps and normal original input. Where a private
starting faction grant or original Scenario Editor operation creates a work
fixture, its exact scope is recorded in the associated source.
[Alien Crossfire action inventory](original-former-action-coverage.md)

## Installed rules

All 20 `TERRAIN` declaration rows agree on names, prerequisites, work rates,
verbs and displayed shortcut codes, including the editor-only Monolith row.
The pinned rule files have different full file hashes. Super Former and
Fungicide Tanks both retain numeric flags 23 in an 11-bit Classic field and a
12-bit Crossfire field. The stock Formers and Sea Formers retain zero flags,
with source width 24 in Classic and 26 in Crossfire. The other fields in
those four matched declarations agree.
[Declaration evidence](classic-former-rule-declarations.json) ·
[Reproduction tool](classic_former_rule_declarations.py)

## Land work

| Original action | Classic and Alien Crossfire observations |
| --- | --- |
| Cultivate Farm | Classic stock assignment work 2 and completion after four work turns. Both editions reach the same Farm flag and timing in the paired compound routes. [Classic work](classic-former-work.md) · [Crossfire work](gaian-compound-former-contract.md) |
| Construct Soil Enricher | Classic adds `0x80000` after eight work turns on its completed Farm. The expansion Super Former fixture completes the same improvement with four displayed turns. [Classic work](classic-former-work.md) · [Crossfire Super Former](workshop-t950-soil-enricher-contract.md) |
| Construct Mine | Classic stock work reaches Mine after eight work turns. Both compound mining traces match the native work and completion boundaries. [Classic work](classic-former-work.md) · [Crossfire work](gaian-former-work-and-routes.md) |
| Construct Solar Collector | Classic stock work on bare land completes at four work turns. Both compound routes match the Solar stage's work and effect. [Classic work](classic-former-work.md) · [Crossfire work](gaian-compound-former-contract.md) |
| Plant Forest | Classic stock Forest completes at four work turns. Crossfire samples the same four calls for a stock AI field worker and captures original player branches with declared rates. [Classic work](classic-former-work.md) · [Crossfire AI](ai-peacekeeper-relocation-contract.md) · [Crossfire work](../ui/former-work-contract.md) |
| Build Road | Both editions build the initial Road immediately with movement spent. [Classic work](classic-former-work.md) · [Crossfire work](../ui/former-work-contract.md) |
| Construct Mag Tube | The stock Classic Former builds Road first and completes the Mag Tube after three work turns. The expansion replay shows the same prerequisite and duration. [Classic work](classic-former-work.md) · [Crossfire work](gaian-road-mag-tube-replay-contract.md) |
| Construct Bunker | Classic stock order 11 completes in five work turns and adds `0x800`. Crossfire measures the same flag with a Super Former. [Classic advanced work](classic-extended-land-former.md) · [Crossfire Super Former](workshop-t950-advanced-improvements.md) |
| Construct Airbase | Classic stock order 12 completes in ten work turns and adds `0x40000`. Crossfire measures the same flag with a Super Former. [Classic advanced work](classic-extended-land-former.md) · [Crossfire Super Former](workshop-t950-advanced-improvements.md) |
| Construct Sensor Array | The direct Classic stock menu job completes after four work turns. Both Automatic Sensors cases complete in MY2105 and add `0x80000000`. [Classic work](classic-former-work.md) · [Crossfire human work](thorny-vineyard-sensor-contract.md) · [Crossfire automation](gaian-former-automation-contract.md) |
| Remove Fungus | The Classic worker returns the same tile to its pre-planting item word after the six-turn removal. The original Book of Planet interlude pauses work in MY2110 and returns to that year. [Classic work](classic-former-work.md) · [Crossfire Workshop](design-workshop-fungicide-tanks.md) |
| Plant Fungus | Classic native order 15 completes in MY2107 and adds the fungus flag `0x20` at the sampled tile. Crossfire records the planted state in its own fixture. [Classic work](classic-former-work.md) · [Crossfire work](gaian-plant-fungus-replay-contract.md) |
| Construct Condenser | The Classic stock job uses twelve work turns and adds `0x400000`. Crossfire measures the same improvement with its six-turn Super Former. [Classic work](classic-former-work.md) · [Crossfire Super Former](workshop-t950-condenser-contract.md) |
| Construct Echelon Mirror | Classic stock order 17 adds `0x800000` after twelve work turns. The expansion Super Former trace uses six displayed work turns for the same improvement. [Classic work](classic-former-work.md) · [Crossfire Super Former](workshop-t950-advanced-improvements.md) |
| Construct Thermal Borehole | Classic accepts Continue and OK in the actual Farm replacement warning, keeps the Farm while work is pending and replaces it at the MY2125 endpoint. The expansion Super Former also captures warning, cancellation and accepted replacement. [Classic advanced work](classic-extended-land-former.md) · [Crossfire Borehole](workshop-t950-thermal-borehole-contract.md) |
| Drill to Aquifer | Both stock workers complete in MY2119 and add River at the source. Classic changes 29 river flags and 67 climate fields in its recorded map. Crossfire changes 59 river flags and 124 climate fields in its recorded map. [Classic advanced work](classic-extended-land-former.md) · [Crossfire Aquifer](gaian-former-work-and-routes.md) |
| Terraform Up | Both paid jobs cost nine credits. Classic changes contour 84 to 114 and the HUD from 1,228 to 2,728 m. Crossfire changes contour 84 to 116 and the HUD from 1,212 to 2,812 m. [Classic advanced work](classic-extended-land-former.md) · [Crossfire height](land-former-height.md) |
| Terraform Down | Both paid jobs cost nine credits and change Rocky to Rolling. Classic changes contour 84 to 74 and the HUD from 1,228 to 728 m. Crossfire changes contour 84 to 78 and the HUD from 1,212 to 912 m. [Classic advanced work](classic-extended-land-former.md) · [Crossfire height](land-former-height.md) |
| Terraform Level | Both use eight work turns and zero credits and change Rocky to Rolling at constant contour 84. Classic displays 1,228 m and Crossfire displays 1,212 m in their respective fixtures. [Classic advanced work](classic-extended-land-former.md) · [Crossfire height](land-former-height.md) |

## Sea work and Workshop

Both original Workshops produce design 68 with Terraforming Unit, Synthmetal
armor, Foil chassis, `0–2–4` and cost 40. At zero-based grid coordinates,
Classic places Terraforming Unit at row 3, column 0. Alien Crossfire places
it at row 3, column 3. The Classic fixture uses the original Scenario Editor
to lower the unoccupied east site `[25,29]` to shelf before disabling the
editor. The completed Workshop hull then sails from home `[23,29]` during
ordinary play. The Crossfire initial shelf is `[21,67]`.
[Classic Workshop and sea work](../ui/classic-sea-former-fungus.md) ·
[Crossfire Workshop](../ui/design-workshop-sea-former.md)

Two independent Classic plays agree on the Kelp, Tidal and Mining completion
years, actor state and tile item words listed below. Another fresh run
encountered Doctrine: Mobility during the source fungus prefix. Exact
reference replay of the extended shelf resource sequence remains open.

The Classic paid height completions come from a single longer original run.
The two-run Classic shelf archive covers the shallow Raise refusal, the Lower
quote and its default cancellation. The live run follows the same authored
actor and equipment through both paid orders.

| Original action | Classic and Alien Crossfire observations |
| --- | --- |
| Cultivate Kelp Farm | Both completed Classic trajectories add Kelp in MY2117. The matching item transition `0x101002 → 0x109002` occurs in MY2105 when Kelp is the first job in the Crossfire fixture. [Crossfire Kelp](../ui/design-workshop-sea-former.md) |
| Construct Mining Platform | Both show the Tidal Harness replacement prompt with Cancel selected, preserve the existing improvement after Cancel, and retain the Tidal Harness until confirmed Mining finishes. Both completed Classic trajectories finish Mining in MY2129, preserve the existing Kelp, and follow the same authored actor as its native slot changes `7 → 3 → 2`. [Crossfire Mining](../ui/design-workshop-mining-platform.md) |
| Construct Tidal Harness | Both register the Tidal Harness effect `0x40` after four work turns. Both completed Classic trajectories add Tidal Harness in MY2121, retaining their earlier Kelp. [Crossfire Tidal](../ui/design-workshop-tidal-harness.md) |
| Plant Sea Fungus | Both complete from MY2102 through MY2107 on the shelf, setting `0x20` through native order 15. [Classic sea work](../ui/classic-sea-former-fungus.md) · [Crossfire Sea Fungus](../ui/design-workshop-sea-fungus.md) |
| Remove Sea Fungus | Both issue order 14 in MY2108 and restore the target item word in MY2113. Classic research can pause progress in MY2111. The expansion case pauses for Biogenetics in MY2112. [Classic sea work](../ui/classic-sea-former-fungus.md) · [Crossfire Sea Fungus](../ui/design-workshop-sea-fungus.md) |
| Terraform Up | Both show the sea-going-unit refusal on the sampled shelf. Classic accepts a 64-credit quote on contour 37 and completes in MY2153 at contour 47. Only the work site changes contour, and its Kelp and Mining Platform remain. Crossfire quotes 128 credits on its separate contour-36 tile and completes at contour 56. [Classic shelf refusal](../ui/classic-sea-former-fungus.md) · [Crossfire shelf refusal](../ui/design-workshop-sea-floor.md) · [Crossfire funded Raise](../ui/design-workshop-sea-floor-raise.md) |
| Terraform Down | Both quote 36 credits and preserve the original outcome on default Cancel. The paid Classic case runs from MY2130 through MY2141, changing the worked contour from 41 to 37 and the occupied capital from 64 to 51. The separate Crossfire paid case changes the worked contour from 50 to 36 and the occupied capital from 64 to 42. [Classic quote and Cancel](../ui/classic-sea-former-fungus.md) · [Crossfire sea height](../ui/design-workshop-sea-floor.md) |

## Former commands

| Original action | Classic and Alien Crossfire observations |
| --- | --- |
| Farm + Solar + Road | Both original normalized timelines match native orders, progress and all three improvement flags. The three effects first appear in MY2105, MY2109 and MY2110. [Classic work](classic-former-work.md) · [Crossfire work](gaian-compound-former-contract.md) |
| Farm + Mine + Road | Both original normalized timelines match. The effects first appear in MY2105, MY2113 and MY2114. [Classic work](classic-former-work.md) · [Crossfire work](gaian-former-work-and-routes.md) |
| Construct Road To | Native order 27 and original destination click. Both sampled routes build their two roads and clear the order in MY2105. [Classic routes](classic-former-automation.md) · [Crossfire routes](gaian-former-work-and-routes.md) |
| Construct Tube To | Native order 28 and source Road immediately, source Tube MY2105, movement MY2106, destination Road MY2107 and Tube MY2110, order clear MY2111. Both routes use original Hold on a new home Former during the work. [Classic completion](classic-former-tube-completion.md) · [Crossfire routes](gaian-former-work-and-routes.md) |
| Automatic Roads | Both one-city cases show the original no-more-connections notice, spend three movement thirds, and finish acknowledgment with native idle selection. [Classic automation](classic-former-automation.md) · [Crossfire automation](gaian-former-automation-contract.md) |
| Automatic Tubes | The same one-city stop behavior in both editions with the tube-specific original notice. [Classic automation](classic-former-automation.md) · [Crossfire automation](gaian-former-automation-contract.md) |
| Automatic Sensors | Both install a Sensor Array after native order 13 and work 2, 4 and 6. Original A activation later clears automation while preserving the Array and three movement thirds spent. [Classic activation](classic-former-activation.md) · [Classic automation](classic-former-automation.md) · [Crossfire automation](gaian-former-automation-contract.md) |
| Automatic Fungus Removal | Both move to the marked Fungus and accumulate 2, 4 and 6 work. Both capture actual A activation and the confirmed cancellation branch. Work falls from 6 to 4, with the tile and fungus intact. [Classic activation](classic-former-activation.md) · [Classic automation](classic-former-automation.md) · [Crossfire automation](gaian-former-automation-contract.md) |
| Autoimprove Home Base | Both build the initial Road immediately and continue to a second road and later waypoint. The routes use each original world's actual terrain and coordinates. [Classic automation](classic-former-automation.md) · [Crossfire automation](gaian-former-automation-contract.md) |
| Fully Automate Former | Both immediately build a Road and take a distinct route from Autoimprove Home Base. The Classic route is captured through the second Road. Its later A activation remains open. [Classic automation](classic-former-automation.md) · [Crossfire automation](gaian-former-automation-contract.md) |

These comparisons identify differences in the recorded fixtures. Different
source cities, coordinates, local coastline and research history limit direct
attribution of terrain extents and routes to the edition. Positive multi-city
automatic Roads and Tubes, damaged or cooperative work, save/reload during
active work, and continuous original animation timing remain open.
