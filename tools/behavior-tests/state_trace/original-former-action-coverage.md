# Original Former action coverage

The GOG Alien Crossfire tests measure the stock and Workshop Former controls,
world and terrain effects, and the original dialogs those orders open. The
TRACE950 Super Former fixture presents 28 enabled action rows and six
separators with measured bounds at 1024×768. Its menu depends on the unit,
terrain and technologies. [Original menu and full world fixture](workshop-t950-condenser-contract.md) ·
[Menu verifier](../test_original_former_action_coverage.py) ·
[Classic and Alien Crossfire comparison](classic-former-edition-comparison.md)

## Land work

| Original action | Recorded behavior |
| --- | --- |
| Cultivate Farm | Assignment, progress, completion, cancellation and resumption. [Former work](../ui/former-work-contract.md) |
| Construct Soil Enricher | Full original order on a Farm, Military Command Nexus cancellation, retained work and same-tile restart. [Completion](workshop-t950-soil-enricher-contract.md) · [Cancellation](workshop-t950-terraform-cancel-contract.md) · [Restart](workshop-t950-terraform-restart-contract.md) |
| Construct Mine | Independent assignment, continuation and completion on flat land. [Former work](../ui/former-work-contract.md) |
| Construct Solar Collector | Completed improvement in the campaign and individually observed work inside the compound sequence. [Rover Formers' Solar Collector](post-retirement-t560.md) · [Compound work](gaian-compound-former-contract.md) |
| Plant Forest | Independent assignment, continuation, completion and selected replacement paths on flat land. [Former work](../ui/former-work-contract.md) |
| Build Road | Assignment and completion, plus construction through direct and destination orders. [Former work](../ui/former-work-contract.md) · [Destination work](gaian-former-work-and-routes.md) |
| Construct Mag Tube | Road, two next original Mag Tube improvements and the first connected movement readback. [Road and tube replay](gaian-road-mag-tube-replay-contract.md) |
| Construct Bunker | Measured input, progress and completed item change. [Super Former improvements](workshop-t950-advanced-improvements.md) |
| Construct Airbase | Measured input, progress and completed item change. [Super Former improvements](workshop-t950-advanced-improvements.md) |
| Construct Sensor Array | The original human Former and AI routes preserve target sites and work/completion samples. [Human Former](thorny-vineyard-sensor-contract.md) · [AI Former](ai-peacekeeper-sensor-contract.md) |
| Remove Fungus | Completion for stock and Fungicidal Formers. [Land clearing](design-workshop-fungicide-tanks.md) |
| Plant Fungus | Target, work progression, completion and resulting tile state. [Original planting](gaian-plant-fungus-replay-contract.md) |
| Construct Condenser | Assignment, completion and eighteen measured climate changes. [Original Condenser](workshop-t950-condenser-contract.md) |
| Construct Echelon Mirror | Measured input, progress and completed item change. [Super Former improvements](workshop-t950-advanced-improvements.md) |
| Construct Thermal Borehole | Replacement warning, Cancel, Continue, progress and completed map changes. [Original Borehole](workshop-t950-thermal-borehole-contract.md) |
| Drill to Aquifer | The original spends 18 work turns on `[20,68]` and finishes with a River and a Moist HUD classification. [Aquifer and compound mining](gaian-former-work-and-routes.md) |
| Terraform Up | Nine-credit paid completion raises the target from 1,212 m to 2,812 m. [Unaffordable land quote](workshop-t950-land-raise-shortfall-contract.md) · [Land height and leveling](land-former-height.md) |
| Terraform Down | Nine-credit paid completion lowers the target to 912 m and changes Rocky to Rolling. [Land height and leveling](land-former-height.md) |
| Terraform Level | The eight-turn order changes Rocky to Rolling at constant elevation. [Land height and leveling](land-former-height.md) |

## Sea work

| Original action | Recorded behavior |
| --- | --- |
| Cultivate Kelp Farm | Original authored Sea Former completion, including cancellation and replacement at one shared sea tile. [Kelp](../ui/design-workshop-sea-former.md) |
| Construct Mining Platform | Original authored Sea Former completion and replacement. [Mining](../ui/design-workshop-mining-platform.md) |
| Construct Tidal Harness | Original authored Sea Former completion and replacement. [Tidal](../ui/design-workshop-tidal-harness.md) |
| Plant Sea Fungus | Six-turn order and completion on the sampled Ocean Shelf. [Sea fungus](../ui/design-workshop-sea-fungus.md) |
| Remove Sea Fungus | The same Sea Former removes the fungus it planted on the same tile in a second six-turn job. [Sea fungus](../ui/design-workshop-sea-fungus.md) |
| Terraform Up | The original refuses at the sampled Ocean Shelf height. A funded deep-water branch pays 128 credits and raises the ocean contour from 36 to 56 over twelve work turns. [Shelf refusal](../ui/design-workshop-sea-floor.md) · [Funded deep Raise](../ui/design-workshop-sea-floor-raise.md) |
| Terraform Down | Original quote, default Cancel, confirmed debit and completed lowering that changes two observed coastal sites. [Sea height](../ui/design-workshop-sea-floor.md) |

## Former commands

| Original action | Recorded behavior |
| --- | --- |
| Farm + Solar + Road | One original pointer order completes Farm, Solar Collector and Road. The final HUD keeps the compound status with native state word `0x200`. [Compound original route](gaian-compound-former-contract.md) |
| Farm + Mine + Road | The same worker builds Farm, Mine and Road in MY2105, MY2113 and MY2114. [Aquifer and compound mining](gaian-former-work-and-routes.md) |
| Construct Road To | One destination selection sends the worker to `[22,68]`. It builds a road at the source and then at the destination before clearing the order. [Destination work](gaian-former-work-and-routes.md) |
| Construct Tube To | One destination click leads to Road then Mag Tube at the source, movement, then Road and Mag Tube at the destination. [Destination work](gaian-former-work-and-routes.md) |
| Automatic Roads | One-city refusal, movement spent, Operations Director acknowledgment and idle order. [Original automation](gaian-former-automation-contract.md) |
| Automatic Tubes | One-city refusal, movement spent, Operations Director acknowledgment and idle order. [Original automation](gaian-former-automation-contract.md) |
| Automatic Sensors | First Sensor Array completion and explicit exit from automation. [Original automation](gaian-former-automation-contract.md) |
| Automatic Fungus Removal | Moves to fungus, accrues work and opens the original cancellation prompt. [Original automation](gaian-former-automation-contract.md) |
| Autoimprove Home Base | Builds two sampled roads and advances to a later destination. [Original automation](gaian-former-automation-contract.md) |
| Fully Automate Former | Builds two sampled roads, moves and exits automation through the verified original control. [Original automation](gaian-former-automation-contract.md) |

The original work remaining includes damaged and mixed workers, cross-domain
queues, shared work, completion across a save/load boundary, and continuous
work or movement animation timing. A separate two-city pilot also refuses
Automatic Roads from the bare midpoint. Successful Automatic Roads and Tubes
connections across multiple bases remain open. The candidate terrain runner
exercises its own 26 terrain variants and ten worker commands.
[Candidate terrain runner](terraform-actions.md)
