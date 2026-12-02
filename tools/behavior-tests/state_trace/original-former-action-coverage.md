# Original Former action coverage

The original GOG Alien Crossfire Super Former at `[5,37]` in the protected
TRACE950 fixture exposes 28 enabled action rows and six separators at
1024×768. The menu test verifies each row's measured bounds, label, order,
state and glyph bounds. The row list is specific to the unit, tile and
technology state used in the original capture. [Original menu and full
world fixture](workshop-t950-condenser-contract.md) · [Menu verifier](../test_original_former_action_coverage.py)

| Original action | Recorded execution or remaining observation |
| --- | --- |
| Cultivate Farm, Construct Mine, Plant Forest, Build Road | Initiation, continuation, completion and selected replacement paths on flat land. The recorded timing cases exercise cancellation and resume. [Former work](../ui/former-work-contract.md) |
| Construct Solar Collector | The original Solar Collector bit and later turn are observed in the campaign. [Rover Formers' Solar Collector](post-retirement-t560.md) |
| Construct Soil Enricher | Full original order on a Farm, Military Command Nexus cancellation, retained work and same-tile restart. [Completion](workshop-t950-soil-enricher-contract.md) · [Cancellation](workshop-t950-terraform-cancel-contract.md) · [Restart](workshop-t950-terraform-restart-contract.md) |
| Construct Mag Tube | Road, two next original Mag Tube improvements and the first connected movement readback. [Road and tube replay](gaian-road-mag-tube-replay-contract.md) |
| Construct Sensor Array | The original human Former and AI routes preserve target sites and work/completion samples. [Human Former](thorny-vineyard-sensor-contract.md) · [AI Former](ai-peacekeeper-sensor-contract.md) |
| Plant Fungus | Original target, job progression, completion and resulting tile state. [Original planting](gaian-plant-fungus-replay-contract.md) |
| Remove Fungus | Land work and clearing are recorded for stock and Fungicidal Formers. Sea removal and cancellation need their own cases. [Land clearing](design-workshop-fungicide-tanks.md) |
| Construct Condenser | Original assignment, completion and eighteen measured climate changes. [Original Condenser](workshop-t950-condenser-contract.md) |
| Construct Thermal Borehole | Original replace warning, cancel, Continue, progress and completed map changes. [Original Borehole](workshop-t950-thermal-borehole-contract.md) |
| Construct Bunker, Construct Airbase, Construct Echelon Mirror | Original menu input, work progression, completion and first target item change. [Super Former improvements](workshop-t950-advanced-improvements.md) |
| Drill to Aquifer, Terraform Level | The Super Former menu presents the rows. Direct original assignment, progress and completion remain open in this inventory. |
| Terraform Up, Terraform Down | Original unaffordable land Raise, Sea Former Raise refusal and paid Sea Former Lower. Successful land height changes and any successful sea Raise require their own original witnesses. [Land quote](workshop-t950-land-raise-shortfall-contract.md) · [Sea orders](../ui/design-workshop-sea-floor.md) |
| Cultivate Kelp Farm, Construct Mining Platform, Construct Tidal Harness | Completed by the original authored Sea Former in separate traces, including cancel and replacement at one shared sea tile. [Kelp](../ui/design-workshop-sea-former.md) · [Mining](../ui/design-workshop-mining-platform.md) · [Tidal](../ui/design-workshop-tidal-harness.md) |
| Plant Sea Fungus, Remove Sea Fungus | Original initiation, progress and completion remain open in this inventory. |
| Farm + Solar + Road | One original pointer order completes all three improvements. The endpoint keeps the compound HUD and native state word `0x200`. [Compound original route](gaian-compound-former-contract.md) |
| Farm + Mine + Road, Construct Road To, Construct Tube To | Measured Super Former menu rows. Original task order, routing, interruption and completion remain open. |
| Automatic Roads, Automatic Tubes, Automatic Sensors, Automatic Fungus Removal, Autoimprove Home Base, Fully Automate Former | Measured Super Former menu rows. Original choice, work, movement, stop and cancellation sequences remain open. |

The 26 terrain variants and ten worker commands in the candidate terrain
runner exercise mounted controls and native state. Their application results
have a separate count from the original observations above. The original cases
also leave open damaged and mixed workers, cross-domain queues, shared work,
and completion across a save/load boundary. [Candidate terrain runner](terraform-actions.md)
