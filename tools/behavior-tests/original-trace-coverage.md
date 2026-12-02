# Original-game trace coverage

This ledger tracks original-game observations and the scenario families still
needed to study *Sid Meier’s Alpha Centauri* and *Alien Crossfire*. The baseline
is repository commit `d1e3eb51`. Its executable-backed records use the supported
GOG *Alien Crossfire* 2.0 `terranx.exe`, including cases in which that executable
uses the base-game faction roster. Evidence for the separate `terran.exe`,
other releases and other localizations requires its own verification. [Original
executable and capture protocol](README.md#capture-or-compare-with-the-original)

The locally installed Alpha Centauri manual (`Manual.pdf`, printed pages 6–145
and 152–207) and Alien Crossfire readme (`readme_ac.txt`) supply the feature
inventory. The evidence links below supply observed behavior. The manual and
readme identify features to exercise, including expansion changes to native
life, diplomacy, sea borders, and multiplayer. Keep base-game and expansion
controls explicit wherever both are in scope.

## Evidence and counting

| Status | Evidence required |
| --- | --- |
| Repeated original scenario | At least two independent runs of the pinned original from fresh declared input. Every required checkpoint and observed field agrees. |
| Repeated original helper | The same repeat requirement, with observations limited to the called original function and its declared fixture. |
| Diagnostic or rejected | A partial channel, unverified field, failed action, incomplete run, or differing repeats. Keep the reason and evidence with the attempt. |
| Candidate only | Native or browser runs of the reimplementation, including those driven by synthetic state or input. |
| Unobserved | A scenario or field with no verified original-game result in this ledger. |

Count unique scenario inputs, their checkpoints, and the fields or event channels
observed at each checkpoint. Record each evidence package once even when several
rows refer to it. An all-player snapshot can have partial field coverage. An
input receipt can confirm delivery while the game response remains unknown.
The [UI](ui/catalog.json), [pending UI](ui/pending-catalog.json),
[economy](economy/catalog.json), and [helper](catalog.json) catalogs
track their supported execution sets. This ledger tracks the research boundary.

## AI and opponent turns

The two seeded natural-startup profiles freeze the same Gaian/Citizen
flat-arid 40×80 setup through the first real end turn. They each record three
checkpoints, with seven factions, seven units and seven bases at every point.
All six opponent units move while the held human unit stays. In the expanded
profile, all six opponent bases switch Scout Patrol to Colony Pod and their
mineral stores move from five to six. The University gains technology row 3.
Both profiles use repeat 2 and overlap on the shared core state. [Natural-startup
profiles](state_trace/reference-profile-contract.md) · [Repeat
manifest](state_trace/reference-manifest.json) · [Expanded original
observations](state_trace/observations/smacx-gog-2.0-natural-startup-economy-research.json)

The explicit seven-player fixture has three repeat-2 scenarios and seven total
checkpoints. The single end-turn scenario starts each base on Colony Pod with
three minerals and each faction owning technology row 6. After the turn the six
opponent bases have Formers, the human keeps Colony Pod, and every base has four
minerals. The six opponent units stay on their initial tiles and the University
gains row 3. The move and Hold cases are human-action controls with opponent
state preserved. [Declared fixture](state_trace/explicit-world-contract-v2.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-explicit-seven-world-v2-native-defaults.json)
· [Repeat manifest](state_trace/explicit-world-reference-manifest.json)

These snapshots establish selected outcomes at turn boundaries. The later
execution and selection traces add observed calls during one round. AI
scoring, causal evaluations and random draws remain unobserved. The
[candidate opening controller](state_trace/computer-production-contract.md) is
GLSMAC application coverage. The older [unseeded original
runs](state_trace/rejected/natural-unseeded-v1/README.md) are rejected because
starting and post-turn positions differed.

| Scenario family | Declared controls and observations to add |
| --- | --- |
| Turn scheduler | Run multiple rounds with paused turns. Vary map, seed, difficulty, stock base/expansion roster and the human slot. Mark per-owner turn start, upkeep, movement, end, and any interruptions. Preserve all-player stable snapshots before and after each phase plus the event order between them. |
| Research, spending and policy | Pair directed and blind settings, alternate faction agendas and distinct science inputs. Observe actual target IDs, progress, completions, acquisition source, allocation, energy spending and social-policy changes. Separate faction initialization grants from completed research and trades. |
| City decisions | Vary population, tile candidates, specialists, urgency, facilities, support, and access to land or sea designs. Observe worked tiles, citizen roles, queue/project transitions, mineral accounting, purchases, construction, unit birth and founding. |
| Unit design | Observe when the AI creates a design, fields and abilities it chooses, and when its cities select, prototype or stop using that design. Track the faction's actual design catalog, tech ownership, production queues, upgrades, and resulting units. |
| Movement and exploration | Provide alternative routes under fog, obstacles, faction borders, transports, pods and native-life encounters. Observe selected unit, path steps, order transitions, spent movement, visibility changes and stop reason. Extend identity through births, deaths and array compaction. |
| Combat and defense | Vary odds, range, transport, defended tiles and stacked units. Observe attack selection, target, movement/damage/casualties, retreat or disengagement, and subsequent AI orders. Record random inputs and event order where the observer verifies them. |
| Diplomacy and long-horizon decisions | Control first contact, prior relations, competing demands, council eligibility and victory threats. Track offers, replies and treaty effects for human–opponent and opponent–opponent pairs. Include turn checkpoints before and after events, faction elimination and final score. |

## Design Workshop

Four repeat-2 original helper suites contain 5,528 recorded cases covering
5,514 unique fixture inputs across the basic cost matrix, chassis sweep,
held-out sweep and sea weapon-mode-11 cases. They call the original base-cost routine with declared
chassis, weapon, armor and reactor fields and no abilities. Three separate
repeat-2 starting-component cases probe initial stock unit recipes. Workshop
actions, actual prototype surcharges and production changes are outside the
helper scope. [Helper contract](contracts.md) · [Base-cost
matrix](observations/smacx-gog-2.0-prototype-base-cost.json) · [Chassis
sweep](observations/smacx-gog-2.0-prototype-cost-chassis-sweep.json) ·
[Held-out sweep](observations/smacx-gog-2.0-prototype-cost-held-out.json) ·
[Sea mode](observations/smacx-gog-2.0-prototype-cost-sea-mode11.json) ·
[Starting components](observations/smacx-gog-2.0-starting-unit-components.json)

The in-game menu traces cover the HQ control structure through the declared
menu interactions. Main's existing-design Workshop proofs exercise the
candidate's production draft, existing-design browsing and previews. The direct original Workshop captures appear below.
[Original menu scope](ui/ingame-menus-contract.md) · [Candidate Workshop
contract](ui/unit-workshop.md) · [Candidate browser
proof](ui/unit-workshop-browser-proof-v1.md)

| Scenario family | Declared controls and observations to add |
| --- | --- |
| Open, browse and exit | Extend the recorded U and pointer flow to HQ and the production pane. Record return targets, focus, existing and preset rows, navigation, confirmations and canceled actions through pointer and keyboard. |
| Components and choices | Use early- and later-tech fixtures. Enumerate available, disabled and selected chassis, weapons, armor, reactors and both abilities across land, sea and air. Record rejected or reset combinations and effects on stats, name, price and preview. |
| Authoring and persistence | Compare working names, manual rename, duplicates and cancel/apply/done. Check design identity, saved values and production-list changes after reopen and original Save/Load. Capture ownership and every base queue before and after. |
| First prototype and production | Extend the first Laser Squad build to already-prototyped and faction-specific components, multiple bases, and facility prerequisites. Record displayed normal/prototype prices, actual production deductions, completion, and resulting design access, morale and unit stats. |
| Obsolete, upgrade and retire | Exercise manual and technology-driven obsolescence, individual and bulk upgrade, inadequate energy and retirement with live or queued units. Track energy, eligible targets, units and queue changes, and unaffected opponents. |
| Presentation | Record open/replace/close and nested picker lifecycles, visible text and disabled controls, input focus, and preview asset selection, frames and sound. Use independent observation channels for time-sensitive output. |

## Original captures added since the baseline

Two fresh Alien Crossfire fog runs cover 11 checkpoints. The original
Scout reveals six tiles on the eastward route and keeps all six explored
after returning. Five darken when the Scout leaves and regain their
original bright paint when the preference is turned off. The trace
compares all seven factions' discovered sets and the full 1,600-tile
native sampling at each checkpoint. The index links four measured
preference clicks and 41 viewport sample centers to their bounds.
[Original fog exploration](ui/crossfire-fog-exploration.md)

Two TRACE920 originals trace the Photon Wall component, the new roster
icon after Apply, the distinct production art and the living unit's HUD
portrait. The selected unit's two-state map blink translates 96 pixels
with the native move from `[4,38]` to `[6,38]`. The Workshop preview
records its measured orbit and silhouette placement. Exact preview
phase order and movement frames between tiles remain open.
[Original Workshop and map art](state_trace/workshop-t920-photon-art-contract.md)

The original TRACE950 Super Former menu test covers its 28 enabled
choices and six separators. Fresh original Bunker, Airbase and Echelon
Mirror forks preserve their actual clicks, all-faction world state and
the target's first item-word change after 2, 4 and 5 ordinary advances.
The coverage inventory links earlier land and sea work and identifies
original execution still needed for other orders.
[Alien Crossfire action inventory](state_trace/original-former-action-coverage.md) ·
[Classic and Alien Crossfire comparison](state_trace/classic-former-edition-comparison.md) ·
[Original improvement work](state_trace/workshop-t950-advanced-improvements.md)

In two original Farm + Solar + Road runs, one menu click starts work at
`[20,68]`. Farm completes in MY2105, Solar Collector in MY2109 and Road
in MY2110. The order and work counters are cleared at the first state
with all three improvements. The compound status stays painted at that
boundary. The index links 12 actual pointer actions to the controls that
preceded them. Isolated menu glyphs resolve both plus signs in the label.
[Original compound Former order](state_trace/gaian-compound-former-contract.md)

The original Aquifer changes 59 river flags and 124 climate bytes in the
seeded fixture. Farm + Mine + Road completes all three improvements at
`[20,68]`. Destination work preserves the exact original selection of
`[22,68]`. Road To builds two roads and clears in MY2105. Tube To first
lays roads on the bare tiles and then builds their tubes before clearing
in MY2111. [Original work and destination orders](state_trace/gaian-former-work-and-routes.md)

Original paid Terraform Up and Down each quote nine credits at `[21,67]`
and finish at different contours. Terraform Level changes the same starting
site from Rocky to Rolling at constant elevation. A separate authored Sea
Former plants and removes sea fungus on the same shelf tile. [Land height and
leveling](state_trace/land-former-height.md) · [Sea fungus](ui/design-workshop-sea-fungus.md)

The original Sea Former also finishes paid Terraform Up in deep water at
`[23,67]`. The measured quote is 128 credits. The site holds contour 36
through the work and reaches contour 56 in MY2113.
[Funded deep-water Raise](ui/design-workshop-sea-floor-raise.md)

The six original automation routes capture network refusals with one city,
a completed sensor, movement and cancellation during fungus removal, and
distinct Home Base and Fully Automate road sequences. [Original Former
automation](state_trace/gaian-former-automation-contract.md)

In paired originals at Gaia's Landing `[19,67]`, the land Colony Pod
joins at population one, while the authored Sea Colony Pod receives the
land-and-sea refusal and stays in place. A separate protected TRACE930
case records the stock Pod joining Children of Earth `[0,38]` at
population seven. The original immediately reaches eight with the Hab
Complex still absent, keeps the other actor rows through slot compaction,
and paints its original population tutorial.
[Original coastal-port control](ui/colony-port-build.md) ·
[Original population-seven join](state_trace/colony-t930-capped-join.md)

In the paired deep-ocean variant, the same original armored Sea Colony
Pod receives an adjacency refusal west of the target. At `[23,67]`
the original HUD reads Ocean, depth 1,162 m. Cancel preserves the pod.
Confirming the original naming prompt consumes it and creates Garden of
the Deep with a Pressure Dome. The trace compares all 1,600 tiles and
records the 28 observed territory-owner changes.
[Original deep-ocean founding](ui/colony-deep-ocean-found.md)

The recovered Alien Crossfire campaign through turn 1640 adds the
Secrets of the Human Brain award, the Biomachinery choice and the
Morgan Antimatter asteroid notice. Its paired archive checks preserve
524 earlier tile item-word changes, 599 tile records across six fields
at the strike and the observed loss of Morgan Antimatter at `[4,76]`.
The location index links 54 original inputs and the sampled native
world before and after the strike, including the final 36 cities and
1,997 actors. The save receipt binds to the original confirmation.
[Original turn 1640 observations](state_trace/post-retirement-t1640.md)

The paired Alien Crossfire Workshop route follows the applied Recon Rover
through 20 ordinary turns, two original Save Game confirmations and 21
settled all-faction worlds. The location index links 89 measured mouse
inputs and 77,385 paired native placements, including 43,008 actor
positions, 777 city positions and 33,600 tiles. Unit birth remains open
for this route.
[Original Workshop role and progress](state_trace/workshop-t1180-role-progress-contract.md)

The Classic Economy Scan records two selections, an automatic Who’s Who
rotation and a return to the Main Scan in one original mission year. Its
12 input locations resolve to measured controls. The actor index binds
both native capital readbacks and 33 cities belonging to the two rivals
named in the original Who’s Who pane. The painted economy totals and the capital’s local
Economy, Psych and Labs values retain their separate scopes.
[Original Economy Scan](state_trace/classic-rival-colony-cadence-economy-scan-turn-420.md)

The Classic orbital attack captures 16 sampled burst poses and the
transition to the result notice. Two matched pairs at different SFX
gains confirm audio signal at stock gain and digital silence at the
original left stop. All four runs keep the same 13 mechanics checkpoints.
The Human Genome trace captures the Datalinks title, construction notice
and two locator pulses at the native project city. Individual sounds and
full-screen original movie playback remain open.
[Orbital attack presentation](ui/classic-orbital-attack-presentation.md) ·
[Controlled SFX gain](ui/classic-orbital-attack-sfx-gain.md) ·
[Human Genome presentation](ui/classic-human-genome-presentation.md)

The AI opening trace records one repeat-2 original scenario and five
checkpoints across Mission Years 2101–2103. It retains all seven factions
and their units and bases, including movement, orders, damage, worked tiles, actual
production and research. All six AI units move in both rounds. In the second
round, Morgan wraps from x=39 to x=0 and selects Synthmetal Sentinels while the
Spartans select Scout Rover. Four opponent factions start accumulating research
by 2103. The scenario records stable turn outcomes and leaves within-turn
decisions and longer campaigns open.
[AI opening contract](state_trace/ai-opening-contract.md) ·
[Cases](state_trace/cases/ai-opening-turns.json) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-opening-turns.json)

The longer stock AI opening trace records all factions through MY2109,
with nine matching checkpoints in two original runs. Every AI starting
unit changes tile at each observed year boundary, including a Spartan
Scout Rover wrapping across the seam. The University acquires its
previous research target in MY2107 and Morgan acquires its target in
MY2108. A Gaian Formers appears in MY2108, and Morgan produces Synthmetal
Sentinels at (37, 53) in MY2109. Native home assignments, project changes,
and mineral resets identify both production transitions.
[Longer AI opening contract](state_trace/ai-later-opening-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-later-opening-turns.json)

The stock arid expansion census exports 17 original checkpoints through
MY2132. Two runs agree on four later rival unit births and native rosters
shrinking from 12 to 8 to 7. It retains each vehicle slot and raw home
base reference through compaction. All seven starting bases remain size
one. The University and Believers each reach 36 minerals on their Colony
Pod projects, and the sampled worlds contain one human Pod and zero rival
Pods at the final checkpoint. The cause of each loss and any rival founding
remain separate observations.
[Stock expansion census contract](state_trace/ai-rival-expansion-stock.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-rival-expansion-stock.json)

The separate farm and resource fixture records eight original checkpoints
and the production and early movement of three rival Colony Pods. The
production checkpoints show the Hive Pod in MY2109 and the University and
Peacekeeper Pods in MY2110. Native home references, mineral transitions,
population dropping from two to one, and original tile routes agree in
two runs through MY2114. The loaded terrain census confirms the declared
resource and improvement inputs. This fixture observes routes through MY2114.
[Rival Colony Pod contract](state_trace/ai-rival-pods.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-rival-pods.json)


The controlled coastal Hive opening traces one original rival founding
through four matching all-player checkpoints and ten original hardware
execution events. The declared Hive starting Pod moves from (4,68) to
(6,68) to (8,68). During the MY2104 Hive turn, original code initializes
Proletarian Knot at (8,68) and consumes the Pod before the University turn.
All seven factions and the resulting vehicle slot compaction are checked.
Founding by a previously produced Pod and site scoring remain open.
[Hive founding contract](state_trace/ai-rival-founding.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-rival-founding.json)

The first-round execution-order trace records one repeat-2 scenario and two
all-player checkpoints. It adds 32 original events for faction upkeep, enemy
turns, global upkeep and one Spartan Scout Rover's position writes. The
rover's completed positions run (32,20) → (34,20) → (35,19). Playable slots 2
through 7 each enter upkeep and their enemy turn before global turn upkeep.
The later all-rival trace covers first-round substeps. Scoring, timing and later rounds remain open.
[AI execution-order contract](state_trace/ai-first-round-order-contract.md) ·
[Cases](state_trace/cases/ai-first-round-order.json) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-first-round-order.json)


The original AI base decision trace records 42 guarded native call
boundaries and two all-player snapshots, both independently matched to
the first-round order case. Each rival gains one mineral while upkeep
keeps Scout Patrol active. Its later selector returns Colony Pod, and
the commit receives that project and updates the live queue. The
University repeats the same selection and commit with Colony Pod
already queued. Candidate scores, random draws and the reason for
that repeat remain open.
[AI base decisions contract](state_trace/ai-base-decisions-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-base-decisions.json)


The original rival attack trace records six checkpoints and 14 hardware
entries in two runs. The declared adjacent Scouts are at Vendetta with a
staged Gaian injury. During the Hive turn, original combat evaluates and
executes the attack, then removes the Hive Scout before the University
turn. The Gaian defender survives and promotes to Green. The trace records
all seven factions and the promotion, milestone and gallery controls.
[Hive attack contract](state_trace/ai-rival-attack.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-rival-attack.json)


The University technology trace records five matching all-player snapshots
and twelve guarded original events. Setup grants Information Networks.
The year-one free selection chooses and acquires Applied Physics with
zero labs. The next original research call selects Planetary Networks
with two labs and keeps ownership fixed. Independent readback confirms
the two earlier University bit writes across all 89 technology rows.
[University technology contract](state_trace/ai-technology-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-technology.json)


The continuation through MY2107 records seven matching all-player
checkpoints and eleven University research events. University Base adds
three labs to nine against the original threshold of ten. The original
awards Planetary Networks, clears the 12 accumulated labs including
surplus, and selects Biogenetics before returning from the same call.
The ownership write changes only the University bit for that technology.
[University research completion contract](state_trace/ai-research-completion-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-research-completion.json)


The AI Hurry and collection trace records a stock opening round across
three checkpoints and 25 hardware events. Morgan spends seven credits
on Synthmetal Sentinels and raises mineral stock from six to eight.
Sparta spends one credit on Scout Rover while integer stock stays at six.
All seven original treasury balances reconcile with the observed
collection and debit writes.
[AI Hurry spending contract](state_trace/ai-hurry-energy-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hurry-energy.json)


The all-rival movement trace records 85 original events and two matching
all-player endpoints. Five Scouts each complete one step. The Spartan
Rover completes two steps at (34,20) and (35,19). Each action preserves
the independently read order and spent movement as well as eight native
coordinate writes, including the temporary lift values. The original
Spartan subtrace matches the earlier focused recording.
[All-rival movement contract](state_trace/ai-rival-movement-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-rival-movement.json)


The rival Former trace follows one declared Hive starting unit through
seven original checkpoints and 26 native events. The AI arrives at (1,1),
assigns Forest, and advances work through 2, 4 and 6. Completion clears
its order and adds exactly the native Forest bit. Only the unit and
Centauri Ecology are granted by the fixture. Actual assignment and work
come from ordinary original AI turns.
[AI Former Forest contract](state_trace/ai-rival-former-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-rival-former.json)


The University growth trace records nine checkpoints and 26 native
original events on the declared farm and resource map. Population rises
from one to two, and the worked mask adds tile (14,8) while retaining the
center and earlier worked tile. The original routine reads three nutrients
and zero minerals or energy from the new tile. The city intake increases
from five to eight, and its surplus rises from three to four.
[AI city growth contract](state_trace/ai-city-growth-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-city-growth.json)

The opening production trace adds one repeat-2 original scenario and three
checkpoints. It changes only the Spartan starting mineral store from 5 to 25
before recording. In the next round one new Spartan Scout Patrol appears at
(34,20) with the city at (32,20) as its verified native home base. The city
ends with 15 minerals compared with 6 in the unmodified control, and both
select Colony Pod next. Other starting stock levels and later production
remain open. [AI production contract](state_trace/ai-opening-production-contract.md) ·
[Cases](state_trace/cases/ai-opening-production.json) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-opening-production.json)

The Design Workshop trace records one repeat-2 original scenario and nine
checkpoints. The player opens with U, selects stock Formers, opens the weapon
picker, changes the draft to Hand Weapons, and applies it. Apply selects the
existing Scout Patrol, leaving the active prototype inventory unchanged.
Cancel, reopen and Escape exercise the return and draft reset. At each
checkpoint the observer checks the captured world projection for all seven
factions and reads the 512 prototype slots. Other component controls and
preview timing remain open.
[Workshop contract](ui/design-workshop-trace.md) · [Cases](ui/cases/design-workshop.json) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop.json)

The Workshop creation trace adds one repeat-2 original scenario and eight
checkpoints. A declared Applied Physics starting-tech swap makes Laser
available. Apply creates Laser Squad in slot 64 with its prototyped flag
clear. It remains active after Done, reopening and Escape. The next draft
uses slot 65. Production and persistence to disk remain open.
[Workshop creation contract](ui/design-workshop-creation.md) ·
[Cases](ui/cases/design-workshop-creation.json) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-creation.json)

The Workshop retirement trace records one repeat-2 original scenario and
eleven checkpoints. It creates an unbuilt Laser Squad in slot 64, then
exercises the retirement prompt twice. The default Never Mind preserves the
design. Confirming Retire removes it, and reopening makes slot 64 available
for a draft again. Retirement of built or queued units remains open.
[Workshop retirement contract](ui/design-workshop-retirement.md) ·
[Cases](ui/cases/design-workshop-retirement.json) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-retirement.json)

The Workshop first-production trace records one repeat-2 original scenario
and 15 checkpoints. Apply creates Laser Squad in slot 64. The base picker
can highlight it without changing the active Colony Pod project, and OK
commits the switch. Minerals rise from 13 to 15 through MY2103. The first
Laser Squad appears at its home base in MY2104, the mineral store reaches
zero, and the prototype flag becomes true. The milestone opens, then Close
returns to the selected unit and build notification. Repeat builds, queues,
hurrying and milestone playback remain open.
[Workshop first-production contract](ui/design-workshop-first-production.md) ·
[Cases](ui/cases/design-workshop-first-production.json) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-first-production.json)

The first-city Save and Load trace records one repeat-2 original scenario and
ten checkpoints. Cancel creates no file. Confirming Save creates the declared
file without changing the observed world. Holding the Scout changes its
native order, and same-process Load restores the saved order and observed
world across all seven factions. Fresh-process loading of that case, other
save contexts and later-year state remain open.
[Save and Load contract](state_trace/save-load-contract.md) ·
[Cases](state_trace/cases/save-load.json) ·
[Original observations](state_trace/observations/smacx-gog-2.0-save-load.json)

The multiplayer setup trace records one repeat-2 original scenario and ten
checkpoints. The TCP/IP option remains selected after End. The next dialog
defaults to Host, accepts selection of Join, and Cancel returns to the main
menu. Reopening returns to default TCP/IP. Selecting Hotseat opens the New,
Scenario and Load choices, and Escape returns to the main menu. Starting a
session, connecting and exchanging game state remain open.
[Multiplayer setup contract](ui/multiplayer-setup-trace.md) ·
[Cases](ui/cases/multiplayer-setup.json) ·
[Original observations](ui/observations/smacx-gog-2.0-multiplayer-setup.json)

The Social Engineering Politics trace records two repeat-2 original cases and
15 checkpoints. Both start with 111 observed credits. With Ecology, only
Frontier is visible and clicking the Police State cell leaves the draft
unchanged. Doctrine: Loyalty exposes Police State. Reset and Cancel discard
the proposed choice. Confirm stores it and its ratings as pending while the
current model stays Frontier and energy remains 111 in Mission Year 2101.
Reopening shows the pending draft. [Social Engineering contract](ui/social-engineering-politics.md) ·
[Cases](ui/cases/social-engineering-politics.json) ·
[Original observations](ui/observations/smacx-gog-2.0-social-engineering-politics.json)

The Politics activation trace records two repeat-2 original cases and 14
checkpoints. Both cases choose Police State under Doctrine: Loyalty. Confirm
queues it at MY2101 and activates it with its ratings in MY2102. Cancel leaves
Frontier active. Both cases gain one credit to reach 112, with zero paid
upheaval cost. The observed world and all six opponent Social Engineering
records agree between the cases. Other policies, nonzero costs and timing
within the turn remain open.
[Politics activation contract](state_trace/social-politics-activation.md) ·
[Cases](state_trace/cases/social-politics-activation.json) ·
[Original observations](state_trace/observations/smacx-gog-2.0-social-politics-activation.json)

Four repeat-2 diplomacy helper scenarios record 24 action checkpoints.
Each action queries or changes a declared directed relationship mask. The
observer reads all 56 initialized slots at each checkpoint, covering 42
non-self playable pairs plus self and native-slot guards. The records retain
the query's matched mask or the changes to relationship flags and the
accompanying native counter. The live Hive case below exercises the same
relationship flags through the actual dialog. [Relationship helper contract](diplomacy/README.md) ·
[Cases](diplomacy/relationship-flags-cases.json) ·
[Original observations](diplomacy/smacx-gog-2.0-relationship-flags.json)

The Hive Commlink negotiation trace records one repeat-2 original scenario
and nine checkpoints. A declared known contact opens Yang's actual dialog.
The player declines a technology exchange, then an appeal for Centauri
Ecology, then the Treaty of Friendship. The truce bit appears in both
directions at the treaty offer and remains after the refusal and return to
the map. Technology ownership, energy and every other recorded relationship
field stay unchanged. First contact discovery, positive trade and treaty
acceptance remain open.
[Hive Commlink contract](state_trace/hive-commlink-negotiation.md) ·
[Cases](state_trace/cases/hive-commlink-negotiation.json) ·
[Original observations](state_trace/observations/smacx-gog-2.0-hive-commlink-negotiation.json)

Six repeat-2 conventional combat helper cases record 24 action checkpoints.
The original basic offense/defense calls return raw strength values and update
the native morale output slots. Fixtures cover paired units on open land with
different components and morale settings, a paired damage control, and
Soporific Gas with and without Dissociative Wave. The live Scout case below
records final odds and resolution for one fixed encounter.
[Combat helper contract](combat/README.md) ·
[Cases](combat/basic-strengths-cases.json) ·
[Original observations](combat/smacx-gog-2.0-basic-strengths.json)

The live Scout Patrol encounter adds 12 checkpoints and 42 measured
viewport rectangles. The Gaian Scout spots a staged Hive Scout at (20, 68),
opens a 12-to-7 quote, and cancels before closing the incoming call.
Proceeding the second time produces a promotion and the original First
Planetary Battle notice. The Hive Scout's row disappears by the milestone.
The observer retains native positions and state for all seven factions,
their bases and surviving units. Other combatants, seeds, and animations
remain open.
[Scout encounter contract](ui/live-scout-combat.md) ·
[Original observations](ui/observations/smacx-gog-2.0-live-scout-combat.json)

The Transcend opening adds one repeat-2 scenario with three checkpoints across
all seven factions. The original starts an additional Colony Pod per faction.
All twelve opponent units move on the first round. Production differs from
the Citizen run, alongside changes to starting locations and mineral stocks.
[Difficulty contract](state_trace/ai-difficulty-opening-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-difficulty-opening.json)

The Workshop upgrade adds one repeat-2 scenario and 23 checkpoints. A built
Laser Infantry is offered a 40-credit upgrade to the eligible Laser Squad.
Cancel preserves the unit and energy. Confirm spends 40 credits, upgrades the
same unit in place, changes the base project, and removes the old active design.
[Upgrade contract](ui/design-workshop-upgrade.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-upgrade.json)

The first two-human Hotseat round adds one repeat-2 scenario with eleven
checkpoints. The original rejects a duplicate faction, accepts Gaia and the
Hive, and hands off Gaia → Hive in MY2101 and Hive → Gaia in MY2102.
All seven factions, bases and units are observed at each in-world checkpoint.
[Hotseat contract](state_trace/hotseat-first-round-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-hotseat-first-round.json)

## Spatial evidence

Locations retain their coordinate space. World tile coordinates use the
original staggered grid. Screen rectangles use the original viewport's
top-left pixel origin and exclusive right and bottom edges. Each recording
states how it measured a location and which element families it covers.

The multiplayer setup location trace repeats the original setup case at
ten checkpoints and records 79 element locations. It measures the two modal
frames, their control fills, and observed glyphs for titles, prompts, and
sliding options. Every visible selectable row has its own location plus its
highlight state. Native hitboxes and backdrop geometry remain open.
[Multiplayer location contract](ui/multiplayer-locations.md) ·
[Original spatial observations](ui/observations/smacx-gog-2.0-multiplayer-locations.json)

The native world location census records one repeat-2 original scenario at
three checkpoints. It maps every one of the 1,600 original 44-byte tile
records to staggered x/y and a relative byte offset. The seven factions, seven
bases and seven units are linked to their observed tiles and owners.
Independent native base and vehicle flags agree at every entity location.
All six opponents move on the next normal turn, and 23 tile rows change.
Viewport geometry and object kinds beyond this native census remain open.
[Native world locations contract](state_trace/world-locations.md) ·
[Cases](state_trace/cases/world-locations.json) ·
[Original observations](state_trace/observations/smacx-gog-2.0-world-locations.json)

The Design Workshop geometry trace checks the native window and thirteen
controls at three open checkpoints. Seven action-button rectangles match
independently measured painted rectangles. Six card borders extend three
pixels beyond their native content rectangles. Closed checkpoints contain
no active Workshop controls. The recorder preserves native local, translated
client, and independently painted rectangles.
[Workshop geometry contract](ui/design-workshop-geometry.md) ·
[Original spatial observations](ui/observations/smacx-gog-2.0-design-workshop-geometry.json)

The Workshop upgrade quote location trace measures sixteen painted elements
at three checkpoints, including the shell, inset outline, panels, text,
options, selected fill, and confirmation button. Down moves the highlight
from Cancel to Confirm while the other measured bounds stay fixed.
[Upgrade quote location contract](ui/workshop-upgrade-quote-locations.md) ·
[Original spatial observations](ui/observations/smacx-gog-2.0-workshop-upgrade-quote-locations.json)

The painted world anchor trace links the first Gaian base name and selected
Scout highlight to their native entity IDs and tiles at two checkpoints in
two independent original runs. When the Scout moves east from (19, 67) to
(21, 67), its painted left edge moves 96 pixels, matching the observed
horizontal tile pitch. The painted base label and native camera remain
fixed. The capture includes all seven players, seven bases and seven units.
Other map actors and full sprite bounds remain open.
[Painted world anchor contract](state_trace/rendered-world-anchors.md) ·
[Original spatial observations](state_trace/observations/smacx-gog-2.0-rendered-world-anchors.json)

The map zoom location trace adds four checkpoints in two independent runs.
Z and two presses of X yield native zoom factors 0, 2, 0 and −2 while all
observed world state for the seven players stays fixed. The recorder measures
the base-name glyphs and Scout highlight in the same viewport at each zoom.
The first X restores both painted rectangles and the original camera fields.
[Map zoom location contract](state_trace/map-zoom-locations.md) ·
[Original spatial observations](state_trace/observations/smacx-gog-2.0-map-zoom-locations.json)

The fixed-zoom camera pan adds three checkpoints in two independent runs.
Right-edge scrolling moves the camera target from (19, 67) to (23, 67)
while every sampled world field for the seven factions stays fixed. Both
painted anchors move 192 viewport pixels to the left. C restores the
native camera and both measured rectangles.
[Camera pan contract](state_trace/map-pan-locations.md) ·
[Original spatial observations](state_trace/observations/smacx-gog-2.0-map-pan-locations.json)

The empty-tile picking trace maps two actual viewport click positions to
native targets. Click (624, 312) centers on (21, 67) and moves the base
label 96 pixels left. Click (576, 289) centers on (20, 66) and moves the
label 48 pixels left and 24 pixels down. Backspace leaves the camera in
place and C restores its first-city location. All sampled entities stay
fixed through seven checkpoints in each of two independent runs.
[Map picking contract](state_trace/map-pick-locations.md) ·
[Original spatial observations](state_trace/observations/smacx-gog-2.0-map-pick-locations.json)

The first-city HUD location trace measures 74 painted bounds across two
checkpoints in two independent runs. It includes unit and tile cards,
central panes, menu and communications buttons, turn control, minimap,
world display buttons, and campaign fields. Hold clears the active native
unit selection while the painted Scout card stays in place and gains
visible Hold text and two H flag glyphs.
[Map HUD location contract](ui/map-hud-locations.md) ·
[Original spatial observations](ui/observations/smacx-gog-2.0-map-hud-locations.json)

The Audio/Visual Preferences trace adds six checkpoints in two independent
runs. It measures 14 visible buttons, 8 checkbox rows, and 4 volume sliders
with separate native and painted bounds. Whole Unit Blinks changes when
clicked, then restores when the panel is reopened after Cancel. The Main
volume control loses painted rows during that sequence while its logical
bounds and slider value stay fixed.
[Audio/Visual Preferences contract](ui/audio-visual-locations.md) ·
[Original spatial observations](ui/observations/smacx-gog-2.0-audio-visual-locations.json)

The native Preferences tree trace reads every registered child of the
original Preferences root at five checkpoints in two independent runs.
The 35 entries include seven checkbox lists and eight nested scroll arrows.
The observer records registry indices, verified parent links, local and
viewport bounds, and inherited visibility. Escape hides the subtree while
retaining its registrations. Each open checkpoint independently matches
14 measured button rectangles to the translated native bounds. Paint
order and occlusion remain open.
[Preferences native widget tree contract](ui/preferences-widget-tree.md) ·
[Original observations](ui/observations/smacx-gog-2.0-preferences-widget-tree.json)

The Base Operations location trace covers four checkpoints and 21 painted
rectangles per open report. These include the panes, tabs, footer buttons,
production row, city and project labels, and two icons. A row click changes
the original selection code from −1 to 1024 and brightens the row outline
at fixed bounds. Escape closes the report. The observed world state for all
seven factions agrees before and after the report in both original runs.
[Base Operations location contract](state_trace/base-operations-locations.md) ·
[Original spatial observations](state_trace/observations/smacx-gog-2.0-base-operations-locations.json)

The Save and Load location trace measures 90 painted element rectangles
across five checkpoints in two independent original runs. It includes the
file selector shell, visible file rows and selection, filename field,
buttons, and the load summary portrait and text. The filename caret is
excluded from the stationary glyph and highlight bounds.
[Save and Load location contract](ui/save-load-locations.md) ·
[Original spatial observations](ui/observations/smacx-gog-2.0-save-load-locations.json)

The classic `terran.exe` menu trace adds a separate executable baseline
with five repeat-2 checkpoints. All seven main menu buttons and five map
choices have painted plate and glyph rectangles. Down moves selection to
Quick Start at stable geometry. Enter opens the map-type menu after Up
returns selection to Start Game. Escape restores the original menu.
[Classic menu location contract](ui/classic-menu-locations.md) ·
[Original spatial observations](ui/observations/smac-gog-classic-menu-locations.json)


A separate classic random-map setup trace follows Start Game to planet size
and difficulty. Eight checkpoints measure 48 button plates and 48 glyphs.
All six sizes and six difficulties have fixed locations as Large and
Specialist receive focus, then Standard and Citizen regain it. The trace
ends before difficulty acceptance.
[Classic random-map setup contract](ui/classic-random-map-setup-locations.md) ·
[Original observations](ui/observations/smac-gog-classic-random-map-setup-locations.json)


The classic Game Rules trace records the setup route and the custom panel
in two original runs. It measures all 18 checkbox rows, the list frame,
heading and three footer controls. A pointer click clears No Unity Survey
at its measured position. Cancel followed by reopen restores it. A second
click clears it, and Standard Rules restores the stock choices in place.
[Classic custom rules contract](ui/classic-custom-rules-locations.md) ·
[Original observations](ui/observations/smac-gog-classic-custom-rules-locations.json)


The classic faction and name trace records ten checkpoints across two
original runs, including five checkpoints independently matched to the
setup route. It measures all seven rows, the separate portrait and
glyph areas, the name field and footer. Moving focus to the Hive
changes profile height by three pixels at the same origin. Opening the
Gaian identity editor highlights Deirdre, and Escape restores the roster.
[Classic faction and identity contract](ui/classic-faction-identity-locations.md) ·
[Original observations](ui/observations/smac-gog-classic-faction-identity-locations.json)

The original stock Alien Crossfire faction picker records five physical
setup clicks and two native focus states. The heading, four footer
labels and all seven native faction names have measured glyph bounds in
both. The original name positions hold as native selection moves from
the Cybernetic Consciousness to the Nautilus Pirates.
[Crossfire stock faction contract](ui/crossfire-stock-faction-geometry.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-stock-faction-geometry.json)


The classic landing trace adds four action checkpoints after seven
independently matched setup checkpoints, all across two original runs.
It measures Planetfall, the automatically opened first-base name prompt,
the guided tour offer, and the initial Scout HUD. Accepting Gaia's Landing
and clicking the measured Close button returns to the map in MY2101.
The unseeded world and landing animation remain outside its geometry.
[Classic landing contract](ui/classic-landing-locations.md) ·
[Original observations](ui/observations/smac-gog-classic-landing-locations.json)


The seeded original Alien Crossfire landing trace verifies five frame
locations with lossless viewport sampling and matching installed pixels
in two fresh runs. It records each absolute frame origin, asset rectangle,
and the envelope of verified opaque pixels. The original first-base name
prompt occurs after all samples. The final native city remains at (19,67)
with all seven factions accounted for. Full timing and compositing remain
open.
[Seeded pod location contract](ui/seeded-pod-landing-locations.md) ·
[Original observations](ui/observations/smacx-gog-2.0-seeded-pod-landing-locations.json)

The nested Weapon picker location trace measures 92 painted element
rectangles and 75 glyph bounds across five checkpoints. It covers ten
visible roster cells, fourteen preset buttons, and twenty picker cells,
including the clipped last row. Roster and preset bounds remain stable when
the picker opens and closes.
[Nested Workshop location contract](ui/design-workshop-nested-locations.md) ·
[Original spatial observations](ui/observations/smacx-gog-2.0-design-workshop-nested-locations.json)

The Workshop disk persistence trace adds 23 matching checkpoints in two
original runs. The player creates a Laser Squad, saves, retires the
prototype, and holds the Scout. Accepting the filename for reload restores
the saved native world and the committed design while the Load summary
is still open. The design returns to the same native slot with the same
components, material quotes, and painted roster location. Other design
classes, naming edits and fresh-process loading remain open.
[Workshop persistence contract](ui/design-workshop-persistence.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-persistence.json)

The native Workshop tree trace records the window and all nine registered
children at five checkpoints in each of two independent runs. It measures
local and viewport bounds and retains two hidden button slots by ordinal.
The translated native rectangles of seven visible action buttons agree
with independent painted bounds each time the Workshop opens. Closing
hides the subtree while retaining its registrations and locations.
[Workshop native widget tree contract](ui/design-workshop-widget-tree.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-widget-tree.json)

The Chassis and Armor picker trace adds 13 checkpoints and 132 measured
rectangles in two independent runs. It covers the shared painted frame,
all nine exposed Chassis cells, fourteen Armor cells, labeled initial
options, and stable Armor silhouettes. Hover moves the brighter outline
while the draft stays on the first option. Escape and reopen restore
selection paint and geometry with all committed designs unchanged.
[Chassis and Armor picker contract](ui/design-workshop-component-locations.md) ·
[Original spatial observations](ui/observations/smacx-gog-2.0-design-workshop-component-locations.json)

The Workshop Reactor and Special Ability trace adds 18 checkpoints and
86 measured elements in two original runs. The Reactor picker exposes
four cells. Selecting its second unlabelled cell closes the picker with
Fission Plant still installed. The first ability chooser contains one
selected row. Opening the second slot instead shows the Neural Grafting
warning. Both confirm and dismiss paths are recorded without changing the
committed design or the observed world.
[Reactor and Special Ability contract](ui/design-workshop-special-locations.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-special-locations.json)

A separate Workshop fixture adds the original Neural and Integ starting
tech tokens in a private Gaian source copy. The 18 repeat-verified
checkpoints measure 195 locations while selecting High Morale and
Non-Lethal Methods. The second list omits the first selection. Cancel and
Escape retain the draft. Apply commits both flags to Trained Infantry.
The actual reopened cards and 16-mineral quote agree with the earlier view.
[Neural Grafting Workshop contract](ui/design-workshop-neural-abilities.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-neural-abilities.json)

A separate Workshop Fusion fixture adds the original Fusion starting-tech
token. Two matching runs record 16 checkpoints and 155 measured elements.
The same Scout Infantry draft shows an 8-mineral quote with Fission and a
24-mineral quote with Fusion. Hover and Escape preserve Fission. A real
Fusion selection changes the native reactor to ID 2. Apply commits it to
slot 64, and the reopened design reproduces its card and quote.
[Fusion Reactor contract](ui/design-workshop-fusion-reactor.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-fusion-reactor.json)

The Fusion production trace follows the committed Scout Infantry design
through 16 repeat-verified checkpoints and 98 painted measurements. The
original base switches the project from Formers to slot 64 with its
natural nine minerals. The separately declared stock fixture changes 9
to 23 after Hold. One real Turn Complete produces runtime unit 7 at its
native home tile (19, 67), leaves slot 64 selected and resets the stock.
The map shows both the build notice and Fusion multiplier.
[Fusion production contract](ui/design-workshop-fusion-production.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-fusion-production.json)

The Laboratory Summary location trace records five checkpoints and 129
painted rectangles in two original runs. It measures the research card,
linked technology buttons, schedule, progress meters and lower panels.
Switching Technology to Bases replaces the visible list row at stable
control locations. Switching back restores the original view. The
rendered lab accumulation agrees with the native faction counter.
[Laboratory Summary location contract](ui/laboratory-locations.md) ·
[Original observations](ui/observations/smacx-gog-2.0-laboratory-locations.json)

The first-city map GUI registry trace records the entire observed native
subtree across seven checkpoints in two independent runs. Its ten direct
children include Preferences, Workshop and Base Operations. There are 81
registered nodes before the report, 92 when it opens and 90 after Escape.
The record preserves each node's parent, location and current registry
order. Workshop changes native slot as it opens and closes. Separate paint
measurement validates known Preferences and Workshop buttons. Clipping,
paint order and unregistered elements remain open.
[Map widget tree contract](ui/map-widget-tree.md) ·
[Original observations](ui/observations/smacx-gog-2.0-map-widget-tree.json)

The independent lower HUD root has 97 registered entries across three
checkpoints in two original runs. It retains 92 direct children throughout.
World Map and Detail Map stay registered with the same native viewport
bounds. Selecting either view changes which one is visible and its
registry position. Measurements from the rendered screen agree with six
native button rectangles and give separate bounds for the World Map frame.
The observed world, active Scout and modal state stay fixed.
[Lower HUD widget tree contract](ui/lower-hud-widget-tree.md) ·
[Original observations](ui/observations/smacx-gog-2.0-lower-hud-widget-tree.json)

The first-city gameplay menu trace covers all nine visible category
menus at 13 checkpoints in two original runs. It measures 211 visible
child slots, including 170 labeled rows and 41 separators, with 134
separate right-side glyph rectangles. It records Menu reveal, category
switching, child dismissal and Menu-button dismissal while the observed
all-player state stays fixed. Command activation and other contexts
remain separate scenarios.
[Gameplay menu location contract](ui/ingame-menu-locations.md) ·
[Original observations](ui/observations/smacx-gog-2.0-ingame-menu-locations.json)

The first-city and citizen chooser trace adds six checkpoints in two
original runs. It measures 51 painted city elements, including governor
controls, resource panes, eight queue rows and the citizen portrait, and
15 painted chooser elements. Up moves focus from Doctor to Worker at the
same row locations. Cancel restores the observed city and preserves the
native specialist, project and world state.
[First-city location contract](ui/first-city-locations.md) ·
[Original observations](ui/observations/smacx-gog-2.0-first-city-locations.json)

The Social Engineering widget trace records five repeat-verified
checkpoints across the map and lower HUD registries. The open modal has
18 direct children, and six allocation arrows plus three locks belong
to the lower HUD. All 27 native control rectangles agree with independent
paint measurements. Police State preview changes the draft and registry
selection. Cancel unregisters the allocation arrows, hides the retained
locks and restores Frontier on reopening. The observed faction and world
state stay fixed.
[Social Engineering widget contract](ui/social-engineering-widget-tree.md) ·
[Original observations](ui/observations/smacx-gog-2.0-social-engineering-widget-tree.json)

The original Datalinks trace records seven checkpoints across two runs.
It measures all 16 category controls, list highlights and scrollbar
positions, two technology diagrams, and the text-line locations in Zone
of Control. History Back restores Adaptive Doctrine, then restores the
initial Zone of Control body in the Basic Concepts category with the
selected list row and scroll thumb moved. The observed world stays fixed.
[Datalinks location contract](ui/datalinks-locations.md) ·
[Original observations](ui/observations/smacx-gog-2.0-datalinks-locations.json)

The Hive diplomacy location trace repeats all nine negotiation checkpoints
and checks the live faction, relationship and world state against the earlier
independent record. It measures the Commlink, portrait popup, all 15 visible
choice rows and HUD controls. Down changes the native list selection and the
painted treaty highlight while global focus stays on Profile. The refusal
leaves the original bilateral Truce.
[Hive diplomacy location contract](ui/hive-diplomacy-locations.md) ·
[Original observations](ui/observations/smacx-gog-2.0-hive-diplomacy-locations.json)

The lower-map picking trace records eight checkpoints in two original
runs. A World Map click at (895, 650) centers the native camera on
(19, 35). The same point in Detail Map leaves the camera fixed. A second
World Map point produces target (25, 65) and shifts the painted base
label and white frame. C restores the camera after each World Map click.
The city and the other observed world entities retain their native tiles.
[Lower map picking contract](state_trace/minimap-pick-locations.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-minimap-pick-locations.json)

The original Choose Production trace records 11 checkpoints in two
runs. Each open view measures 51 locations, including five option cards,
15 blank slots and four footer buttons. The painted focus agrees with
the native selected item after keyboard and pointer inputs. Tab and
Page Down preserve the single visible page. Cancel restores the city
layout, Formers project and empty queue. All observed world and prototype
fields stay fixed.
[Choose Production location contract](ui/choose-production-locations.md) ·
[Original observations](ui/observations/smacx-gog-2.0-choose-production-locations.json)

The paired Hive acceptance trace records ten checkpoints in two original
runs. Its six shared checkpoints also match the independent refusal trace.
Accepting the Treaty opens the acknowledgment, Commerce notice and further
business choices. Both directed Treaty bits persist on return to the map.
The Gaian last-spoke field for the Hive changes from −1 to 1. All other
observed relationship and world fields stay fixed. Painted choice,
portrait, notice and focus locations are recorded.
[Hive treaty acceptance contract](ui/hive-treaty-acceptance.md) ·
[Original observations](ui/observations/smacx-gog-2.0-hive-treaty-acceptance.json)

The Energy Banks trace follows one actual turn in seven checkpoints
across two original runs. It measures 46 painted elements in each open
report, including the budget panes, five Summary rows, lower reports,
and the navigation controls. Gaian reserves increase from 11 to 12 at
the same glyph location, agreeing with the independently read native
counter. The trace retains all seven native balances and world states.
[Energy Banks location contract](ui/energy-banks-locations.md) ·
[Original observations](ui/observations/smacx-gog-2.0-energy-banks-locations.json)


The first-city Hurry trace records ten checkpoints and 78 painted locations
in two original runs. The full price is 32 credits against the Gaian stock
of 11. Opening the quote and canceling leaves the observed state fixed.
Entering and confirming a partial payment of 10 leaves one credit, adds two
minerals to Formers, and changes its displayed estimate from seven turns to
five. All rival balances stay fixed.
[First-city Hurry contract](ui/first-city-hurry.md) ·
[Original observations](ui/observations/smacx-gog-2.0-first-city-hurry.json)


Two Council traces use declared Gaian contact fixtures and record four
checkpoints each. Hive-only contact opens the all-active-players notice.
Full contact opens the Governor agenda and seven-seat ballot. Both cases
record painted and native prompt locations. Opening the ballot establishes
30 directed contacts among the six rival factions and preserves the other
observed relationship and world fields. The trace ends before a vote.
[Planetary Council location contract](ui/planetary-council-locations.md) ·
[Original observations](ui/observations/smacx-gog-2.0-planetary-council-locations.json)




The first-contact trace records seven original checkpoints and 19 guarded
native events in two runs. One ordinary Gaian Scout move reveals the
staged hidden Hive Scout and opens the Channel 10 choice. Both native
contact words remain clear until the player closes the channel. The
original establishes bilateral contact and Truce, and Commlink then
lists Yang. Both status writes, all seven factions and the visible
prompt and list positions are recorded.
[First-contact contract](state_trace/first-contact.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-first-contact.json)


The companion active first-contact trace follows the actual incoming
call through a technology exchange in eight repeat-verified checkpoints.
The Gaians gain Doctrine: Loyalty and the Hive gains Centauri Ecology.
The original records both ownership and relationship changes, then
opens a map-exchange proposal with the session still active. Painted
portrait, choice and acknowledgment locations agree in both runs.
[Active first-contact contract](state_trace/first-contact-active-channel.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-first-contact-active-channel.json)


The paired original map-exchange replies read all 1,600 native map
visibility masks. Accepting grants each participant 21 newly visible
tiles and shares starting-base visibility and reported population.
Declining preserves every mask and base report. Both routes lead to
the actual Treaty of Friendship offer with independently measured
controls and focus. The other five factions preserve their map state.
[Map exchange contract](state_trace/first-contact-map-exchange.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-first-contact-map-exchange.json)


The original Probe Team infiltration trace records eight checkpoints
and four hardware events. A declared starting Probe and position input
allow an ordinary step to open six original mission choices. Choosing
Infiltrate Datalinks sets the directed Gaian flag and opens the Hive
intelligence report. Closing it produces the mission-success and team-loss
notice. The infiltration persists after the team is removed, with all
seven treasury balances preserved.
[Probe infiltration contract](state_trace/probe-infiltration.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-probe-infiltration.json)


The companion Probe Drain Energy Reserves trace matches the original
infiltration setup and records five branch checkpoints. Choosing the
fourth mission moves five credits from Hive to Gaians. The trace measures
the result and loss notices and verifies actual debit, credit and removal
order. Both directed status words stay clear and all five uninvolved
faction balances remain fixed.
[Probe energy drain contract](state_trace/probe-drain-energy.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-probe-drain-energy.json)

The Governor election trace re-observes the full-contact Council opening
and adds four vote and result checkpoints in two original runs. It
measures Abstain and all seven leaders, both selection states, the
result seat layout and acknowledgment. The Gaians cast one vote for
Deirdre. All six rival factions vote for themselves, and Lal wins with
two votes. The map returns with Commlink open and the native tally
retained. The other observed world and relationship fields stay fixed.
[Governor vote contract](ui/planetary-governor-vote.md) ·
[Original observations](ui/observations/smacx-gog-2.0-planetary-governor-vote.json)


A separate full-price Hurry trace uses a declared 100-credit starting
bonus. It records nine original checkpoints, including the three
rendered choices and the native credit and mineral changes. Paying 32
credits funds Formers with 16 minerals and changes its estimate from
seven turns to zero. A second click on the same Hurry rectangle has no
observed effect. The project remains active when the map returns.
[Full-price Hurry contract](ui/first-city-hurry-full.md) ·
[Original observations](ui/observations/smacx-gog-2.0-first-city-hurry-full.json)

The first-city Production Queue trace records twelve checkpoints in two
original runs. It measures all eight visible queue rows and six native and
painted footer controls. Insert adds Scout Patrol, then Colony Pod. Delete
removes Scout Patrol and shifts Colony Pod to the first row. The accepted
waiting queue persists on the map while Formers and its stock stay fixed.
The blue queue focus and white option-card focus remain separately observable.
[Production Queue location contract](ui/production-queue-locations.md) ·
[Original observations](ui/observations/smacx-gog-2.0-production-queue-locations.json)


The coastal Workshop trace records 20 checkpoints and 260 measured
locations in two original runs. A declared native coast and two additional
starting technologies expose Foil. Hover and Escape preserve the infantry
choice, and clicking an unlabelled cell beside Foil keeps that design on
Foil. Applying Troop Transport and Synthmetal creates a new design slot.
Reselecting it retains chassis, armor, reactor, a 32-mineral quote, and two
cargo spaces. The following separate trace covers production and launch.
[Coastal Foil Workshop contract](ui/design-workshop-coastal-foil.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-coastal-foil.json)



The companion naval production trace records 17 checkpoints and 145
measured locations across two original runs. Choosing Transport in the
coastal city's picker binds project 68. A declared near-full mineral
fixture allows an actual MY2102 build at its home base. One movement
input launches the selected ship onto Ocean Shelf at (21,67), spends
one move, and removes it from the city's garrison while keeping its
home assignment. Paint records the ship, flag, city and cargo readout.
[Naval production and launch contract](ui/design-workshop-naval-launch.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-naval-launch.json)


A separate transport cargo trace follows real boarding and disembarkation
through ten checkpoints in two original runs. The Scout boards at Gaia's
Landing and travels east with the transport while spending no movement.
Unload activates the Scout, and a west step lands it and reselects the
ship. The cargo display moves 0/2 → 1/2 → 0/2. Native order, tile and
occupancy records and both Action rows agree.
[Transport cargo contract](ui/design-workshop-transport-cargo.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-transport-cargo.json)

The Needlejet Workshop trace adds 20 checkpoints and 234 measured
locations across two original runs. The declared DocAir and Integ
bonuses expose the aircraft and the three observed ability rows.
Hovering over Needlejet then escaping keeps Infantry. Selecting
Needlejet, applying High Morale, and committing adds a new Trained
Gun Needlejet row. Reselecting the design restores its displayed quote
and preview. The following separate trace covers initial flight and the fuel readout.
[Needlejet Workshop contract](ui/design-workshop-needlejet.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-needlejet.json)


The companion Needlejet flight trace records 20 checkpoints and 150
measured locations in two original runs. A declared near-complete
mineral stock lets the original produce the Workshop design and show
the first-air-unit milestone. Flying east and returning home leaves
the selected aircraft at its birth tile while the visible fuel drops
20 → 19 → 18 and the movement readout drops 10 → 9 → 8. The other
observed world fields stay fixed during the flight. End-of-turn refueling appears below.
[Needlejet flight contract](ui/design-workshop-needlejet-flight.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-needlejet-flight.json)


The first-city tooltip trace records five original checkpoints across
Hurry and Change in two runs. Pointer hover opens each measured white
shell, and moving away restores the original paint. Hurry's tooltip
covers the bottom 12 pixels of the visible Change button. The native
world, project, credits and modal state stay fixed through both hovers.
[First-city tooltip contract](ui/first-city-tooltips.md) ·
[Original observations](ui/observations/smacx-gog-2.0-first-city-tooltips.json)


The paired Needlejet confirmation trace measures nine checkpoints across
home and away original runs. At home, the original advances to MY2103
and restores full fuel. One tile away, the observed world retains MY2102
and the selected aircraft shows yellow 10/20 fuel. Both outcomes restore
movement. The native aircraft stays at the respective tile with the
same home. The trace records the original prompt and focus, then stops
at the measured result of the first away confirmation.
[Needlejet end-turn contract](ui/design-workshop-needlejet-refuel.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-needlejet-refuel.json)


The Main audio trace records seven original checkpoints and PCM from an
isolated virtual monitor in two runs. Main Off changes all four toggles
to Off, disconnects original playback and produces silent frames before
OK. The applied Off state survives reopening the panel. Main On reconnects
playback and restores signal before OK. Native and painted toggle bounds
and the unchanged observed world are captured alongside the sample result.
[Main audio output contract](ui/original-main-audio.md) ·
[Original observations](ui/observations/smacx-gog-2.0-original-main-audio.json)


The first-city native tree follows five checkpoints in two runs. It records
14 registered entries before the production picker, 20 while open, and
19 after Cancel. The picker stays registered but hidden afterward, and
its child buttons become effectively hidden. Twelve city controls and
four picker controls have independent native and painted rectangles.
[First-city widget tree contract](ui/base-window-widget-tree.md) ·
[Original observations](ui/observations/smacx-gog-2.0-base-window-widget-tree.json)


The original Workshop Obsolete trace records 24 checkpoints and 223
measurements for a built Laser Squad that remains the current city
project. Marking the design keeps the native row, unit and project,
while removing its production offer and clearing picker focus.
Cancel preserves the marked state. Reopening Workshop in this fixture
restores the design, and a separate explicit toggle also restores it.
[Workshop Obsolete contract](ui/design-workshop-obsolete.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-obsolete.json)


The original first-city Governor trace records ten checkpoints and the
seven control rectangles. Explore selects Colony Pod, Discover and
Build select Formers, and Conquer selects Scout Patrol in this route.
The native city setting and painted highlight agree. Turning Governor
off clears the highlight and retains the selected project. All observed
minerals, waiting queue and other world fields stay fixed.
[Governor modes contract](ui/first-city-governor-modes.md) ·
[Original observations](ui/observations/smacx-gog-2.0-first-city-governor-modes.json)

The original Probe Team Procure Research Data trace records six checkpoints
and three acknowledgment controls. Extraction increments the Hive's theft
counter for Gaia. Acknowledging the report gives Gaia Doctrine: Loyalty
and preserves Hive ownership. Acknowledging acquisition removes the Probe
Team and sets the target base's `0x40` flag. All seven treasuries and the
directed relationship status fields stay fixed. The case covers one
successful extraction and resulting team loss.
[Research data contract](state_trace/probe-research-data.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-probe-research-data.json)

The original Workshop retirement trace records nine checkpoints including the
Chief Engineer warning, its two choices and the resulting first-city display.
Dismissing the warning preserves the built Laser Squad and its active project.
Confirming disbands the squad, reclaims design slot 64 and switches its active
project to Stockpile Energy. The waiting queue was empty throughout this case.
[Built retirement contract](ui/design-workshop-built-retirement.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-built-retirement.json)

An original University AI facility trace records six all-player checkpoints
and 26 native events. University Base chooses Recycling Tanks with one
mineral stored and accumulates to 13. It switches to Formers and retains
those 13 minerals. The Recycling Tanks facility bit remains clear, and
the University treasury is stable at each of the four observed queue
changes. Four checkpoints match the independent rival Pod route.
[AI facility production contract](state_trace/ai-facility-production-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-facility-production.json)

The original Datalinks diagram trace records ten checkpoints and measures
all 16 category controls, list rows, card links, connectors, scrollbar
arrows and highlights in the exercised article view. Adaptive Doctrine's
links open Advanced Military Algorithms and Polymorphic Software. Back
restores Adaptive Doctrine from both links. The Polymorphic Software link
scrolls to its entry and retains a highlighted branch. Manual scrolling
leaves the current article and history fixed.
[Datalinks cross-reference contract](ui/datalinks-crossrefs.md) ·
[Original observations](ui/observations/smacx-gog-2.0-datalinks-crossrefs.json)

The original Workshop retirement with a populated queue records 21 checkpoints.
Confirming removes the built and waiting Laser Squads, moves the active project
to Stockpile Energy and preserves the two waiting projects in order. A direct
click reopens the city in the same year and verifies both original rows. The
trace covers all 20 queue cells, all six footer controls and the focused row.
[Queued retirement contract](ui/design-workshop-queued-retirement.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-queued-retirement.json)

Two original resignation routes record 12 checkpoints. Declining from the
original default returns to the primary menu on the map. Confirming opens a
Gaian score of 2 at MY2101 and closing that report opens the Planetary Archives
with a 0% rating. The trace locates the menu, confirmation, score and Archives
controls and measures the native modal flag. The guarded world is stable.
[Resignation and score contract](ui/resign-locations.md) ·
[Original observations](ui/observations/smacx-gog-2.0-resign-locations.json)

A separate University AI facility trace follows an ordinary original turn
from a declared near-complete Recycling Tanks project. It records five
all-player checkpoints and nine native events. University Base at `(12,8)`
adds three minerals to the staged 35, spends 36, installs Recycling Tanks and
selects Colony Pod with two minerals remaining. Nutrient, mineral and energy
intake each increase by one. The natural opening and staged mineral write
are measured separately.
[AI facility completion contract](state_trace/ai-facility-completion-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-facility-completion.json)

The original Probe Team targeted sabotage trace locates ten checkpoints
including the target picker, fortified HQ warning and loss report. Selecting
Scout Patrol production at Hive headquarters exposes a 0% chance and a -50%
modifier. Proceeding produces a compromised team report. Acknowledging it
removes the Probe Team. The Hive's two mineral fields remain at five, and its
project and facilities stay fixed. Successful sabotage and the other replies
remain open.
[Targeted sabotage contract](state_trace/probe-sabotage.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-probe-sabotage.json)

The original Social Engineering allocation trace records 13 checkpoints
and measures all six arrows, three locks, bars, captions and 18 policy and
footer controls. The Labs lock holds Labs at 50% while Psych draws from
Economy. Reset and Cancel restore native rates and preserve the lock. One
Psych click immediately after Reset reaches 20% in both repeats. OK keeps the
40/10/50 split on reopening. All six opponents' rates stay fixed.
[Energy allocation contract](ui/social-energy-allocation.md) ·
[Original observations](ui/observations/smacx-gog-2.0-social-energy-allocation.json)

The original dual-ability Needlejet trace records 31 checkpoints and measures
both Special Ability selectors, design card geometry and the original file
selectors. Air Superiority and High Morale create Trained Gun Tactical with
a 32-mineral quote. Removing High Morale creates a separate 24-mineral Gun
Tactical. Loading the earlier save removes the second design and restores the
original pair of abilities and reselected controls.
[Dual-ability Needlejet contract](ui/design-workshop-needlejet-dual-ability.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-needlejet-dual-ability.json)

The original Highest Score and Replay case repeats the affirmative resignation
prefix independently and adds 17 checkpoints. It measures six score category
and seven faction tooltips, all five ranked cells and the score panes. The
six other faction filters clear their boards. Gaians restores the populated
board. Replay 2100 has two matching painted samples. Close returns to the
main menu and clears the observed world counts.
[Highest Score and Replay contract](ui/highest-score.md) ·
[Original observations](ui/observations/smacx-gog-2.0-highest-score.json)

The original Map and Base Grid trace locates their two menu rows and records
seven checkpoints. It records every changed pixel as horizontal spans in the
observed map area, outside the declared Scout blink region. The regular grid
changes 1,820 pixels, including 477 red when Base Grid is also on. Base Grid
alone changes 473 red pixels. Turning both off restores the baseline. The
native camera and all-player world stay fixed.
[Grid locations contract](ui/map-grid-locations.md) ·
[Original observations](ui/observations/smacx-gog-2.0-map-grid-locations.json)

The original Pirates coastal trace has six all-player checkpoints and 50
native events. A Sea Escape Pod founds a second sea base at `(37,75)`. The
starting Unity Gunship makes four recorded shelf-water moves. The original
Pirates AI naturally selects Transport Foil. A separate declared mineral
increase enables an early build at `(2,76)`. The new Foil spends movement and
changes orders while remaining at its home base. The affected water route is
outside Gaian visibility. A longer natural run diverged and is recorded as
limited evidence in the contract.
[Pirates naval contract](state_trace/ai-pirate-naval-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-pirate-naval.json)

The original Base Locator trace measures all six controls and 13 checkpoints.
Sort: Size adds the one city's population to the selected row. Zoom returns
from `(29,57)` to Gaia's Landing at `(19,67)` and opens its city window. OK
recenters and stays on the map. Cancel leaves the camera panned away. The
trace measures original minimap bounds, city labels and the native city
registry and controls reached by Zoom.
[Base Locator contract](ui/base-locator-locations.md) ·
[Original observations](ui/observations/smacx-gog-2.0-base-locator-locations.json)

Two original individual Upgrade Unit routes record 14 checkpoints and
191 measured viewport elements. The 40-credit upgrade offers a single
acknowledgment at 14 credits. At 114 credits, declining preserves the unit.
Confirming through Ctrl+U costs 40, upgrades the same unit in place, spends
its remaining movement and paints Already Moved. The original queued project
and both unit designs remain available.
[Individual upgrade contract](ui/design-workshop-individual-upgrade.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-individual-upgrade.json)

The original Landmarks trace has 22 checkpoints. An active-unit map click
pans the camera while keeping the command cursor on the Scout tile. View
Map lets the same click move the cursor to `(21,67)`. Naming that landmark,
declining erasure, and confirming erasure all have original painted and
native evidence. Loading restores the native marker at the Load Summary
and its original label position after OK. All 1,600 tile records and the
all-player world stay fixed.
[Landmark locations contract](ui/landmark-locations.md) ·
[Original observations](ui/observations/smacx-gog-2.0-landmark-locations.json)

The original Peacekeeper AI Road and Solar Collector trace records seven
all-player checkpoints and 34 native events. A declared starting Former
moves to `(15,59)` and selects and completes a Road. It then selects Solar
Collector and progresses through work values 2, 4 and 6 before completion.
The original clears both completed orders and preserves the Farm and Road.
The tile stays outside Gaian visibility throughout this route.
[AI infrastructure contract](state_trace/ai-rival-infrastructure-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-rival-infrastructure.json)

The separate classic original Workshop trace records ten checkpoints
and 914 viewport measurements. It covers first-use Tour and Continue,
the 10 roster cells, 14 presets, three original choices across 20 Weapon
picker cells, draft changes, Cancel, reopen and Done. Selecting Colony
Module shows a Colony Pod at 30 minerals. Cancel and reopening restore
Scout Infantry at 10. The trace observes paint in the classic binary.
[Classic Workshop contract](ui/classic-workshop-locations.md) ·
[Original observations](ui/observations/smac-gog-classic-workshop-locations.json)

The separate classic first-city trace independently matches the original
landing prefix and adds six checkpoints. It measures the city Tour message
and pointer, the city controls, all eight queue rows and all 20 production
picker cells. The five classic options include Formers and Stockpile Energy.
Clicking Stockpile Energy changes focus and Cancel preserves the displayed
Formers project. City OK restores the original map HUD.
[Classic city production contract](ui/classic-city-production-locations.md) ·
[Original observations](ui/observations/smac-gog-classic-city-production-locations.json)

The original Hive AI Mine trace records 11 all-player checkpoints and 50
native events. A declared starting Former moves to `(2,2)`, where the
original adds a Road before selecting Mine. Native work rises from 2 to 14
before Mine completion at MY2111. The original clears the order and work
and preserves the Farm and Road. The Mine's rendered bounds are unobserved.
[AI Mine contract](state_trace/ai-rival-mine-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-rival-mine.json)

The separate classic Social Engineering trace records 28 checkpoints.
It locates the first-use guide, policy and modifier grid, ratings, faction
icons and every allocation control in the observed views. Reset and Cancel
restore the starting rates and retain the Labs lock. OK keeps edited values.
An actual original save and load restores the 50/10/40 split after the
player separately commits 50/0/50. The classic evidence is painted and
verified through the game's save interface.
[Classic allocation contract](ui/classic-social-locations.md) ·
[Original observations](ui/observations/smac-gog-classic-social-locations.json)

The separate classic first-turn trace adds six checkpoints after the
independently repeated landing. Turn Complete shows the Operations Director
warning, with Cancel selected. Accepting that default keeps MY2101. Choosing
Yes and pressing OK advances the original displayed year to MY2102. Both
choices, the warning frame and the painted campaign and Scout readouts
have measured coordinates.
[Classic first-turn contract](ui/classic-first-turn-warning.md) ·
[Original observations](ui/observations/smac-gog-classic-first-turn-warning.json)

The classic Workshop stock Apply trace records 14 checkpoints and
measures the production picker, Workshop and resulting city views. Apply
matches the 30-mineral Colony Pod draft to the original `* Colony` design.
Done returns to the picker with Formers focused. Choosing Colony Pod and
pressing OK changes the city project. Reopening and canceling preserve it.
[Classic stock Apply contract](ui/classic-workshop-stock-apply.md) ·
[Original observations](ui/observations/smac-gog-classic-workshop-stock-apply.json)

The original Pirates Sea Former trace records five all-player checkpoints
and 33 native events. On the declared coastal map, the source-granted Sea
Former sails from `(2,76)` to `(2,78)`. The original selects Kelp Farm and
works through values 2, 4 and 6 before completion. The Kelp Farm bit is the
only change to the observed tile items. The tile stays outside Gaian visibility.
[Pirates Kelp Farm contract](state_trace/ai-pirate-kelp-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-pirate-kelp.json)

The classic Warning and Map Preferences trace records 13 checkpoints and
locates all 17 warning choices across two pages plus eight Map Preferences
choices. Cancel preserves the Gaia's Landing label. OK hides it, and a
second OK restores the label to its original position in each run. The
absolute label height varies across generated maps, so the published label
rectangle uses its initial glyph origin. The other viewport bounds are exact.
[Classic Map Preferences contract](ui/classic-map-preferences.md) ·
[Original observations](ui/observations/smac-gog-classic-map-preferences.json)

The classic Energy Banks and Laboratory reports trace adds nine checkpoints
at MY2101. It measures both reports, their footer navigation, the Technology
and Bases tabs, and the Centauri Ecology and Centauri Empathy links in both
directions. Each run verifies its own visible reserves, yields and research
forecast through navigation. The native classic state remains unobserved.
[Classic HQ reports contract](ui/classic-hq-reports.md) ·
[Original observations](ui/observations/smac-gog-classic-hq-reports.json)

The original Pirates founding trace adds 38 native events and independently
repeats the first two all-player naval checkpoints. A Sea Escape Pod travels
through `(1,75)`, wraps to `(39,75)`, and reaches `(37,75)`. The original appends
Port Svensgaard before consuming its Pod. It immediately compacts the existing
Unity Gunship into the vacated slot. The exposed movement is measured in
native world coordinates. The route is outside Gaian visibility.
[Pirates sea founding contract](state_trace/ai-pirate-sea-founding-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-pirate-sea-founding.json)

The original classic Laser Squad design trace records 18 checkpoints and
measures the cards, picker, draft and original city availability. On a
declared Applied Physics input, Apply creates a 20-mineral Laser Squad.
The original retains `1. Laser` on reopen and offers Laser Squad in city
production while Colony Pod stays active. Estimated build times vary
with generated terrain. Their vertical glyph locations are recorded.
[Classic Laser Squad contract](ui/classic-workshop-laser.md) ·
[Original observations](ui/observations/smac-gog-classic-workshop-laser.json)

The classic Preferences and Gamma trace has ten checkpoints. It locates
all visible Basic, Advanced, Automation and Audio/Visual options, with
four audio toggles and each slider's arrows, thumb and track. The original
Gamma right arrow moves the preview from 1.000000 to 1.010000 and changes
five sampled grayscale values. Cancel restores the original preview and
returning to the map restores the captured HUD.
[Classic Gamma contract](ui/classic-preferences-gamma.md) ·
[Original observations](ui/observations/smac-gog-classic-preferences-gamma.json)

The classic Tutorial Messages trace has two repeated routes and 20
checkpoints. Cancel after unchecking Tutorial Messages preserves the first
City Tour and Workshop Tour overlays. OK keeps the option unchecked.
First access then opens the same measured City and Workshop windows reached
by dismissing the original guides. The trace records the checkbox and
both guide locations, as well as the restored MY2101 map HUD.
[Classic Tutorial Messages contract](ui/classic-tutorial-preference.md) ·
[Original observations](ui/observations/smac-gog-classic-tutorial-preference.json)

The stock original Morgan Free Market trace records 13 native events and
four all-player checkpoints. Original Morgan Industries at `(37,53)`
acquires Industrial Economics. Morgan queues Free Market, pays 24 credits
and keeps Simple current through that turn. The next owner upkeep activates
Free Market and clears the payment ledger. Original selection scoring is
outside the observed fields.
[Morgan Free Market contract](state_trace/ai-morgan-free-market-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-morgan-free-market.json)

The classic Base Operations report adds 13 checkpoints and measures its
five tabs, seven Governor controls and eight Best Bases rows. Select All
highlights the city row. Clicking that row separately draws the Base Locator
outline. A double-click opens Gaia's Landing through its original Tour.
Leaving the city restores its selected report state at MY2101.
[Classic Base Operations contract](ui/classic-base-operations.md) ·
[Original observations](ui/observations/smac-gog-classic-base-operations.json)

The classic Base Locator preference trace has 16 checkpoints. It pans
from the measured initial capital label, opens Gaia's Landing through
Locate Base and restores the original label position on city exit. The
same visible outcome occurs after confirming and reopening the original
`Zoom-to-base doesn't recenter map` checkbox. Both measured routes use
the same within-run minimap target. Other Zoom entry points remain open.
[Classic Locator preference contract](ui/classic-base-locator-preference.md) ·
[Original observations](ui/observations/smac-gog-classic-base-locator-preference.json)

The classic original Laser Squad production trace records 17 checkpoints
through actual first prototype completion at MY2103. From starts with two
displayed net minerals, two ordinary turns build the new 2-1-1 unit. The
trace measures the production picker, milestone, gallery, build notice, first
unit guide and selectable unit. Workshop then reports Prototype Complete,
one active and one in production.
[Classic Laser production contract](ui/classic-workshop-laser-production.md) ·
[Original observations](ui/observations/smac-gog-classic-workshop-laser-production.json)

Two original AI maintenance cases record ten all-player checkpoints and
54 native events. A declared Recreation Commons at the Hive retains its
fee quote during the first round and debits one credit at the following
upkeep. The stock control keeps that credit. The faction-granted Hive
Perimeter Defense and University Network Node charge zero in this route.
[AI maintenance contract](state_trace/ai-facility-maintenance-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-facility-maintenance.json)

The classic Military Command Nexus trace records 12 checkpoints and
measures all five filters. Land shows Scout Patrol, Naval and Air show
empty rows, Non-Combat shows Formers, and All restores both. Select All
highlights the two rows. Cancel Orders on the ready Scout leaves its
state fixed. Closing restores the observed Scout HUD at MY2101.
[Classic Military Nexus contract](ui/classic-military-nexus.md) ·
[Original observations](ui/observations/smac-gog-classic-military-nexus.json)

The classic built Laser Squad retirement trace records 11 checkpoints.
The original Chief Engineer warning says one unit will be disbanded.
Dismissing it preserves the active unit and project. Confirming clears the
unit and design, frees Slot #1, switches to Stockpile Energy and removes
Laser Squad from production choices. The measured treasury and eight
empty queue rows stay fixed at MY2103.
[Classic Laser retirement contract](ui/classic-workshop-laser-retire.md) ·
[Original observations](ui/observations/smac-gog-classic-workshop-laser-retire.json)

Two original Hive psi encounters record six all-player checkpoints and
30 native events. The declared starting worlds differ in the Scout's
damage. The original evaluates the same `(2,6)` tile with matching
strength values. At damage 6, the Hive Mind Worms return to base. At
damage 9, they attack, remove the Scout and survive. The trace keeps all
56 directed relationship slots.
[Hive psi encounter contract](state_trace/ai-hive-psi-attack-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-psi-attack.json)

The damage-9 original battle presentation adds six event-aligned location
checkpoints for all seven factions. The camera reaches `(2,6)` by the Scout
removal event. At that frame both faction portraits, unit cards and the
painted DESTROYED notice are visible. Both painted card outlines agree with
translated native rectangles. The battle HUD stays through the University
turn entry and clears by MY2102. Individual strikes, scoring and combat audio
remain open.
[Hive psi presentation contract](state_trace/ai-hive-psi-presentation-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-psi-presentation.json)

The classic Secret Project and Satellite Survey trace records 20 checkpoints.
Selecting The Weather Paradigm in the original city adds an Under Construction
row. Selecting it exposes the description and original locator marker.
Satellite Summary shows its unmet prerequisite. Orbital Attack opens a globe
and two empty target panes. Returning preserves the project and clears the
selected row. Completion and orbital attacks remain open.
[Classic project and orbital reports contract](ui/classic-project-orbital-reports.md) ·
[Original observations](ui/observations/smac-gog-classic-project-orbital-reports.json)

The classic Workshop Obsolete trace follows a completed Laser Squad through
19 checkpoints. Marking the design hides it from production choices and
preserves the built unit and active project. Reopening Workshop restores the
normal roster entry. Applying a marked design retains the obsolete status,
and toggling it again restores the focused picker entry. The trace measures
roster cards, buttons, visible preview text, the selected unit HUD and all
20 cells in each measured picker.
[Classic Workshop Obsolete contract](ui/classic-workshop-laser-obsolete.md) ·
[Original observations](ui/observations/smac-gog-classic-workshop-laser-obsolete.json)

The classic capital right-click trace records 16 checkpoints, including the
option change, all 21 simple rows and all 24 detailed rows, Zoom to Base,
and the restored simple menu. The menu rows use relative bounds because the
initial capital label height varies. The individual runs retain the original
absolute pointer and menu positions.
[Classic capital context-menu contract](ui/classic-context-menu-locations.md) ·
[Original observations](ui/observations/smac-gog-classic-context-menu-locations.json)

Two classic gameplay menu cases record 15 checkpoints. The detailed sweep
measures nine catalogs of commands, labels, separators and shortcuts. A
second case reaches the original Simple Menus announcement and measures its
controls. The simplified catalogs and command effects have separate gaps.
[Classic gameplay menu contract](ui/classic-menu-modes.md) ·
[Original observations](ui/observations/smac-gog-classic-menu-modes.json)

The classic Scenario Editor trace records 28 checkpoints. It follows both
warning replies, enabled and disabled menu rows, 25 tool cells, six brush
swatches, ten brush choices and the two topology notices. Radius 3 persists
through a canceled switch to Cross. The original reports separate Flat and
Round notices while the painted editor status continues to read Round.
Native topology, paint/undo and map file round trips remain open.
[Classic Scenario Editor contract](ui/classic-scenario-editor.md) ·
[Original observations](ui/observations/smac-gog-classic-scenario-editor.json)

The classic Hotseat trace records 25 new checkpoints after reproducing the
classic main menu. It measures the full transport chooser, two local players,
the duplicate-faction warning, two real Hold orders, and the covered handoff
screens for Gaians MY2101, Hive MY2101 and Gaians MY2102. The black map,
password entry field and two handoff controls are measured. Online play remains open.
[Classic Hotseat first-round contract](ui/classic-hotseat-first-round.md) ·
[Original observations](ui/observations/smac-gog-classic-hotseat-first-round.json)

The protected classic Hotseat save/resume route adds 27 checkpoints after the
matched opening. Save and Exit writes a private original save and terminates
the original process. A fresh load restores Deirdre's covered MY2102 screen.
Wrong input leaves the cover up and reselects the masked field. Correct input
reveals Gaia. Both Scouts retain their Hold orders after the reload. The
cover, selectors and HUD geometry are measured.
[Classic Hotseat save/resume contract](ui/classic-hotseat-save-resume.md) ·
[Original observations](ui/observations/smac-gog-classic-hotseat-save-resume.json)

Two classic individual upgrade cases record 27 checkpoints. The 30-credit
Scout-to-Laser quote offers only acknowledgment when underfunded. With the
declared starting reserve grant, declining preserves the Scout and treasury.
Confirming spends exactly 30, creates a second Laser Squad, and opens the
original upgrade guide. The same city project and empty waiting queue persist.
The Workshop displays two active units and one in production.
[Classic individual upgrade contract](ui/classic-workshop-individual-upgrade.md) ·
[Original observations](ui/observations/smac-gog-classic-workshop-individual-upgrade.json)

The original Hive capture trace records seven all-player checkpoints and 16
native events through MY2103. University Base changes owner at `(12,8)` and
its population drops from two to one. The Headquarters disappears and the
Network Node remains. Hive credits rise by 20 during the transfer. The
Security Chief notice and all four respawned University units are observed
before the capture returns. Defended capture and the credit breakdown remain open.
[Hive capture and University restart contract](state_trace/ai-base-capture-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-base-capture.json)

The paired Do or Die capture adds seven all-player checkpoints and 14 native
events. The original Custom Rules control changes one rule. The Hive still
captures the same base and receives the same credits during transfer. The
University gets no replacement units or turns and remains inactive at MY2103.
The Security Chief's changed two-line message is measured against its fixed
caption, illustration and OK button.
[Original Do or Die capture contract](state_trace/ai-base-capture-elimination-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-base-capture-elimination.json)

The classic Scenario Editor value trace records 35 checkpoints and every
faction selection and treasury summary rectangle. The Gaians keep their
startup reserve after Cancel, gain the declared value 42 after OK, and
retain it while the Hive is independently set to 31. The other five
readbacks stay fixed. Mission year stays 2101 after Cancel and reads 2117
in the HUD and reopened editor after OK.
[Classic Scenario Editor numeric contract](ui/classic-scenario-values.md) ·
[Original observations](ui/observations/smac-gog-classic-scenario-values.json)

The classic bulk Workshop upgrade records 30 checkpoints. A normal build
and original Hurry create a second Scout Patrol. The Workshop quote scales
from 30 for one Scout to 60 for two. Declining preserves the two units, and
confirming charges exactly 60. The stack shows three Laser Squads. The city
shows a new Laser Squad project with an empty waiting queue, and the reopened
Workshop independently displays three active and zero in production.
[Classic bulk upgrade contract](ui/classic-workshop-bulk-upgrade.md) ·
[Original observations](ui/observations/smac-gog-classic-workshop-bulk-upgrade.json)

The classic map file trace records 23 checkpoints. It measures the Windows
Save Map dialog and classic in-game Load Map selector. Cancel leaves both
private file state and the selected Scout unchanged. Saving produces a
private original map. Loading clears the unit and occupant paints at
MY2101. The original resave differs as a complete file and preserves the
first four bytes of each of the 3,200 recorded tile records.
[Classic map file contract](ui/classic-map-file.md) ·
[Original observations](ui/observations/smac-gog-classic-map-file.json)

The paired original ecology trace records 13 all-player checkpoints and
20 native events. Both cases share the same revealed tile. A declared
high-damage input to the original MY2102 ecology step grows fungus on one
of 1,600 cells at `(20,62)`. The zero-damage control grows none. The original
Book of Planet cover and story, Operations Director warning, map banner and
Xenofungus tile label have measured locations. Natural damage calculation
and audio remain open.
[Original ecology bloom contract](state_trace/ecology-bloom-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ecology-bloom.json)

Two original outbreak cases record 18 all-player checkpoints and 24 native
events. Both produce fungus at the same tile under the shared high-damage
input. The declared clean-minerals setting 5 yields no wildlife, while 6
creates a neutral Fungal Tower and then Mind Worms at `(20,62)`. The trace
measures the shared warning, both interlude paths and final Xenofungus label.
Neutral sprites and general thresholds remain open.
[Original ecology outbreak contract](state_trace/ecology-outbreak-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ecology-outbreak.json)

The original neutral-turn follow-up records three new settled checkpoints
and 36 native events after the matched outbreak. The Mind Worms move through
`(20,62)`, `(21,61)` and `(22,60)`, spending three movement thirds per turn.
The Fungal Tower stays on the bloom tile. The trace separates native planning
from position writes and measures the year, selection and Xenofungus HUD.
Other destinations, combat and audio remain open.
[Original neutral-turn contract](state_trace/ecology-neutral-turn-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ecology-neutral-turn.json)

The classic Scenario Editor movie selector records 19 checkpoints and all
33 original titles across four scrolled views. It measures row and focus
locations, scroll controls, OK and Cancel. Cancel returns to the editor map
and reopening restores the initial highlight. Two installed movie selections
reached a Wine error window. Video playback, frames, skip and audio remain open.
[Classic movie selector contract](ui/classic-movie-selector.md) ·
[Original observations](ui/observations/smac-gog-classic-movie-selector.json)

The original Workshop research trace records 47 checkpoints with both
unit-design automation settings enabled. Applied Physics makes Laser
available and changes the uncommitted draft. The roster gains no design
until Doctrine: Mobility completes. Recon Rover and Scout Rover then appear
in the original roster and production picker, and Unity Mining Laser is
marked obsolete. Declining the proposal keeps both rovers available while
the city's Formers project and empty waiting queue persist.
[Original research and Auto Design contract](ui/design-workshop-research-auto-design.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-research-auto-design.json)

The paired Auto Design off route adds 42 checkpoints. The committed setting
survives reopening and Auto-prune stays enabled. Both research completions
and component availability agree with the enabled route. After Doctrine:
Mobility, the original goes directly to the research chooser. Neither rover
appears, and Unity Mining Laser retains its original status. Cancel discards
the uncommitted Laser Squad draft and preserves Formers and the waiting queue.
[Original Auto Design off contract](ui/design-workshop-research-auto-design-off.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-research-auto-design-off.json)

The classic faction diplomacy editor records 36 checkpoints. It measures
all seven actor choices, each observed partner row, 13 relationship boxes
and the Commlink. Setting Commlink and Treaty for the Gaians toward the
Hive also marks the reverse view and shows Treaty beside Yang. Clear from
the Hive view removes both marks and the status. The University remains
separate throughout the measured edit.
[Classic faction diplomacy contract](ui/classic-scenario-diplomacy.md) ·
[Original observations](ui/observations/smac-gog-classic-scenario-diplomacy.json)

The original Workshop Exit trace records 21 checkpoints from matching
Laser Squad drafts. Cancel leaves the roster and city options unchanged.
Done commits the unprototyped design in slot 64 and adds a three-turn
production offer. Opening and canceling that offer preserves Colony Pod,
13 stored minerals and the empty queue. The committed card is visible again
when Workshop reopens.
[Original Workshop Done and Cancel contract](ui/design-workshop-done-cancel.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-done-cancel.json)

The classic editor rockiness route records 37 checkpoints and two actual
original exports of a loaded flat map. Place at Cursor changes the picked
tile to Rolling & Arid and its exported rockiness field is the sole changed
one of 3,200. The measured Undo and Redo actions leave that tile's readback
at Rolling. Remove at Cursor restores Flat & Arid and the sampled fields
of all tiles. Both reads use the same tile and displayed elevation per run.
[Classic rockiness contract](ui/classic-map-rockiness.md) ·
[Original observations](ui/observations/smac-gog-classic-map-rockiness.json)

The classic Faction Personality and Strategy route records 33 checkpoints.
Both original choosers expose seven factions. The trace measures all 11
Personality and 13 Strategy controls. For the Hive, Explore and Lots of
Terraformers follow distinct Cancel, OK, reopen and restore actions.
The repeated readback verifies same-session persistence. Save durability
and effects on AI decisions remain open.
[Classic faction personality and strategy contract](ui/classic-faction-personality-strategy.md) ·
[Original observations](ui/observations/smac-gog-classic-faction-personality-strategy.json)

The original affirmative Auto Design proposal adds ten checkpoints after
the matched research and prompt. Yes opens Workshop on committed Recon
Rover. The first Cancel presents committed Scout Rover and the second
opens the pending research goals. Both centered previews quote 16. The
city retains both two-turn offers and its Formers project after the route.
[Original affirmative proposal contract](ui/design-workshop-auto-design-proposal-yes.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-auto-design-proposal-yes.json)

The classic Scenario Victory route records 38 checkpoints and measures all
13 original conditions and seven parameter fields. Separate Cancel, OK and
restore paths verify the selected flags. The victory objective count follows
9,999, canceled 123, committed 234 and restored 9,999. Reopening each dialog
verifies the visible state and the original campaign stays at MY2101.
Actual victory evaluation remains open.
[Classic scenario victory contract](ui/classic-scenario-victory.md) ·
[Original observations](ui/observations/smac-gog-classic-scenario-victory.json)

The live original auto-designed Recon Rover build adds 17 checkpoints.
Gaia's Landing chooses the already prototyped slot 64, then spends two
ordinary turns with mineral stock 14, 15 and 0. The original unit is born
at its home base `(19,67)` with two moves. Both Rover production options
and the empty waiting queue persist. The same turn's Doctrine: Flexibility
and three automatic naval proposals also have measured original locations.
[Original auto-designed Recon Rover build contract](ui/design-workshop-auto-recon-production.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-auto-recon-production.json)

Two original Eco Damage computation cases record eight all-player
checkpoints and 28 native events. With the same declared worked terrain
and mineral context, Centauri Preserve lowers the final intermediate
pressure from 39 to 20. Both branches return and display zero Eco Damage.
The original city readout and 21 worked-radius locations are measured.
Other facility effects and later accumulation remain open.
[Original Eco Damage computation contract](state_trace/ecology-compute-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ecology-compute.json)

The positive Eco Damage follow-up records eight all-player checkpoints and
14 native events. The original Scenario Editor grants Advanced Subatomic
Theory and the original ranking value reaches four. In the same worked-city
context the next normal turn computes and displays damage one, and the ecology
accumulator grows from zero to one. The trace measures the original technology
grant, breakthrough and red Eco Damage readout. The observed run has no bloom.
[Original positive Eco Damage contract](state_trace/ecology-positive-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ecology-positive.json)

The classic Edit Technology route records 45 checkpoints. The original
Player chooser and scroll controls expose 23 technology rows and visible
status. Granting Applied Physics shows the original breakthrough, adds
Laser to the Workshop picker and changes the draft to Laser Squad.
Revocation restores the original status, Scout Infantry draft and stock
weapon choices. Both changes survive reopening in the same session.
[Classic technology editor contract](ui/classic-scenario-technology.md) ·
[Original observations](ui/observations/smac-gog-classic-scenario-technology.json)

The paired original Auto-prune off route adds 45 checkpoints while leaving
Auto Design enabled. The setting survives reopening. Both Rover designs
and the original proposal still appear after Doctrine: Mobility. Unity
Mining Laser retains its previous status for the Gaians, which is the sole
prototype-table difference. Both Rover offers, Formers and the empty queue
agree with the enabled baseline.
[Original Auto-prune off contract](ui/design-workshop-research-auto-prune-off.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-research-auto-prune-off.json)

The classic scenario file route records 47 checkpoints. The original Save
selector writes a private version-86 scenario after a separate Cancel leaves
it absent. Canceling Load preserves the reset live values. Confirming the
original Load restores the technology-objective flag and count 234, while
MY2101 and the Scout remain visible. Map and Information keep their toolbar
locations and the Terrain side control disappears after Load.
[Classic scenario file contract](ui/classic-scenario-file.md) ·
[Original observations](ui/observations/smac-gog-classic-scenario-file.json)

The classic Create Unit route records 24 checkpoints, 16 design rows,
eight faction choices including Aliens and seven morale choices. The
original Cancel preserves the stack. Confirming adds and selects Formers
at Gaia's Landing with one move and No Orders. Clicking the two unit
cards changes selection while the measured tile stays fixed.
[Classic Create Unit contract](ui/classic-scenario-create-unit.md) ·
[Original observations](ui/observations/smac-gog-classic-scenario-create-unit.json)

The original Workshop hover route records 48 checkpoints across 40 sampled
pointer targets. It measures seven action tips, the shared preset advice,
replacement during direct pointer movement and clearing on leave and close.
A scoped original audio read records a signal on Cancel hover entry and
silence before entry and after leaving with Music and Voice disabled.
[Original Workshop tooltips contract](ui/design-workshop-tooltips.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-tooltips.json)

The classic Special Scenario Rules case records 29 checkpoints and all 15
rule rows. The original Cancel discards the draft and OK persists the paired
restrictions on reopening. In normal map mode, the HQ menu omits Social
Engineering and the city production chooser offers four projects without
Colony Pod. All 20 cells, Formers focus, original Cancel and the return to
map are measured.
[Classic special scenario rules contract](ui/classic-scenario-rules.md) ·
[Original observations](ui/observations/smac-gog-classic-scenario-rules.json)

Two original sea-level cases record nine all-player checkpoints and seven
native events. A declared schedule progresses to the original trigger. Sea
level changes from zero to one and exactly three of 1,600 native tile records
switch to Ocean Shelf. The selected lowland's readback changes from Elev: 10m
and Endangered to Depth: 37m. The original Chief Planetologist alert and OK
are measured. The working-city readback changes assignment without growth.
[Original sea-level turn contract](state_trace/sea-level-turn-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-sea-level-turn.json)

The classic Edit Unit case records 38 checkpoints. It measures seven flags,
six main controls, three data fields, eight owner and two home choices, and
seven morale choices. Cancel discards the Objective, Moves Expended and
Hardened drafts. Confirming Hardened changes the original Scout readout and
extends both green flag bounds. Restoring Very Green restores those bounds
while the same stack and tile stay selected.
[Classic Edit Unit contract](ui/classic-scenario-edit-unit.md) ·
[Original observations](ui/observations/smac-gog-classic-scenario-edit-unit.json)

The original Workshop chassis eligibility trace records 28 checkpoints.
Infantry offers Non-Lethal Methods for Cost 1 and the Needlejet picker has
three other rows. Switching the same Infantry draft to Needlejet clears the
native ability flag. Returning to Infantry exposes the offer again. The
original Apply commits Police Infantry after the legal selection, and the
card persists on reopening.
[Original chassis eligibility contract](ui/design-workshop-police-chassis-eligibility.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-police-chassis-eligibility.json)

Two original falling-sea cases record nine all-player checkpoints and seven
native events. At the declared original trigger, sea level drops from zero
to minus one and three declared shelf tiles emerge. The selected tile changes
from Ocean Shelf at 38m depth and Endangered to Flat & Arid at 10m elevation.
The Chief Planetologist alert, OK and resulting tile readout are measured.
The city records its original labor and nutrient changes after emergence.
[Original falling-sea contract](state_trace/sea-level-fall-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-sea-level-fall.json)

The classic Vehicle Data case adds nine checkpoints after the seven already
captured on the Moves Expended edit path. Confirming a value of two changes
the original Scout's HUD to zero and one-third moves. The original Data panel
reads the saved value back as two. Restoring zero returns the HUD to one move
on the same tile, with the other two Data fields and the stack preserved.
[Original Moves Expended contract](ui/classic-scenario-edit-moves.md) ·
[Original observations](ui/observations/smac-gog-classic-scenario-edit-moves.json)

The Workshop ability-slot case records 28 checkpoints. Each picker omits
the ability assigned in the other slot. Clearing or replacing one slot
preserves the other. The original Apply restores the High Morale then
Non-Lethal Methods display order for the reversed draft, while preserving
both native flags and the 16-mineral quote. Reopening confirms the order.
[Original ability-slot contract](ui/design-workshop-second-ability-eligibility.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-second-ability-eligibility.json)

The two flooded-city cases record ten all-player checkpoints and thirteen
native events. The sea rises around Gaia's Landing in both cases. A city
with no Pressure Dome drops from six citizens to three before the original
installs an emergency Dome. The city with a preinstalled Dome retains six.
Both cities and their resident Scout survive. The warning, submerged tile,
facility list and three or six citizen portraits have measured locations.
[Original flooded-city contract](state_trace/flooded-city-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-flooded-city.json)

The classic Scout Home case records 28 checkpoints through assignment,
support roster and restoration. Confirming Gaia's Landing in the original
Home dialog adds one Scout icon to Forces Supported. Opening that icon
shows the same Scout, its home, one move and No Orders. Restoring None
empties the roster and restores Independent on the map, with the same
stationed stack, selected tile and visible mineral strip.
[Original Scout home contract](ui/classic-scenario-edit-home.md) ·
[Original observations](ui/observations/smac-gog-classic-scenario-edit-home.json)

The original Workshop queued upgrade case records 30 checkpoints. The
confirmed 40-energy bulk upgrade converts the same fielded unit, its active
project and two matching waiting projects. An intervening Scout Patrol stays
in place. The Workshop immediately reports zero in production while the
city displays the three upgraded references. The city retains the queue
through its next turn and the original research-priority dialog.
[Original queued upgrade contract](ui/design-workshop-queued-upgrade.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-queued-upgrade.json)

The classic Damage Incurred case records 29 checkpoints on the same Scout.
The original stores five and paints yellow 50% with shortened unit and
stack bars. It also stores ten and eleven, painting red 100% with no
colored bar for either value. Confirming zero removes the damage line and
restores both green bars. The Scout remains selected with one move across
the same-turn edits.
[Original damage edit contract](ui/classic-scenario-edit-damage.md) ·
[Original observations](ui/observations/smac-gog-classic-scenario-edit-damage.json)

The paired occupied-shore cases record eleven all-player checkpoints and
ten native events. Below the original sea-rise threshold, the Scout, Farm
and Road remain. When the sea rises, the game clears the two improvements,
removes the Scout and clears its vehicle item bit before classifying the
tile as Ocean Shelf. The other six units and all seven bases and players
remain. The case measures the warning and both original tile readouts.
[Original flooded-shore contract](state_trace/flooded-shore-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-flooded-shore.json)

The classic stock Explore & Expand case records seventeen checkpoints.
It measures the four title Scenario choices, load cancellation, ten stock
folders, both filename paint phases, the original briefing and the playable
map. The keyboard and HQ show the same four victory, four sudden-death and
one achieved objectives. Keyboard dismissal returns straight to the map.
The HQ route restores the root gameplay menu before Menu returns to the map.
[Original stock Scenario contract](ui/classic-stock-scenario.md) ·
[Original observations](ui/observations/smac-gog-classic-stock-scenario.json)

The original Workshop queued upgrade shortfall case records 23 checkpoints.
At 14 energy the original 40-energy upgrade opens an Operations Director
notice with one OK control. Down preserves the notice. Enter and pointer OK
both return to the selected design. The fielded unit, active project,
waiting queue, offers and treasury stay the same when the city reopens.
[Original queued upgrade shortfall contract](ui/design-workshop-queued-upgrade-shortfall.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-queued-upgrade-shortfall.json)

The classic owner transfer case records 32 checkpoints with a second Gaian
unit. Assigning the Scout to Hive repaints its map and city flags blue and
switches active selection to Formers. View mode makes the foreign Scout
available in the original unit picker. Restoring Gaian ownership returns its
green flag and Independent HUD. The support roster and visible minerals are
preserved throughout this Mission Year 2101 route.
[Original unit ownership contract](ui/classic-scenario-edit-owner.md) ·
[Original observations](ui/observations/smac-gog-classic-scenario-edit-owner.json)

The paired loaded-Transport sea-fall cases record eleven all-player
checkpoints and nine native events. The original removes the Transport
before the occupied shelf becomes land. The surviving Scout clears its
boarding order while its raw transport link still reads seven. The control
keeps both actors and the original Sentry/Board readout. A warning and the
two contrasting original tile and unit readouts have measured locations.
[Original cargo sea-fall contract](state_trace/cargo-sea-fall-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-cargo-sea-fall.json)

The stock Explore & Expand turn case adds fifteen checkpoints after its
independently verified launch. The unspent-moves warning defaults to
Cancel. Confirmed turns advance to Mission Years 2113 and 2114. Sparta
Command's Colony Pod completes on the second turn. Its original Resource
and Support panels show one citizen and two stationed units. The trace
measures the warning panels, camera shifts and city mineral grid.
[Original stock turn contract](ui/classic-stock-scenario-turn.md) ·
[Original observations](ui/observations/smac-gog-classic-stock-scenario-turn.json)

The original two-city Workshop upgrade case records 36 checkpoints. An
ordinary turn completes the second Laser Infantry in the editor-assisted
fixture. One 80-energy confirmation then upgrades both units and both
active projects, replacing three matching waiting orders in place. Both
reopened city queues preserve unrelated slots. The original Workshop
shows two active units and one in production immediately afterward.
[Original two-city upgrade contract](ui/design-workshop-two-base-upgrade.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-two-base-upgrade.json)

The classic Scout Objective case records thirty checkpoints. Setting the
victory target to two exposes the original objectives panel. Confirming
the Scout's Objective flag raises the achieved count from zero to one.
Clearing it restores zero. Restoring the target to 9999 also restores
the opening response to the review key. The route stays in MY2101.
[Original unit objective contract](ui/classic-scenario-unit-objective.md) ·
[Original observations](ui/observations/smac-gog-classic-scenario-unit-objective.json)

The paired post-fall cargo cases add four checkpoints beyond the matched
parent traces. The same west command leaves the control's loaded Scout
unchanged and moves the formerly boarded Scout onto Gaia's Landing in the
emerged case. It spends three movement thirds and retains raw link seven.
The camera stays in place and the mapped shore HUD loses the Scout labels.
[Original post-fall movement contract](state_trace/cargo-post-sea-fall-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-cargo-post-sea-fall.json)

The stock Colony Pod guide case adds eight checkpoints beyond the original
production route. Wait selects the Pod and opens the guide. Close reveals
the same original unit readout, and reselection opens the guide again.
Don't Show Again keeps it hidden on the next reselection. The viewport
trace measures both buttons, the three text lines and both ends of the
line that points to the Pod.
[Original Colony Pod guide contract](ui/classic-stock-pod-guide.md) ·
[Original observations](ui/observations/smac-gog-classic-stock-pod-guide.json)

The paired transport slot-reuse cases record ten new all-player checkpoints
and six native events after the verified fall and Scout movement. The
funded original production completes a replacement in the old slot seven.
The Scout still holds raw link seven and the replacement shows zero cargo.
The original Sentry/Board click changes the Scout order and the display
to one cargo. The ordinary-stock control produces no replacement.
[Original transport slot-reuse contract](state_trace/cargo-slot-reuse-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-cargo-slot-reuse.json)

The original two-city Workshop retire case records twelve checkpoints.
Confirming removes both fielded units and three matching waiting orders.
Both active projects become Stockpile Energy while credits, minerals and
unrelated orders stay the same. Gaia's Landing still paints its old
project on the map immediately afterward. Inspecting the two cities
refreshes the map so both captions show Stockpile Energy.
[Original two-city retirement contract](ui/design-workshop-two-base-retirement.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-two-base-retirement.json)

The two classic Lurker cases record 59 checkpoints. The original editor
accepts the displayed draft 2102, rereads 54 after OK and rereads 53 after
one ordinary turn, with its flag checked. The second case starts at one.
The next turn reaches zero and clears the flag. The original Scout stays
selected at the same tile with one move and No Orders in both branches.
[Original Lurker countdown contract](ui/classic-scenario-lurking.md) ·
[Original observations](ui/observations/smac-gog-classic-scenario-lurking.json)

The stock western Pod route adds five checkpoints. The original move from
`(22,26)` to `(20,26)` reveals a nutrient resource. The Rover becomes
active. Clicking the Pod recenters the map and opens the original resource
guide. After closing it, the selected Pod shows Already Moved and the
original Build Base action refuses the same-turn request. The case measures
the two map positions, art, guide and refusal in the same Mission Year.
[Original western Pod contract](ui/classic-stock-pod-west.md) ·
[Original observations](ui/observations/smac-gog-classic-stock-pod-west.json)

The paired original Hive capital cases add six all-player checkpoints and
twelve native events. Both begin with the same original units and bilateral
Commlink. With Vendetta added, the Hive retains Scout Patrol production and
holds its Scout at the capital. The Commlink branch selects and commits
Colony Pod and moves the Scout from `(1,3)` to `(3,3)`. The viewport and
native visibility checks retain the distinction between the visible Gaian
map and the original offscreen Hive decisions.
[Original Hive capital guard contract](state_trace/ai-hive-capital-guard-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-capital-guard.json)

The Workshop recreation case records fifteen checkpoints beyond the
two-city retirement. The original Apply restores Laser Infantry to its
former slot 66 with the same native recipe, stored cost and prototyped
flag. The displayed price remains sixteen minerals and both cities offer
the design again. Active projects, waiting orders, the treasury and
surviving units stay the same.
[Original design recreation contract](ui/design-workshop-retired-design-recreation.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-retired-design-recreation.json)

The classic base population case records twenty checkpoints. Increase Base
Population changes Gaia's Landing from one citizen to two. The city, map
and tile-stack badges agree with the two visible portraits and nutrient
consumption rises from two to four. Decrease reverses the change. The
Formers project and waiting queue persist. The trace retains the original
viewport rectangles and the map badge location relative to its city caption.
[Original base population contract](ui/classic-scenario-base-population.md) ·
[Original observations](ui/observations/smac-gog-classic-scenario-base-population.json)

The second Hive guard pair adds four all-player checkpoints and twenty
native events. Vendetta retains the Scout's order through the next turn
and its movement reset, with the Scout still at `(1,3)` and Scout Patrol
production showing seven minerals. With Commlink alone, the original
nests selection and commit inside the production call, switches back to
Scout Patrol, and moves the Scout from `(3,3)` to `(4,2)`.
[Original second Hive guard contract](state_trace/ai-hive-guard-second-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-guard-second.json)

The recreated-design production case adds sixteen checkpoints. The
original Hurry accepts 82 credits and raises the city store from one
mineral to sixteen. The next normal turn creates the original slot-66
Laser Infantry and starts Scout Patrol. The resulting production notice
and empty native waiting list are both recorded.
[Original recreated-design production contract](ui/design-workshop-recreated-design-production.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-recreated-design-production.json)

The classic mineral editor case adds thirty checkpoints. Cancel preserves
twelve accumulated minerals. Confirming nineteen changes the city grid
and the independent Base Operations report, which shows nineteen of twenty
and one turn remaining. Restoring twelve returns the original city and
report values in MY2101.
[Original base mineral contract](ui/classic-scenario-base-minerals.md) ·
[Original observations](ui/observations/smac-gog-classic-scenario-base-minerals.json)

The University research pair adds eight all-player checkpoints and 24
native events. Both routes start with Information Networks. The original
free-choice call grants Applied Physics or Biogenetics. The later ordinary
selector starts with two labs and chooses Planetary Networks or Applied
Physics while holdings stay the same. The outer contexts match the two
Hive traces. The cause of the University divergence remains unresolved.
[Original University research contract](state_trace/ai-university-research-variant-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-university-research-variant.json)

The classic Recycling Tanks case adds 25 checkpoints. Original Toggle
installs the facility from the editor's Not Available row and changes the
visible Facilities list immediately. Reopening the city refreshes its
Resource pane, with one additional nutrient, mineral and energy in both
observed runs. Removing the Tanks immediately clears the facility row.
Reopening again restores the original intake values.
[Original facility editor contract](ui/classic-scenario-base-facilities.md) ·
[Original observations](ui/observations/smac-gog-classic-scenario-base-facilities.json)

The original University completes Applied Physics in four additional normal
rounds. Eight all-player checkpoints and eleven native events record University
Base adding three labs to nine, crossing a threshold of ten, acquiring Applied
Physics, resetting the lab counter and choosing Social Psych within the same
original research call. The local Turn Complete control and year glyphs are
measured. The University is outside the player's view in these checkpoints.
[Original Applied Physics completion contract](state_trace/ai-university-physics-completion-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-university-physics-completion.json)

The Workshop Non-Lethal Methods case adds nineteen checkpoints at one paused
year. Gaia's Landing has two unmodified drones with a constant Police rating
of −1. A single Scout lowers the final count to one. Moving it out restores both
drones, and moving an original Workshop-designed Police Infantry into the city
removes both. Native actor positions and home IDs accompany the measured
Workshop controls, citizen portraits, Psych rows and worked-tile markers.
[Original city policing contract](ui/design-workshop-police-city-effect.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-police-city-effect.json)

The classic Dogpile scenario adds 21 original checkpoints after four matching
Hotseat opening states. The stock scenario restricts the faction chooser,
records both phases of the name caret, and lists Yang above Santiago after
Santiago is accepted first. The covered Hive handoff paints Mission Year 0.
Opening the turn reveals MY2251, the original Vendetta alert and Probe Team
guide. Both overlays, their controls and nine map captions have measured
viewport bounds. The trace ends during the first Hive turn.
[Original Hotseat Dogpile contract](ui/classic-hotseat-dogpile.md) ·
[Original observations](ui/observations/smac-gog-classic-hotseat-dogpile.json)

The classic sale case adds 35 checkpoints, including the verified Recycling
Tanks setup and the transition back to ordinary city controls. The default
Never Mind preserves reserves and output. The original confirmation adds 20
energy, immediately removes the facility and returns all three intake rows
to their pre-installation values. The new balance persists on the map and
after reopening the city. An observed same-turn Headquarters attempt shows
the one-facility-per-turn notice. Each treasury delta uses its own opening.
[Original facility sale contract](ui/classic-sell-facility.md) ·
[Original observations](ui/observations/smac-gog-classic-sell-facility.json)

The original University completes Social Psych and starts Planetary Networks
before the human phase in MY2112. The extension holds 17 all-player
checkpoints and 11 original research events. It also measures the Gaians'
separate Biogenetics report, research priorities, Monuments screens and
return to the campaign. The camera moves four map rows and the original city
caption moves upward 96 viewport pixels on return. Original entity visibility
and native tile positions remain available for all seven factions.
[Original Social Psych completion contract](state_trace/ai-university-social-completion-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-university-social-completion.json)

A fourteen-checkpoint Dogpile extension measures objective review,
the remaining-unit warning, Cancel, both covered handoffs and the Believer
call at MY2252. Objective review shows eleven controlled bases for the Hive
and zero for the Spartans. Cancel preserves the original first Hive map,
while confirming passes control. Three early captures show call channel
variation and an extra text line for channel 10. The recorder measures
the variable layout privately and verifies the stable invitation geometry.
[Original Dogpile round contract](ui/classic-hotseat-dogpile-round.md) ·
[Original observations](ui/observations/smac-gog-classic-hotseat-dogpile-round.json)

The classic city Governor case adds sixteen original checkpoints. Explore
selects Colony Pod, Discover keeps it, Build selects Formers and Conquer
selects Scout Patrol in the first city. Turning off the Governor preserves
the project. Base Operations independently shows Governor Off and zero
turns remaining. The trace measures all seven strip controls, project
captions, the original map badge and the independent report.
[Original city Governor contract](ui/classic-city-governor.md) ·
[Original observations](ui/observations/smac-gog-classic-city-governor.json)

The Hypnotic Trance pair adds 27 original checkpoints and 36 native
events. The Workshop authors Trance Scout Infantry in both routes. The
declared combat fixture selects the ordinary Scout or the actual Trance
design as defender. The Hive commits at attack 672 in both. Defense is
448 for the Scout and 672 for Trance. The Scout dies, while Trance survives
and shows an original Green promotion. The trace measures the Workshop,
promotion and milestone controls, and the settled map for both routes.
[Original Trance psi defense contract](state_trace/design-workshop-trance-psi.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-trance-psi.json)

The Hive reinforcement case adds two all-player checkpoints and nine
original native events. In the declared Vendetta opening, the Hive capital
builds Scout Patrol, appends the new unit at (1, 3) with the capital as its
home, and selects Colony Pod. The newly built Scout acts before the resident
Scout in the same original turn. Both finish at the capital with order 2
and three movement thirds spent. The original human turn controls and map
caption are measured, and entity locations retain native visibility.
[Original Hive reinforcement contract](state_trace/ai-hive-reinforcement-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-reinforcement.json)

The classic Dogpile native case adds two all-actor and map checkpoints.
Both human seats match every original position for 21 bases, 64 units and
2,048 tiles on a 64 by 64 map. The independent native map flags agree on
each occupied tile. After the original Believer turn, the native comparison
retains unchanged bases and human positions, with a difference in Believer
movement and roster across early runs. The complete varying world is
retained in each run's private evidence. The location index exposes the
actor fields and tile-row coordinate columns.
[Original Dogpile native location contract](ui/classic-hotseat-dogpile-world.md) ·
[Original observations](ui/observations/smac-gog-classic-hotseat-dogpile-world.json)

The Empath Song pair adds 28 original checkpoints and twelve native
events. In the declared player-initiated fight the original Workshop
design raises the displayed odds from 6 to 2 to 9 to 2. Actual psi
offense rises from 633 to 950 against the same 448 defense. Both units
win and reach Green. Their final damage is four for the Scout and six
for the Empath design. The original picker, odds, Proceed choice and
post-battle controls have measured locations.
[Original Empath Song contract](state_trace/design-workshop-empath-psi.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-empath-psi.json)

The paired classic Governor turn adds 72 checkpoints. Both Conquer
branches stage 11 minerals through the original editor, switch editing
off and build one Scout Patrol on the ordinary turn into MY2102. Leaving
Conquer active starts a Colony Pod. Turning automation off keeps Scout
Patrol next. The two original notices and the updated city inventory,
Support and Base Operations each have measured locations.
[Original Governor turn contract](ui/classic-city-governor-turn.md) ·
[Original observations](ui/observations/smac-gog-classic-city-governor-turn.json)

The original Hive Pact counteroffer pair adds 20 all-player
checkpoints with the same actual Treaty prefix. Yang rejects goodwill
and offers further business. The threat changes the displayed stance
to Ambivalent, raises Hive friction and patience, and ends the call.
Both routes return with exactly the same bilateral Treaty fields.
The original choices, focus, replies and Commlink have measured geometry.
[Original Pact counteroffer contract](state_trace/ai-hive-pact-counteroffer-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-pact-counteroffer.json)

The classic Advanced Governor Settings case adds 27 original
checkpoints and measures all 19 settings rows. Cancel preserves Formers
and keeps the multiple-priorities option clear. Confirming the same draft
persists the option and changes the original project to Colony Pod. Explore
and Discover can stay active together across city reopen. Removing the last
priority turns Governor off and keeps the Pod and stored setting.
[Original Advanced Governor contract](ui/classic-advanced-governor.md) ·
[Original observations](ui/observations/smac-gog-classic-advanced-governor.json)

The Deep Radar pair adds sixteen original checkpoints. The original
Workshop authors the Scout Infantry with Deep Radar, and both actors
move from (19, 67) to (20, 68). The plain branch stays at 21 known tiles.
Radar reaches 28 and each additional native tile changes from black fog
to arid terrain at its measured viewport position. The camera and the
other six factions' discovered tiles stay fixed.
[Original Deep Radar contract](state_trace/design-workshop-deep-radar.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-deep-radar.json)

Three seeded original Dogpile branches add three all-player
checkpoints at the next Hive turn. The two Classic RNG inputs are set
only at the verified Spartan confirmation. Each repeats the same prior
world and visible route. The Believer counts finish at 19, 20, and 22.
All runs leave the same bases and human unit positions. Seed 3 has two
new Unity Rovers at (30, 30) and (31, 29). Every native actor tile agrees
with the separate map flags. Intermediate Believer decisions remain open.
[Original seeded Dogpile contract](ui/classic-hotseat-dogpile-seeded.md) ·
[Original observations](ui/observations/smac-gog-classic-hotseat-dogpile-seeded.json)

The original Hive energy gift adds twelve all-player checkpoints.
After the verified original Treaty, the declared Gaian treasury fixture
offers 100, 50, 25 or zero. Selecting 25 leaves both treasuries fixed
until confirmation. The original confirmation changes Gaia/Hive
from 100/10 to 75/35, and Hive-to-Gaia friction decreases from 7 to 6.
The Treaty and new balances persist after the call. Both native focus
and visible option locations are measured.
[Original energy gift contract](state_trace/ai-hive-energy-gift-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-energy-gift.json)

The original classic Governor Colony Pod permission adds 25 checkpoints.
Cancel preserves the permission and original Formers stock. Confirming
the denied permission leaves Formers active until Explore is selected.
Explore chooses Scout Patrol with the permission off. Reallowing Colony
Pods and confirming immediately selects Colony Pod. The original City
screen preserves the Explore highlight and MY2101. The nineteen original
settings controls and independent city and report locations are measured.
[Original Pod eligibility contract](ui/classic-governor-pod-eligibility.md) ·
[Original observations](ui/observations/smac-gog-classic-governor-pod-eligibility.json)

The original Hive energy loan adds twelve all-player checkpoints. The
declared Hive treasury change enables an original 83-credit offer after
Treaty. Choosing Accept holds reserves until confirmation. Confirming
moves Gaia/Hive from 11/250 to 94/167 and raises Hive-to-Gaia patience
from zero to one. The original contract displays two credits per year
for 100 years. The two balances and Treaty persist on the map.
[Original energy loan contract](state_trace/ai-hive-energy-loan-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-energy-loan.json)

The original Clean Reactor pair adds 32 measured checkpoints with
the same two stock homed Scouts and a third ordinary or Clean unit.
The original editor places each, then is disabled. Mineral intake stays
one, support changes from one to zero, and the surplus changes from zero
to one. All three Forces Supported sprites stay at the same locations,
while the original paid-support mark disappears. Native and painted
resource fields agree.
[Original Clean Reactor contract](state_trace/design-workshop-clean-support.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-clean-support.json)

The original Dogpile Believer call adds six checkpoints from the seeded
native prefix. The third option opens Miriam's intelligence profile.
It measures nine technology and five base rows, policy and relationship
fields, 300 energy, and 23 Council votes. Escape restores the first call
choice. Accepting opens the Obstinate greeting. OK opens a different
hostile reply. The original map and actor state match the seeded baseline
through the presentation changes.
[Original Believer profile contract](ui/classic-hotseat-dogpile-believer.md) ·
[Original observations](ui/observations/smac-gog-classic-hotseat-dogpile-believer.json)

The original Hive technology gift and Pact adds nineteen checkpoints.
Giving research changes the native Centauri Ecology ownership mask from
two to six. The original subsequent Pact sets both directed relationship
bits while Gaia and the Hive each still know 21 tiles. Acknowledging it
adds 21 known tiles for each ally. The other five factions stay at 21.
The original map-upload notice, Pact summary, Cancel Pact row, and map
return have measured locations and preserve the final state.
[Original technology gift and Pact contract](state_trace/ai-hive-gift-pact-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-gift-pact.json)

The original right-click Drop Pods case adds 22 measured checkpoints.
A target nine squares away produces the original eight-square limit
warning. The Workshop design lands at the eight-square target (27, 59),
then drops again to (24, 62) in the same year. Damage rises from two to
four while normal movement stays available. A southeast step spends it.
The menu states, refusal, viewport controls, target map tiles, and all
seven factions' actor and treasury states are recorded.
[Original Drop Pods range contract](state_trace/design-workshop-drop-pods-range.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-drop-pods-range.json)

The original Cancel Pact pair adds fourteen checkpoints. Declining
keeps the native Pact. Confirming restores Treaty and opens the original
Operations Director notice. Further Business then omits Cancel Pact and
the Hive-to-Gaia patience field advances from one to two. Every measured
unit, base and visibility mask persists in this fixture. The original
notice and both decision buttons have measured viewport locations.
[Original Cancel Pact contract](state_trace/ai-hive-cancel-pact-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-cancel-pact.json)

The original two-city Governor case adds 35 checkpoints. An original
editor-placed Colony Pod founds Test Grove through the ordinary Build
Base command after the editor is disabled. A single-city report edit
affects Test Grove. Select All highlights both rows and applies its
settings to both, even though the original dialog title names Gaia's
Landing. Original city arrows and individual report rows independently
verify the result. The game remains in MY2101.
[Original Governor scope contract](ui/classic-governor-base-scope.md) ·
[Original observations](ui/observations/smac-gog-classic-governor-base-scope.json)

The original Believer intelligence lists add 19 checkpoints and
measure all 35 displayed technologies as well as five base rows. Base
and technology clicks change separate highlights. The recorded Arrow
Down, End and Home actions leave the active selections unchanged.
Mouse-wheel scrolling moves the selected technology out of view and
clamps at Optical Computers. Returning to the top restores the prior
highlight. The same seeded original map and all actor records persist.
[Original intelligence scrolling contract](ui/classic-hotseat-dogpile-intelligence.md) ·
[Original observations](ui/observations/smac-gog-classic-hotseat-dogpile-intelligence.json)

The original Pact withdrawal trace adds nine checkpoints with a declared
placement of the existing Hive Scout on Gaian tile (18, 66). The confirmed
reply restores Treaty while the Scout remains exposed. Acknowledging the
reply opens the Operations Director notice and relocates that same unit to
the Hive capital (1, 3). The vacated tile clears its vehicle-present bit
and retains its occupant field. The trace records both positions, their
visibility and ownership, the notice geometry, and the unchanged digest
of the other 1,598 tile records.
[Original Pact withdrawal contract](state_trace/ai-hive-pact-withdrawal-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-pact-withdrawal.json)

The original Classic queue-template trace adds 43 checkpoints across two
cities, including the founding prefix. Gaia's Landing stores its current
Formers and two waiting orders in the original named template dialog.
Loading Twin Queue replaces Test Grove's waiting list immediately. Its
open city continues painting Scout Patrol, while Base Operations and the
reopened city already identify Formers as the active project. Deleting a
copied order changes only the recipient. The trace locates the context
menus, eight slots, name input, confirmation and city arrows.
[Original production queue template contract](ui/classic-queue-template.md) ·
[Original observations](ui/observations/smac-gog-classic-queue-template.json)

The original Scout movement audio pair adds 22 checkpoints. The same
southeast move and native tile transition give a short virtual PCM signal
with SFX enabled and silence with SFX disabled. The silent stationary
map and Music-only output provide controls. The open panel can retain
Main On after the last individual setting is disabled. Reopening shows
Main Off. Selecting Music alone restores sustained output before OK.
The trace locates the tabs, buttons, checkbox rows, slider thumbs and
changed tiles.
[Original individual audio contract](ui/individual-audio.md) ·
[Original observations](ui/observations/smacx-gog-2.0-individual-audio.json)

The original Amphibious Pods pair adds 24 action checkpoints. Both
branches board a Transport Foil and move to (20, 66) before the original
Unload command selects the cargo. The normal Scout gets a brief map
footer and remains aboard unchanged. The Workshop design gets 14:7
odds against the Hive Scout at (19, 65), survives with two damage and
Disciplined morale, then settles aboard the original compacted ship.
The trace records the footer, attack choice, battle geometry, and native
positions and boarding links.
[Original Amphibious Pods contract](state_trace/design-workshop-amphibious-assault.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-amphibious-assault.json)

The original Hive joint attack negotiation adds 13 checkpoints. In a
declared Gaia–University Vendetta, the original Joint Attack menu offers
University as its target. Asking the price opens a Centauri Ecology
counteroffer. Confirming transfers that technology and starts the Hive's
Vendetta against University in both directed relationship words. The
original Further Business menu gains Coordinate Battle Plans. Actor and
tile states stay settled. The target list, OK and Cancel controls, terms,
and return-to-map Commlink have measured positions.
[Original joint attack contract](state_trace/ai-hive-joint-attack-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-joint-attack.json)

The original Applied Physics Voice pair adds 37 checkpoints. In both
branches the original awards Applied Physics in MY2105 and offers the same
next research goals and Monuments controls. The Voice-on branch measures
audio at the breakthrough and across the next-goal observation, after
Music and SFX are disabled. The Voice-off branch stays silent in the same
windows. Both preserve the original seven-player world and previously
measured research screen locations.
[Original technology Voice contract](ui/technology-voice.md) ·
[Original observations](ui/observations/smacx-gog-2.0-technology-voice.json)

The original Classic queue persistence case adds 45 checkpoints. The
earlier original save restores the default template slot when loaded in
the same process. A later save created after naming Twin Queue and
clearing the city queue restores the named template in a fresh original
process. Applying it restores Scout Patrol and Colony Pod to the empty
queue. Both originals stay in MY2101. The trace measures the save, load,
Quit, template, and city controls, and verifies both original files remain
byte-identical after writing.
[Original queue persistence contract](ui/classic-queue-persistence.md) ·
[Original observations](ui/observations/smac-gog-classic-queue-persistence.json)

The original Battle Plans path after the joint agreement adds ten
checkpoints. The original asks to exchange maps. Saying Yes gives Gaia
and the Hive 21 new known tiles each and records shared capital
knowledge. Yang then defers the briefing without offering a target.
After the ordinary MY2102 turn, the two opposing Scouts are at their
capitals, the shared map persists, and the observed Hive-to-University
counter moves from 50 to 49. The trace locates the map exchange controls,
briefing, Turn Complete, and the independent movement warning.
[Original Battle Plans contract](state_trace/ai-hive-battle-plans-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-battle-plans.json)

The original AAA Tracking pair adds 16 action checkpoints. The same Gun
Needlejet attacks the declared defender tile (20, 68). The stock Scout
has displayed defense 0.87 and yields 14:7 odds. The AAA design shows
Tracking +100%, defense 1.75, and 7:7 odds. Both defenders are removed.
The surviving Needlejet returns to Gaia's Landing with two damage
against stock and seven against AAA. The original editor, Workshop,
odds, faction cards, promotion and gallery locations are recorded.
[Original AAA Tracking contract](state_trace/design-workshop-aaa-tracking.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-aaa-tracking.json)

The original Classic production queue turn adds 40 checkpoints. Scout
Patrol completes on the original MY2102 turn. A stationary Scout joins
the city. Colony Pod becomes active at 2/30 minerals and Formers moves
from waiting row two to row one while Governor stays off. The original
news line reports two items left. The city grid and independent Base
Operations confirm the Pod mineral stock, and the trace locates the
production controls, completion notice and resulting unit.
[Original production queue turn contract](ui/classic-queue-turn.md) ·
[Original observations](ui/observations/smac-gog-classic-queue-turn.json)

The original Whole Unit Blinks trace adds nine checkpoints at the
selected Scout on (19, 67). With the stock setting, the alternate map
frame changes 379 pixels and keeps the white highlight. Enabling the
setting changes a 950-pixel region in the alternate frame and the
highlight disappears. Restoring the setting reproduces the stock
frames. The trace measures the original checkbox and both changes'
viewport bounds while preserving the camera and all actors.
[Original selected Scout animation contract](ui/whole-scout-blink.md) ·
[Original observations](ui/observations/smacx-gog-2.0-whole-scout-blink.json)

The original SFX gain comparison adds 36 checkpoints. With Music and
Voice off, four branches repeat the same Scout move. Lowering SFX from
95 to 23 leaves the measured effect at 20–29 percent of the stock peak.
The low value persists on reopening after OK and Cancel. At volume zero
the monitor is silent while the SFX switch remains on. The trace records
the corresponding thumb locations, unchanged other sliders, and native
movement.
[Original SFX gain contract](ui/sfx-gain.md) ·
[Original observations](ui/observations/smacx-gog-2.0-sfx-gain.json)

The original Call Off Vendetta pair adds 20 checkpoints. With the
declared plain relationship word, Yang pledges Truce and the original
acknowledgment clears both Vendetta bits. The settled native words carry
the separately observed Treaty bit. With the extra 0x40 fixture bit,
Yang cites a contract and both Vendetta words persist. The trace records
all seven factions, stationary actors, the target picker, and the full
reply controls above the hidden retained picker.
[Original Call Off Vendetta contract](state_trace/ai-hive-call-off-vendetta-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-call-off-vendetta.json)

The original Scout battle audio pair adds 31 checkpoints. With only
SFX enabled, the first attack cancellation and incoming call window
produces a virtual PCM signal. Closing the call is silent. Approving
the second attack produces signal during combat and promotion. The
same windows stay silent with SFX off. The defender is still recorded
with damage 10 at promotion and disappears at the original battle
milestone. The trace locates both dialogs and the actors' native tiles.
[Original Scout battle audio contract](ui/scout-combat-audio.md) ·
[Original observations](ui/observations/smacx-gog-2.0-scout-combat-audio.json)

The original Comm Jammer comparison adds 36 action checkpoints across
four matchups. Against Scout Patrol, both defenders show 0.87 defense
and 14:7 odds. Against Scout Rover, the original Comm Jammer card shows
Jammer +50%, defense 1.31 and 5:3 odds, compared with 5:2 against stock.
The Rover separately retains its mobile-in-open modifier. The surviving
Rover takes six damage against Comm Jammer and two against stock. The
trace locates the editor, Workshop, defender, battle geometry and result.
[Original Comm Jammer contract](state_trace/design-workshop-comm-jammer.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-comm-jammer.json)

The original incoming Hive Treaty offer adds eleven checkpoints across
two replies. Accepting activates Treaty during the call and opens a
separate Commerce notice. The closed call shows Treaty in Commlink.
Refusing proceeds directly to Further Business and shows Truce in
Commlink after closure. Both preserve the shared maps, all seven factions,
and the prior hardware events. The trace locates the original choices,
Commerce notice and relationship rows.
[Original incoming Treaty contract](state_trace/first-contact-treaty-reply.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-first-contact-treaty-reply.json)

The original Classic queued facility trace adds 62 checkpoints including
its frozen production prefix. After two ordinary turns, Gaia's Landing
finishes Recycling Tanks and promotes Formers at 2/20 minerals. All
eight waiting rows are empty. Nutrient, mineral and energy intake each
rise by one in that city. The trace locates the original completion
dialog, Zoom and Proceed, first-facility Archives and city controls.
[Original queued facility contract](ui/classic-queued-facility.md) ·
[Original observations](ui/observations/smac-gog-classic-queued-facility.json)

The original Datalinks widget trace adds seven checkpoints across the
content and lower-HUD registries. All sixteen category controls share
exact native and painted viewport rectangles and the same selection.
Back, Exit and the three displayed technology links also agree with
their paint. The portable index retains the content registry projection,
painted library arrows, and nested glyph geometry with their respective
coordinate spaces. The native control reference and selected category
are observed independently throughout navigation.
[Original Datalinks widget contract](ui/datalinks-widget-tree.md) ·
[Original observations](ui/observations/smacx-gog-2.0-datalinks-widget-tree.json)

The original Classic queue prerequisite trace adds 52 checkpoints.
Revoking Biogenetics removes Recycling Tanks from the original picker
while its waiting row stays visible. The ordinary Scout completion
then reports one item left and activates Formers at 2/20 minerals. All
eight waiting rows are empty. The earlier eligible route independently
promotes Recycling Tanks in the same fixture. The trace measures the
technology editor, available cards, queue order, news and city controls.
[Original queue prerequisite contract](ui/classic-queue-tech-invalidation.md) ·
[Original observations](ui/observations/smac-gog-classic-queue-tech-invalidation.json)

The original Air Superiority pair adds twelve action checkpoints. A
regular Gun Needlejet receives the original airborne-target refusal.
The original Workshop's Gun Tactical reaches the same Hive aircraft at
(20, 68) and shows 28:7 odds, Air-to-Air +100%, and strength 3.50
against 0.87. The Hive aircraft is removed. Gun Tactical survives at
Gaia's Landing with two damage and spent 24. The Workshop, refusal,
battle, and promotion locations are recorded.
[Original Air Superiority contract](state_trace/design-workshop-air-superiority.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-air-superiority.json)

The original incoming technology demand adds 23 checkpoints. After the
declared reciprocal Vendetta, Yang offers peace for Centauri Ecology.
Transmitting the technology gives it to the Hive while Vendetta remains.
Blood Truce takes effect through a separate original reply. Declining
the demand leads to a free Blood Truce offer and leaves the technology
with Gaia. Both routes close with original Commlink Truce after the
subsequent Treaty is declined. The choices, native relationship words,
technology ownership and all seven actors are recorded.
[Original technology-for-truce contract](state_trace/first-contact-tech-for-truce.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-first-contact-tech-for-truce.json)

The original Datalinks sweep adds eighteen checkpoints and selects all
sixteen category controls. All observed lists reserve 26 visible row
slots. The 25-entry Terraforming list hides the scrollbar, and the
27-entry Special Abilities list shows it. The trace records the first
article, original selection, list, scrollbar and painted positions for
each category. The location index also carries the existing source
element's visibility and selection fields when observed.
[Original Datalinks category contract](ui/datalinks-category-sweep.md) ·
[Original observations](ui/observations/smacx-gog-2.0-datalinks-category-sweep.json)

The original incoming expense and barter replies add nineteen
checkpoints. Yang refuses the 25-credit expenses. Choosing to transmit
anyway gives the Hive Centauri Ecology and preserves both treasuries.
The reciprocal Doctrine: Loyalty request gets a separate refusal.
Insisting on a trade preserves both technologies, and both routes
finish with original Commlink Truce. The trace records native changes,
all player locations and the actual response controls.
[Original incoming technology expense contract](state_trace/first-contact-tech-expenses.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-first-contact-tech-expenses.json)

The original High Morale comparison adds 28 action checkpoints. Gaia's
Landing produces each unit in MY2102 through ordinary production.
Stock Scout Patrol starts Very Green (+). The Workshop's Trained
Scout Infantry starts Green. The first original attack shows 12:7
for stock and 14:7 for Trained. Both win. The stock unit becomes
Green and the Trained unit becomes Disciplined. The trace records
the birth, city stock, odds, morale lines, and map actor positions.
[Original High Morale contract](state_trace/design-workshop-high-morale.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-high-morale.json)

The original Classic Headquarters relocation adds 44 checkpoints. The
ordinary turn to MY2102 completes Headquarters in Test Grove. The
original completion notice, first-facility Archives, Facilities panes,
and Base Operations confirm both sides of the transfer. Gaia's Landing
loses Headquarters and advances Formers to 14/20. Test Grove gains
Headquarters and advances to Stockpile Energy at 0/0. The trace records
both city labels, map anchors and original action controls.
[Original Headquarters relocation contract](ui/classic-headquarters-relocation.md) ·
[Original observations](ui/observations/smac-gog-classic-headquarters-relocation.json)

The original Supreme Leader ballot adds seven checkpoints. With the
declared Mind/Machine Interface and established Council contacts, the
original agenda offers the motion alongside Governor. The ballot has
Yea, Nay and Abstain controls. Deirdre's Yea moves the tally to 1–7 and
the original reports failure with three quarters needed. Its native
result persists through Commlink. The agenda, all seven seats, original
registered voting controls and result OK are measured.
[Original Supreme Leader contract](ui/planetary-supreme-leader-vote.md) ·
[Original observations](ui/observations/smacx-gog-2.0-planetary-supreme-leader-vote.json)

The original Economic Victory command adds fourteen checkpoints. With
the declared Planetary Economics grant and 999 credits, the original
shortcut stays on the map. At 1,000 credits the Chief Economist quotes
1,000. Declining preserves the treasury. Approving spends it and schedules
MY2121. The original deadline and stake persist through ordinary MY2102.
The trace locates the economist dialog, separate decision controls and
map HUD, alongside the native fields for all seven factions.
[Original Economic Victory initiation contract](ui/energy-market.md) ·
[Original observations](ui/observations/smacx-gog-2.0-energy-market.json)

The original Super Former pair adds eighteen action checkpoints. Both
units use the genuine Farm command on arid tile (20, 68). The stock
menu quotes four turns and the Farm flag appears in MY2105. The Super
Former quotes two and completes in MY2103. Raw work advances by two
per observed tick on stock and by four on the Super Former. The trace
records the original Workshop, command, native target and Farm paint.
[Original Super Former contract](state_trace/design-workshop-super-former.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-super-former.json)

The original Classic Stockpile Energy pair adds 37 checkpoints from a
shared original save. With mineral intake two, switching to Stockpile
yields one additional credit across the ordinary turn. Base Operations
displays 0/0 for Stockpile while the original Edit Minerals field
still shows the previous twelve minerals. The Formers control reaches
14/20. The trace locates the picker, project, Economy output, report
and read-only mineral check.
[Original Stockpile Energy contract](ui/classic-stockpile-energy.md) ·
[Original observations](ui/observations/smac-gog-classic-stockpile-energy.json)

The original Supreme Leader success trace adds 17 checkpoints. Actual
Scenario Editor clicks raise Gaia's Landing to population 22 before
the editor is switched off. The original ballot passes 22–7 with
all seven seats located. The original Diplomatic Victory notice
leads to the MY2101 chronicle and memorial, with the native tally
preserved across these screens.
[Original Supreme Leader success contract](ui/planetary-supreme-leader-success.md) ·
[Original observations](ui/observations/smacx-gog-2.0-planetary-supreme-leader-success.json)

The original Fungicide Tanks pair adds 44 checkpoints. Both Formers
use the same original action on Xenofungus at (20, 68). The stock
Former quotes six turns and clears the tile in MY2107. The Workshop
Fungicidal Former quotes three and clears it in MY2104. Both still
quote four turns for Farm. The trace locates the Workshop, order
picker, work tracker, original world actors and terrain change.
[Original Fungicide Tanks contract](state_trace/design-workshop-fungicide-tanks.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-fungicide-tanks.json)

The original Supreme Leader threshold trace adds 17 checkpoints.
Twenty actual population increments give Deirdre 21 votes against
seven rival votes. Yea passes at exactly three quarters. The original
victory notice, chronicle and memorial retain the tally. The trace
records the editor controls, all seven ballot seats and the ending
controls.
[Original Supreme Leader threshold contract](ui/planetary-supreme-leader-threshold.md) ·
[Original observations](ui/observations/smacx-gog-2.0-planetary-supreme-leader-threshold.json)

The original Economic Victory countdown adds 36 checkpoints from
approval through twenty ordinary years. The original shows the
MY2105 and MY2111 research preferences, two breakthroughs, and
Economic Victory at the previously quoted MY2121. The ending
continues through the Gaian chronicle, memorial and first Epilogue
page. The trace records the original controls, display locations
and all seven native factions throughout the countdown.
[Original Economic Victory countdown contract](ui/energy-market-victory.md) ·
[Original observations](ui/observations/smacx-gog-2.0-energy-market-victory.json)

A separate 17-checkpoint original ballot gives Deirdre 20 of 27
weighted votes. The actual original vote passes and reaches the
Diplomatic Victory notice, chronicle and memorial. The capture
records all seven vote weights and painted choices alongside the
native outcome.
[Original 20–7 Supreme Leader contract](ui/planetary-supreme-leader-below-threshold.md) ·
[Original observations](ui/observations/smacx-gog-2.0-planetary-supreme-leader-below-threshold.json)

The original Classic rehoming trace adds 24 checkpoints after a
verified 12-checkpoint founding prefix. The independent Scout first
sets Gaia’s Landing as home. Set Home Base disappears in the field
and reappears when the Scout reaches Test Grove through normal
movement. The order transfers the support slot between the cities
without another move or a change in the observed mineral stocks.
[Original rehoming contract](ui/classic-home-transfer.md) ·
[Original observations](ui/observations/smac-gog-classic-home-transfer.json)

The original Supreme Leader boundary pair adds 32 checkpoints.
With the same six rival Nays totaling seven votes, the original
fails at 17 Gaian votes and passes at 18. The failed ballot returns
to Commlink and preserves the tally. The successful ballot reaches
Diplomatic Victory, chronicle and memorial. All seven ballot seats,
the two outcome labels and the acknowledgment controls are located.
[Original Supreme Leader boundary contract](ui/planetary-supreme-leader-boundary.md) ·
[Original observations](ui/observations/smacx-gog-2.0-planetary-supreme-leader-boundary.json)

The original Global Trade Pact ballot adds seven checkpoints. Morgan
abstains, Deirdre votes Yea, and the five rival Nays count as five
even though those seats have six native vote weight. The 1–5 measure
fails. Original OK returns to Commlink with the native result intact.
The trace locates all seats and measures the native world and map.
[Original Global Trade Pact contract](ui/planetary-global-trade-vote.md) ·
[Original observations](ui/observations/smacx-gog-2.0-planetary-global-trade-vote.json)

The original Carrier Deck pair adds 20 gameplay checkpoints. Both
routes bring a Gun Needlejet to (20, 66) over a Foil. With Carrier
Deck, the Sentry choice applies and the aircraft shows 20/20 fuel
in MY2102. With the stock Foil, No Orders remains and the aircraft
shows 10/20 after the original turn confirmation at MY2101. Both
native boarding words remain −1. The trace locates Workshop and
aircraft controls and retains the seven original faction states.
[Original Carrier Deck contract](state_trace/design-workshop-carrier-deck.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-carrier-deck.json)

The original Salvage Unity Fusion Core ballot adds seven
checkpoints. The original passes 6–0 with Morgan abstaining.
The seven treasuries first retain their opening balances on the
result screen. Acknowledging the real OK gives each faction 500
credits in the same Mission Year. The trace measures the ballot,
award acknowledgment and native world before and after.
[Original Salvage Unity Fusion Core contract](ui/planetary-salvage-vote.md) ·
[Original observations](ui/observations/smacx-gog-2.0-planetary-salvage-vote.json)

The original Classic Conquer trace adds 27 checkpoints. An ordinary
attack defeats the Scout defending Gaia’s High Garden. The city
changes its project from Formers to Scout Patrol while still Gaian.
The Rover’s next move captures the city for Sparta, holds population at
two and diverts 87 credits. The formerly damaged Rover becomes healthy
and remains independent. Virgin Soil stays Gaian and switches to Formers
on the return to the original map. The trace locates the combat, city
controls, original roster and native actors.
[Original defended capture contract](ui/classic-conquer-capture.md) ·
[Original observations](ui/observations/smac-gog-classic-conquer-capture.json)

The original Economic Victory ending pair adds 16 checkpoints.
Both cases observe the first credit heading, score 873, Archives
rating 32%, Highest Score and the moving Replay through MY2120.
The original Game Over controls either return to Start Game with no
active actors or let the original advance to MY2122. The trace
locates the original ending controls and records native state through
both choices.
[Original Economic Victory ending contract](ui/energy-market-ending.md) ·
[Original observations](ui/observations/smacx-gog-2.0-energy-market-ending.json)

The original title credits pair adds six checkpoints. Observed
credit text moves upward through two viewport bands. Escape and a
mouse click each return to the original menu with View Credits
selected. All seven menu labels have measured bounds and focus.
[Original title credits contract](ui/title-credits.md) ·
[Original observations](ui/observations/smacx-gog-2.0-title-credits.json)

The original Blink Displacer pair adds 24 checkpoints across authoring
and combat. The original preview keeps the attacker at 1.87 strength,
changes the defender from 1.75 to 0.87, and changes the odds from
15:14 to 15:7 while the base retains Perimeter Defense. Cancel restores
the preview’s movement charge. The capture measures the painted
modifiers and retains one unexplained post-contact tile flag difference.
[Original Blink Displacer contract](state_trace/design-workshop-blink-displacer.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-blink-displacer.json)

The original Council cooldown adds four checkpoints after the frozen
seven-point Global Trade vote. In MY2101 the original agenda reopens.
Selecting the same motion opens the notice announcing 20 years for
ordinary votes and 10 for Governor. Original OK restores Commlink and
Detail Map focus with the earlier tally and native actors unchanged.
[Original Council cooldown contract](ui/planetary-council-cooldown.md) ·
[Original observations](ui/observations/smacx-gog-2.0-planetary-council-cooldown.json)

The original Score Datalinks trace adds five checkpoints. Datalinks
opens Advanced Concepts → Scoring at score 873 and raises the
native dialog count from one to two. The view has 16 painted
category controls, 15 library entries and 11 visible article lines.
Back and Exit each restore the same score report and native world.
The trace preserves the distinct viewport and registry locations.
[Original Score Datalinks contract](ui/score-datalinks.md) ·
[Original observations](ui/observations/smacx-gog-2.0-score-datalinks.json)

The original Repeal U.N. Charter ballot adds eight checkpoints.
The original counts four Yea factions against three Nay factions
when their native vote weights total four each. After acknowledging
passage, reopening the same-year agenda offers Reinstate at the
same row. The trace preserves the visible and native outcome across
all seven factions and locates the agenda, seat and result controls.
[Original Charter vote contract](ui/planetary-charter-vote.md) ·
[Original observations](ui/observations/smacx-gog-2.0-planetary-charter-vote.json)

The original Classic Conquer Victory adds 33 checkpoints after
the accepted first-capture prefix. A separate attack and entry take
Virgin Soil and remove the remaining Gaian actors. The original
Review Objectives count rises from two to three. The next normal
turn opens the original Victory notice in MY2170. The case uses
the original Audio/Visual preference controls and locates both
captures, the city readbacks, objective controls and result.
[Original Classic Conquer Victory contract](ui/classic-conquer-eradication.md) ·
[Original observations](ui/observations/smac-gog-classic-conquer-eradication.json)

The original Cloaking Device pair adds 21 checkpoints across
Workshop and map actions. The stock Scout stays at (21, 67) and
spends no movement when it encounters Zone of Control. The same
input moves the Cloaked Scout to (23, 67), spends three movement
units and opens first contact. The Hive Scout stays at (22, 68).
The trace locates the original help panel, Close and contact
controls and the native actors and visibility masks.
[Original Cloaking Device contract](state_trace/design-workshop-cloaking-device.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-cloaking-device.json)

The original incoming Governor election adds eight checkpoints after
the accepted Trade vote. Chairman Yang convenes the Council during
the next turn, while the original still reads MY2101. The Hive has
already switched production to a Colony Pod. The original elects Lal,
and acknowledging the result finishes the turn to MY2102. The trace
locates the incoming notice, all seats, the ballot and the result.
[Original incoming Governor contract](ui/planetary-incoming-governor.md) ·
[Original observations](ui/observations/smacx-gog-2.0-planetary-incoming-governor.json)

The original Classic Conquer time-limit route adds 18 checkpoints
after eight frozen launch steps. The original scenario controls set
Final Year to MY2170. An ordinary turn with one achieved objective
shows Defeat and score 100. Replay ends at MY2169. The original
Continue choice restores the same six-city and nine-unit world at
MY2170, with both Gaian targets retained.
[Original time-limit defeat contract](ui/classic-conquer-time-limit.md) ·
[Original observations](ui/observations/smac-gog-classic-conquer-time-limit.json)

The original Polymorphic Encryption pair adds 28 checkpoints across
Workshop authoring and a field Probe Team operation. The original
quotes and charges seven credits for stock and 14 for Secure, with
the same displayed success and escape odds. The real Abort leaves
both actors in place. Paying transfers the same Scout to the Gaians,
assigns its home and brings the Probe Team onto its tile. The trace
locates the original offers, controls and native actors.
[Original Polymorphic Encryption contract](state_trace/design-workshop-polymorphic-encryption.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-polymorphic-encryption.json)

Two original Transcendence cases add 59 checkpoints. Both record the city
chooser before and after Voice of Planet, its actual build in MY2102,
Datalinks navigation, and the original chronicle. The 51,168-credit Ascent
quote yields a canceled shortfall with one mineral and 12,466 energy or
fills all 1,600 minerals and debits the original treasury from 52,466 to
1,298. The funded route records the Voice operational notice, the Ascent
completion and chronicle in MY2103, credit letter motion, and the original
1,536 score. The recorder includes all seven native faction records and
viewport geometry for the measured controls. Partial Ascent payment and
movie playback remain open.
[Original Transcendence contract](ui/transcendence-projects.md) ·
[Original observations](ui/observations/smacx-gog-2.0-transcendence-projects.json)

Two paired original Workshop and combat routes add 42 checkpoints for
Dissociative Wave. The stock Scout Rover and Wave Rover have the same
chassis, weapon, armor and reactor and face the same Hive ECM Scout on
native tile (20,68). The stock forecast displays Jammer +50%, defender
strength 1.31 and odds 10:7. The Wave forecast drops the Jammer modifier
and displays defender strength 0.87 and odds 15:7. The attacker's
Mobile in open +25% and strength 1.87 persist. Both original cancellations
restore the movement spent during attack preview. The traces index the
Workshop card, live map actors, attack focus and modifier rows.
[Original Dissociative Wave contract](state_trace/design-workshop-dissociative-wave.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-dissociative-wave.json)

Two original Alien Crossfire startup routes add four bounded checkpoints.
With the opening movie enabled, Wine file diagnostics record the original
lookup and discovery of `movies/openingx.wve`, then the same thread's Wine
read fault. The disabled branch reaches the seven located title options
with Start Game focused and no opening-file lookup. File opening, movie
frames, audio output and skip remain unverified.
[Original opening movie request contract](ui/opening-movie-request.md) ·
[Original observations](ui/observations/smacx-gog-2.0-opening-movie-request.json)

An original Classic single-player save and fresh load add 14 checkpoints
beyond the seven observed stock scenario launch checkpoints. The Bunker 118
Rover moves to (28,22), saves with one move left, then proceeds to (26,22)
in the live session. Original Quit and fresh Load restore all six cities,
nine units, and the saved Rover selection and movement at (28,22). The
first Load cancellation restores title focus. The reloaded camera shifts
the label 96 pixels right while the underlying city tile stays in place.
An ordinary second move reproduces the original Scout auto-selection.
[Classic fresh save and load contract](ui/classic-conquer-save-resume.md) ·
[Original observations](ui/observations/smac-gog-classic-conquer-save-resume.json)

The original non-Governor Council retry adds 19 annual checks and nine
boundary checkpoints. The same Trade Pact row at MY2120 opens the
original 20-year restriction notice and names MY2101 as the last call.
A normal turn to MY2121 opens the ballot. Lal stays Governor, Morgan votes
Yea, five other rivals vote Nay, and the human ballot stays uncast.
The location index accepts `2120-notice`, `2121-ballot`, and annual keys
such as `MY2120`. The separate original Governor case below covers the 10-year boundary.
[Original elapsed Council contract](ui/planetary-council-elapsed.md) ·
[Original observations](ui/observations/smacx-gog-2.0-planetary-council-elapsed.json)

The seeded original Classic coastal elevation case adds 22 checkpoints
beyond eight observed stock launch steps. Place Elevations at native
(24,14) raises a 750-metre shelf to 50 metres above sea level and dries
the occupied, fungus-covered east neighbor at (26,14). Remove restores
the east neighbor's moisture and returns the target to 950 metres depth.
The original coastline paints before the selected-tile HUD refreshes on
cursor movement. The trace guards all 1,152 tiles, six bases, nine units,
seven player slots, and the original editor and map controls. Earlier
unseeded trials produced different exact contours and remain private.
[Classic coastal elevation contract](ui/classic-coastal-elevation.md) ·
[Original observations](ui/observations/smac-gog-classic-coastal-elevation.json)

The original Soporific Gas pair adds two cases and 28 observed layouts across
the Workshop and a confirmed first battle. At matched native defender morale 2,
Gas lowers the displayed defense modifier from +0% to −12%, the defense from
1.00 to 0.87 and changes the attack odds from 3:2 to 12:7. Both fixed-seed
attacks promote the Gaian Scout and remove the Hive defender. The trace
records both forecasts, the promotion and milestone controls and the native
positions and state for all seven factions.
[Original Soporific Gas contract](state_trace/design-workshop-soporific-gas.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-soporific-gas.json)

The original Ascent partial-payment case adds eight checkpoints after the
24-checkpoint seeded Voice and Ascent quote prefix. The original field
shows a selection of 12,466 within a 0–12,466 range. The typed value 13,000
stays visible until confirmation. The game charges 12,466 and takes the
city from one to 390 minerals. A new quote asks 9,680 with zero reserves.
Selecting another partial payment that turn opens the original one-payment
warning. Acknowledging it leaves the same recorded city and diplomacy.
[Original Ascent partial payment contract](ui/transcendence-partial-payment.md) ·
[Original observations](ui/observations/smacx-gog-2.0-transcendence-partial-payment.json)

The original Classic New Sargasso placement and removal add 24 checkpoints
beyond the eight known stock launch steps. Two fresh original runs tracked
both 14-choice pickers and all 1,152 terrain tiles. Placement at native
(12,8) names 81 deep-ocean cells that become shelf, with 66 gaining fungus.
Cancel preserves the landmark. Confirmed removal clears all original
landmark flags, the map label and the added fungus and retains the altered
shelf contours. The trace records the label before the targeted HUD refresh,
the nearby depth readbacks, and unchanged state for the six bases and nine
units across all seven player slots.
[Classic natural landmark contract](ui/classic-natural-landmark.md) ·
[Original observations](ui/observations/smac-gog-classic-natural-landmark.json)

The original Scout Patrol adds seven measured checkpoints. The Action menu
opens Patrol, and the left-button drag shows a green preview within
[433,264,529,313] viewport pixels while the Scout remains selected at
native (19,67). Releasing moves it to (18,66). Ordinary Turn Complete
reaches (17,65) in MY2102, (18,66) in MY2103 and the original home tile
in MY2104. The native order field is 24 on both legs and 0 at both
endpoints. The index preserves the preview's viewport endpoints and
all native actor tiles. The paired waypoint case below records a separate route. The separate Hive encounter below covers interruption.
[Original Scout Patrol contract](ui/scout-patrol-locations.md) ·
[Original observations](ui/observations/smacx-gog-2.0-scout-patrol-locations.json)

The original Governor route adds 45 checkpoints including all ten ordinary
mission years and the editor, election and Council windows. Deirdre wins the
real election 3–2 and the original welcome appears before the first Trade Pact
call. On that already-opposed ballot, Veto registers Nay and fails 0–6. Repeal
U.N. Charter is refused in MY2110 and opens uncast in MY2111. Retrying the
old Trade Pact in MY2111 still shows its distinct 20-year same-proposal notice.
The final ballot indexes 52 measured viewport rectangles. The observer records
screen and native state from all factions and the paired calendar readbacks.
[Original Governor interval contract](ui/planetary-governor-cooldown.md) ·
[Original observations](ui/observations/smacx-gog-2.0-planetary-governor-cooldown.json)

The original Classic Save overwrite adds 20 checkpoints after the five
recorded first-save checkpoints. Real Cancel preserves the selected Save
row and private file bytes. Fresh original Load restores the Unity Rover
at (28,22) with native movement spent 3. A second warning accepted with OK
replaces the file. Another fresh original Load restores the Rover at
(26,22), movement spent 9, and selects the adjacent Scout at (25,23).
The observed warning and both wide action buttons are indexed. Tab leaves
both buttons' paint unchanged. The Bunker caption shifts 144 pixels right
and 24 up with the native base tile unchanged. All seven player slots,
six bases and nine units are covered.
[Classic Save overwrite contract](ui/classic-save-overwrite.md) ·
[Original observations](ui/observations/smac-gog-classic-save-overwrite.json)

The original Scout Patrol waypoint pair records 16 checkpoints across
two routes to (15,67). The direct Scout arrives in MY2102. Pressing Space
while holding the drag at (17,65) adds two measured connecting segments
and brings the Scout through that waypoint in MY2102, then to the common
endpoint in MY2104. The original next turn resumes the outward route
from native order field 0 at the intermediate waypoint. The preview's
native and viewport endpoints are indexed separately, alongside both
routes' seven-player world and diplomacy readbacks.
[Original Patrol waypoint contract](ui/scout-patrol-waypoint.md) ·
[Original observations](ui/observations/smacx-gog-2.0-scout-patrol-waypoint.json)

The original Classic autosave case adds 19 checkpoints after 17 previously
recorded launcher steps. The enabled MY2113 turn creates one actual autosave.
The player clears the measured Preferences checkbox before MY2114. Sparta
Command completes a Colony Pod and changes its population and mineral
stock. The automatic save bytes remain unchanged. A fresh original Load
selects the auto directory and restores MY2113, 121 credits, two bases and
four units, including both Mind Worm tiles and the earlier city state.
The original camera changes the city caption position while the native tile
stays fixed. The trace captures the checkbox, Pod notice, Mind Worm tutorial
Close, selector and all seven player slots.
[Classic autosave contract](ui/classic-autosave.md) ·
[Original observations](ui/observations/smac-gog-classic-autosave.json)

The seeded original Scout Patrol encounter adds eight checkpoints. The drag
points toward (23,71), then the Scout moves to (19,69), spends its movement
and has native order field 0 when Yang calls. Declining keeps that position
and order. The original Hive Scout enters Gaia's Landing at (19,67) during
Turn Complete. The Security Chief reports seizure and five lost credits.
Acknowledging the notice removes the remaining Gaian Scout and marks its
player slot eliminated. Wine reports an unhandled page fault immediately
afterward. The trace records the original order preview, call and notice
controls and all seven native player slots through the compatibility boundary.
[Original Patrol encounter contract](ui/scout-patrol-encounter.md) ·
[Original observations](ui/observations/smacx-gog-2.0-scout-patrol-encounter.json)

The original Marine Detachment pair records 40 Workshop and naval layouts.
The Transport Foil picker offers the original No Special Ability row. The
Gun Foil offers Marine Detachment, raises its quote from 16 to 24 minerals
and applies the variant while keeping the stock design. Both original boats
launch to (20,66) and show 120:7 against the matched damaged Hive Transport
at (21,67). Both seeded attacks sink it, after the measured promotion and
damage readbacks. The map clears the actual vehicle-presence flag at the
sinking. A successful boarding outcome remains open.
[Original Marine Detachment contract](state_trace/design-workshop-marine-detachment.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-marine-detachment.json)

The original Classic autosave rotation adds 19 checkpoints after the seven
recorded first-autosave checkpoints. Enabled MY2113 writes slot 1. Enabled
MY2114 writes the new state to slot 1 and moves the original bytes to slot 2.
Independent original Loads restore the two respective years, city stocks,
four and five units, and both Mind Worm routes. The newest entry opens the
original Mind Worm tutorial and recenters its map pointer. The measured
selector, notices, player slots and city and unit tiles are all preserved.
Capacity and expiration beyond the two writes remain open.
[Classic autosave slots contract](ui/classic-autosave-slots.md) ·
[Original observations](ui/observations/smac-gog-classic-autosave-slots.json)

The original Governor Charter decision pair adds six checkpoints after
the same verified MY2111 pre-vote state. Yea passes Repeal 4–2 and the
reopened agenda offers Reinstate U.N. Charter. Veto adds an actual Nay,
ties the vote 3–3 and shows the original Measure Fails. The reopened
agenda still offers Repeal. Both branches return to MY2111. The trace
measures the decision, acknowledgment and reintroduced agenda, with all
seven factions and the 1,600-tile state checked through both decisions.
[Original Governor Charter decision contract](ui/planetary-governor-charter-choice.md) ·
[Original observations](ui/observations/smacx-gog-2.0-planetary-governor-charter-choice.json)

The location index also exposes previously recorded Social Engineering
and report text bands, city stock cells, map thumbnails, Datalinks content,
covered Hotseat regions, and native terrain edits and tile readbacks. Each
entry points to its original observed field and retains its coordinate space.

The original Classic 800×600 viewport adds five title and map-menu
checkpoints. Fresh original processes capture all 33 labels and button
plates, including the Down, Up, Enter and Escape focus changes. Each
measured glyph and plate matches the 1024×768 dimensions and shifts 224
pixels left and 168 pixels up. The index contains the 66 measured
rectangles in their original viewport coordinates.
[Classic 800×600 menu contract](ui/classic-menu-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-menu-viewport.json)

The original cross-edition Save and Load pair covers two different genuine
files. Alien Crossfire opens the Classic Conquer MY2169 save and restores
the measured seven player slots, six bases and nine units. The original
Unity Rover spends its remaining move to reach (26,22). Classic shows its
original Load Error for the seeded first-city Alien Crossfire save. Error
OK returns to Load Game and the same file still appears selected when the
selector reopens. Both routes cover the measured selectors, controls and
transferred actor positions. Each transfer preserves its source bytes.
[Classic to Alien Crossfire contract](ui/classic-to-crossfire-load.md) ·
[Alien Crossfire to Classic contract](ui/crossfire-to-classic-load.md) ·
[Original Alien Crossfire observations](ui/observations/smacx-gog-2.0-classic-to-crossfire-load.json) ·
[Original Classic observations](ui/observations/smac-gog-classic-crossfire-to-classic-load.json)

The original Antigrav Struts comparison adds 22 measured Workshop and map
layouts. Both branches remove and reselect the ability and apply the
8-mineral slot 65 design. The first eastward move costs three native movement
units in both cases. Stock leaves selection at (21,67), while the Struts
Scout stays selected with one move remaining. The next input moves the Struts
Scout to (23,67), spending six in total. A third input places the tile inspector
at (23,67) in both branches. Native unit position and occupancy identify
which tile contains each Scout independently of the inspector. The trace
tracks actor-marker locations, map labels and all seven player slots.
[Original Antigrav Struts contract](state_trace/design-workshop-antigrav-struts.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-antigrav-struts.json)

The original Hive Commlink frequency offer adds 27 checkpoints across
purchase and refusal. In this declared first-contact fixture Yang offers
Zakharov's frequency for 10 credits. Buying moves the Gaian and Hive
treasuries from 11/10 to 1/20, sets reciprocal Gaian–University contact
and adds the measured Zakharov row to the map Commlink. Refusal keeps the
earlier treasuries and contact list. Both branches close the encounter
and retain the measured seven-player world and 1,600 tiles.
[Original Commlink frequency contract](state_trace/first-contact-frequency-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-first-contact-frequency.json)

The original Classic Workshop at 800×600 adds 21 checkpoints and 988
measured rectangles. It follows the first-base confirmation and tour,
then records the Workshop draft, Weapon picker, hover, Colony Module
selection, Cancel, reopen and Done. The center anchors shift 112 pixels
left and 168 pixels up from the 1024×768 recording. The roster pitch
changes from 72 to 49 pixels, and the original painted action and picker
edges keep their measured one- and five-pixel differences.
[Classic 800×600 Workshop contract](ui/classic-workshop-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-workshop-viewport.json)

The original Classic Play-by-Email handoff adds 18 checkpoints across
two separate private Classic installations. The Hive sends a protected
Spartan turn through the Save and Exit selector. The recipient uses the
original Hotseat/Play-by-Email Load Multiplayer Game route and restores
all 21 cities and 64 units before opening the turn. Opening shows MY2251
and 486 credits. Three Spartan unit counters and one unit order change
during activation, and all actor tiles stay fixed. The original home
readback matches the painted Assassin's Redoubt label for the selected
Speeder. The file transfer is local and its source bytes stay unchanged.
[Classic Play-by-Email contract](ui/classic-pbem-transfer.md) ·
[Original observations](ui/observations/smac-gog-classic-pbem-transfer.json)

The original Deep Pressure Hull comparison adds 30 Workshop and map
checkpoints. The original Foil transport can apply the ability and changes
its quote from 24 to 32 minerals. The matched Infantry transport picker
omits it. Both observer Foils reach (22,66) and reveal the target tile at
(24,66). The surface target gains Gaian visibility, opens communications
and paints a measured badge. The Sub Transport remains hidden on that
visible tile. Original terrain occupancy and the all-player native state
are recorded in both routes.
[Original Deep Pressure Hull contract](state_trace/design-workshop-deep-pressure-hull.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-deep-pressure-hull.json)

The original Classic Conquer map at 800×600 adds seven checkpoints and
170 measured rectangles. It loads an original Classic save generated during
each run. Z moves Bunker 118's painted label right 32 pixels and down 2.
X restores the city labels and controls, with a separate one-pixel change
in the minimap water edges. All six cities, nine units and seven player
slots retain their native state through zoom. A west step then spends the
Unity Rover's saved move and selects the Scout Patrol.
[Classic 800×600 map contract](ui/classic-map-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-map-viewport.json)

The original Hive Probe Team theft adds four checkpoints and fifteen scoped
events. The ordinary original MY2101 AI turn enters the Probe routine first
with the Gaian Scout target and again with Gaia's Landing. The Operations
Director displays the Centauri Ecology download notice while its ownership
mask is still Gaian-only. After acknowledgment the native mask adds Hive
ownership with Hive still active. The original Probe returns to (1,3) and
its morale field rises from 1 to 2. The trace measures the notice and OK
control, all player slots and original map positions through MY2102.
[Original Hive Probe Team contract](state_trace/ai-hive-probe-theft-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-probe-theft.json)

The original Classic Dogpile home correction binds the existing world
and seeded records to five fresh native checkpoints. Direct signed
shorts at byte 46 resolve the original unit home in all 321 unit rows.
The older observer's byte-12 value differs for 316 rows. The original
Speeder and Hive Garrison home captions confirm the corrected base names.
The correction preserves the historical evidence and old replay hashes,
and the location index retains each painted home and the selected unit tile.
[Classic Dogpile home-slot contract](ui/classic-dogpile-home-slots.md) ·
[Original observations](ui/observations/smac-gog-classic-dogpile-home-slots.json)

The original guarded-capital Probe case adds four checkpoints and
fourteen scoped events. The Gaian Scout uses Hold on Gaia's Landing.
The Hive skips the moved Scout's separate target call, enters the base
mission and shows the same Centauri Ecology download notice. After OK
it gains the technology and the original Probe returns to (1,3), as in
the unguarded trace. The record checks notice geometry, both maps,
all seven factions and the native Scout states.
[Original guarded Probe contract](state_trace/ai-hive-probe-guard-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-probe-guard.json)

The original Repair Bay pair adds 50 action checkpoints and 1,482
measured rectangles. Each original Foil boards the damaged Scout through
its ordinary cargo controls and sails to (24,66). After the MY2101–2102
turn the carried Scout's damage falls from 6 to 5 aboard either transport.
The native cargo link and unit order persist, and both ships paint
Cargo 1/2. The record covers the matched one-year route and all seven
player slots.
[Original Repair Bay contract](state_trace/design-workshop-repair-bay.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-repair-bay.json)

The original Alien Crossfire TCP/IP route adds sixteen checkpoints and
145 measured rectangles across two fresh pairs on private loopback.
The real Host and Join forms accept typed names. Host returns to the
Multiplayer title focus, with Wine 11.20 reporting unsupported DirectPlay
session creation. The original Join error includes Try Again and OK.
Retry issues another enumeration and the same Game Not Found dialog.
The trace records the forms, focus, error, retry and return. A successful
session, lobby and connected turns remain open.
[Original TCP/IP loopback contract](ui/tcp-loopback.md) ·
[Original observations](ui/observations/smacx-gog-2.0-tcp-loopback.json)

The original Classic Bunker 118 city at 800×600 adds nine checkpoints
and 295 measured rectangles. Double-click opens the city. The Resource,
Support and Psych tabs retain their measured focus, and the queue
paints eight waiting rows at a twelve-pixel pitch. Choose Production
shows fifteen card slots and seven named projects. Right moves the
white outline from Scout Patrol to Colony Pod. Cancel returns to the
original Scout Patrol project, then OK returns to the map. All six
cities, nine units and seven player slots match the saved state.
[Classic 800×600 city contract](ui/classic-city-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-city-viewport.json)

The original Alien Crossfire multiplayer setup at 800×600 adds ten
matching checkpoints and 119 viewport rectangles. The title and Hotseat
glyphs translate 224 pixels left and 168 up from the 1024×768 recording
with the same dimensions and labels. The original Multiplayer Setup
and Host or Join windows narrow, and Host or Join wraps its question
before One? The original Join highlight, Cancel, Hotseat and Escape
return the declared focus to Multiplayer.
[Alien Crossfire 800×600 menu contract](ui/crossfire-menu-viewport.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-menu-viewport.json)

The original Hunter-Seeker comparison adds sixteen checkpoints. Its
Scenario Editor assigns the project to Gaia's Landing through measured
project and location pickers. The native table confirms entry 15 at the
capital. On the ordinary Hive turn the Probe moves to (18,68), and Yang
opens Channel 10. Closing the original call resumes the turn and the
Probe finishes at (17,67). In the watched interval the records contain
the Probe movements and the same Gaian-only Centauri Ecology ownership.
The trace checks the protected capital, notice geometry and native actor
state through MY2102.
[Original Hunter-Seeker Probe contract](state_trace/ai-hive-probe-hunter-seeker-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-probe-hunter-seeker.json)

The original Classic Social Engineering at 800×600 adds twelve
checkpoints, 1,105 measured rectangles and 216 native location points.
The record follows the actual tour, four policy rows, ten Spartan ratings,
and the three allocation controls with their lock state. With Labs
locked at 50%, the first Psych increase displays 40/10/50. Cancel restores
50/0/50 and retains the lock. Reset displays 50/0/50. The next original
Psych click displays 30/20/50, which persists after OK and reopening.
[Classic 800×600 Social Engineering contract](ui/classic-social-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-social-viewport.json)

The original Alien Crossfire Datalinks at 800×600 adds eight
checkpoints, 635 viewport rectangles and fourteen native actor locations.
Sixteen category controls retain the recorded labels, order and selection
from the 1024×768 trace. The smaller capture shows 20 visible list slots,
while the earlier one shows 26. The original Tech Advances arrows scroll
the list down and up. Selecting Adaptive Economics opens its article,
Back restores Adaptive Doctrine, and Exit returns to the map.
[Alien Crossfire 800×600 Datalinks contract](ui/crossfire-datalinks-viewport.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-datalinks-viewport.json)

The original Classic Headquarters and reports at 800×600 add nine
checkpoints with 258 viewport rectangles and 162 native location points.
The complete 18-row HQ cascade uses a 14-pixel pitch, compared with 20
pixels in the 1024×768 capture. Energy Banks displays 91 reserves.
Laboratory shows six advances and the Biogenetics card. Bases changes
the list to Sparta Command, Ironholm and Bunker 118. Restoring Technology
then Energy Banks preserves both report states, and Close returns to MY2169.
[Classic 800×600 Headquarters contract](ui/classic-reports-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-reports-viewport.json)

The original Fuel Nanocells pair adds 44 measured layouts and 1,375
rectangles. The original Workshop offers the ability with both aircraft
technologies available, and the authored Needlejet quote rises from 16
to 24 minerals. At home the matched aircraft display 20/20 and 24/24 fuel.
One east move displays 19/20 and 23/24. The first accepted off-base turn
action displays 10/20 and 12/24 in MY2101. Both aircraft are absent by
settled MY2102 after the next original confirmations. The record covers
the visible warnings, original UI and all player slots at each boundary.
[Original Fuel Nanocells contract](state_trace/design-workshop-fuel-nanocells.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-fuel-nanocells.json)

The original Hive Unity Scout Chopper adds three checkpoints and 22
events. During its ordinary turn it evaluates a visible held Gaian Scout
at (2,6), flies from (1,5) to the Hive capital at (1,3), then writes the
same tile with movement spent increased from 3 to 24 thirds. The watched
battle call uses evaluation option 0. Both actors survive through
MY2102. The trace records the actual AI order, all seven player slots,
the native aircraft positions and settled map HUD.
[Original Hive Chopper contract](state_trace/ai-hive-chopper-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-chopper.json)

The original Alien Crossfire Audio/Visual Preferences at 800×600 adds
twelve checkpoints with 444 viewport rectangles, 224 native logical
rectangles and fourteen native points. The trace measures fourteen button
faces, eight checkboxes, four sliders and their arrows. Cancel discards
the Whole Unit Blinks draft. The original OK commits the bit and a second
OK clears it. Both outcomes remain visible on reopening.
[Alien Crossfire 800×600 Audio/Visual contract](ui/crossfire-audio-visual-viewport.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-audio-visual-viewport.json)

The Original Locations index adds the verified 1024×768 frame dimensions
to the Hunter-Seeker editor and diplomacy measurements. Its map tiles
retain native map coordinates. The index also fills the fixed 1024×768
dimensions for seven earlier original records, including the Deep Radar
viewport projections and the Super Former and Fungicide menu locations.
[Original location index](original_locations.py)

The original Classic Headquarters icon route adds twelve checkpoints,
277 viewport rectangles and 216 native actor points at 800×600. It
opens all seven observed report destinations and measures the selected
icon and report headings. Icons follow a 39-pixel horizontal pitch.
The original Budget displays 91 energy reserves via either route, and
Close on Score returns to the map in MY2169.
[Classic report icon contract](ui/classic-report-icons.md) ·
[Original observations](ui/observations/smac-gog-classic-report-icons.json)

The original Hive Gun Penetrator adds three checkpoints and 113 watched
native events. The Hive generates the standard Needlejet recipe after
receiving its declared private Air Power fixture. In its ordinary turn,
the aircraft evaluates six rival actor tiles, then flies west through
ten tiles to (8,60). The native trace has zero committed battle entries.
The visible Scout survives undamaged and the empty Gaian capital keeps
its owner. The checkpoints measure the original city, turn and year
glyphs, along with all-player state, camera and native actor locations.
[Original Hive Needlejet contract](state_trace/ai-hive-needlejet-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-needlejet.json)

The original Alien Crossfire Game and Map Preferences add 21 checkpoints,
610 viewport rectangles, 192 native logical rectangles and fourteen actor
points at 800×600. Both tabs show eight measured checkboxes. Pause at End
retains its draft across tabs, and Cancel discards both edits. OK from
Game commits Pause at End and clears Show Base Names. The actual Gaia's
Landing and production captions disappear, then reappear at the same
positions after OK from Map restores both preferences.
[Alien Crossfire 800×600 Game and Map contract](ui/crossfire-game-map-preferences.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-game-map-preferences.json)

The original Alien Crossfire compact Datalinks sweep adds nineteen
checkpoints with 1,134 viewport rectangles, 336 original local and 336
registry rectangles, and fourteen actor points. Each of the sixteen
category buttons opens an observed article title matching the 1024×768
sweep. The original keeps twenty row slots even for the four-entry
Reactor Types list, where it shows no scrollbar. The trace records the
native library capacity, widget registrations, painted catalog and Exit.
[Alien Crossfire compact category sweep](ui/crossfire-datalinks-compact-sweep.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-datalinks-compact-sweep.json)

The original Alien Crossfire Advanced, Warning and Automation route
adds eighteen checkpoints and 43 checkbox rows across four pages.
At 800×600, the native Warning More and Back registration is partly
covered by the HUD. The original label and two visible fill bands
remain measurable, and both clicks work. The facility-warning draft
persists across tabs and Cancel discards it. OK clears its native bit,
and a second OK restores it. The index records 633 viewport rectangles
and 166 native logical rectangles for this route.
[Alien Crossfire compact Advanced Preferences](ui/crossfire-advanced-preferences.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-advanced-preferences.json)

The original Heavy Transport comparison adds three cases and 76 measured
layouts with 2,578 rectangles. The installed rules withhold Heavy
Transport. Two private fixtures use the same one-field prerequisite
change and author the same original Foil with the ability. Its original
quote rises from 24 to 32 minerals. The stock carrier takes two Scouts
and leaves the third at the dock. Heavy Transport carries all three
linked Scouts on the same real northeast move to (20,66). The trace
measures the picker, original boarding control, shortcut and cargo HUD.
[Original Heavy Transport contract](state_trace/design-workshop-heavy-transport.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-heavy-transport.json)

The original Hive Laser Artillery pair adds six checkpoints. Both cases
use the same declared private design and capture an ordinary opponent
turn. With the Scout at (3,3), the gun issues six option-1 battle calls,
each returning zero, and holds at (1,5). With the Scout at (2,6), the
gun makes one option-0 call and returns to its capital at (1,3). Both
original defenders stay healthy. The trace measures the city, year and
turn glyphs and verifies every faction and actor through MY2102.
[Original Hive artillery contract](state_trace/ai-hive-artillery-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-artillery.json)

The original Alien Crossfire Workshop at 800×600 adds eleven checkpoints,
731 viewport rectangles, 234 native client and 234 local rectangles.
The trace covers its tour, action controls, six cards and twenty visible
Weapon picker regions. Hover highlights Colony Module in the fourth
row and third column. The original changes the native weapon from 0
to 17 and shows Colony Pod at 24 minerals. Cancel and reopening restore
the Scout Infantry draft and its 8-mineral quote.
[Alien Crossfire compact Workshop contract](ui/crossfire-workshop-viewport.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-workshop-viewport.json)

The original Alien Crossfire city at 800×600 adds ten checkpoints,
463 viewport rectangles, 98 native logical rectangles and fourteen actor
points. Enter opens the city. Resource, Support and Psych display their
original content and native tab values 0, 2 and 1. Queue shows fifteen
slots with five projects. Left changes focus from Colony Pod to Scout
Patrol, and Cancel restores the city with its eight waiting rows empty.
OK returns to the map with the original Formers project at nine minerals.
[Alien Crossfire compact city contract](ui/crossfire-city-viewport.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-city-viewport.json)

The original compact Workshop component route adds fourteen checkpoints,
1,052 viewport rectangles, 241 native client and 241 local rectangles.
Chassis, Shielding and Reactor show nine, fourteen and four measured
card frames. The first Special Ability choice shows No Special Ability.
The second card opens the original Chief Engineer Neural Grafting
warning with its illustration, text and OK. Each input returns to the
same native draft after Escape, and Done returns to the map.
[Alien Crossfire compact Workshop components](ui/crossfire-workshop-components.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-workshop-components.json)

The original 800×600 queue editing route adds eighteen checkpoints,
669 viewport rectangles and sixty native logical rectangles. Insert
and Delete immediately change the waiting list. Cancel restores the
previous list, while OK retains the edit. The first Insert clears the
native Governor active bit. Cancel keeps that bit clear while the city
button still paints selected. The later OK refreshes the style, and the
map shows Formers without the Governor prefix. The active project, nine
minerals and the other six cities retain their recorded state.
[Alien Crossfire compact queue editing](ui/crossfire-city-queue.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-city-queue.json)

The original Nerve Gas Pods forecast adds three cases, 33 measured
layouts and 1,138 rectangles. The Workshop applies the ability to the
same eight-mineral Scout recipe. The original tactical choice opens
before movement, and the conventional choice and stock contrast show
12:7. The armed choice shows 18:7 and paints its +50% bonus. Calling off
each attack restores movement, preserves both units and shows the
original queued Communications Officer prompt.
[Original Nerve Gas Pods forecast contract](state_trace/design-workshop-nerve-gas.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-nerve-gas.json)

The original Pirates Transport Foil pair adds six checkpoints and
measures all-player state, map controls and native ship coordinates.
The ordinary AI retains the Scout and Foil at Safe Haven in the port
case. From the declared offshore tile (1,75), the original Foil crosses
(39,75) and reaches Port Svensgaard at (37,75). Both cases retain the
Scout at Safe Haven with no observed boarding. The route's named
tile records include contours. The outside checksum covers the other
projected native fields after a boot-varying contour byte was isolated.
[Original Pirates Transport Foil contract](state_trace/ai-pirate-transport-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-pirate-transport.json)

The original compact Workshop naming routes add 21 checkpoints.
Rename selects the default Scout Infantry text and measures the typed
name and insertion caret. The first Cancel rolls back the text. OK
updates the original draft and the outer Cancel restores it. Attempting
Apply on the renamed intrinsic recipe opens the Operations Director
warning. OK selects the stock Scout Patrol slot 2.
[Alien Crossfire compact Workshop rename](ui/crossfire-workshop-rename.md) ·
[Rename observations](ui/observations/smacx-gog-2.0-crossfire-workshop-rename.json) ·
[Original intrinsic Apply warning](ui/crossfire-workshop-duplicate-apply.md) ·
[Apply observations](ui/observations/smacx-gog-2.0-crossfire-workshop-duplicate-apply.json)

The original Alien Crossfire Hurry route at 800×600 adds sixteen
checkpoints, 169 viewport rectangles and 28 actor points. The city
quotes 32 energy with 11 available and opens the original partial
payment field. Cancel leaves 11 energy and nine minerals. Confirming
ten credits leaves one and raises minerals to eleven. The Formers
estimate changes from seven to five turns and rival treasuries retain
their observed values.
[Alien Crossfire compact Hurry](ui/crossfire-city-hurry.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-city-hurry.json)

The original Alien Crossfire Headquarters at 800×600 adds twelve
checkpoints and 388 viewport rectangles. All seven icons match the
Classic locations. Each activates its original Gaian report and
measures the Datalinks and Close footer. The route samples eleven
energy reserves, Centauri Ecology, Gaia's Landing operations and a
score of two. All seven factions retain their native actor and treasury
state through the original close and return to the map.
[Alien Crossfire compact Headquarters reports](ui/crossfire-report-icons.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-report-icons.json)

The original Show Base Names restart adds twelve checkpoints, 216
viewport rectangles and sixty native rectangles. OK hides both map
captions. The original Quit confirmation exits the old process. Its
fresh title retains the native setting off. Starting the same seeded
game returns the setting to on and restores both map caption locations.
Reopening the original Map Preferences confirms the restored checkmark.
[Alien Crossfire compact preference restart](ui/crossfire-preferences-restart.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-preferences-restart.json)

The original compact Workshop roster and presets add fourteen checkpoints
and 1,101 rendered rectangles. Each of two Right clicks shifts one cell.
The first Left keeps the observed cells in place and the second shifts
one cell back. The original Formers draft quotes sixteen minerals.
Transport opens a technology warning, and Garrison changes the preview to
Scout Infantry at eight. Cancel and reopen restore the opening draft.
Two private first-tour pointer frames show different bounds. That
animation remains open while the static route repeats exactly.
[Alien Crossfire compact roster and presets](ui/crossfire-workshop-roster.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-workshop-roster.json)

The original Pirates cargo release adds six checkpoints. At Safe
Haven, the Foil releases the Scout on the same tile. From the declared
offshore fixture, the Foil carries the Scout to (2,74), releases it,
and the Scout takes its own action to land at (3,73). The trace observes
the original native location, order and link writes at each stage.
The seven-player world and measured Gaian HUD retain their observed
scope while the cargo moves outside the viewport.
[Original Pirates cargo release](state_trace/ai-pirate-boarded-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-pirate-boarded.json)

The original compact Laboratory, Base Operations and Datalinks route
adds nineteen checkpoints and 905 viewport rectangles. Laboratory
Bases displays Gaia's Landing lab output with the Biogenetics card.
Base Operations exposes Citizens, Garrison and eight Best Bases
rankings. Laboratory Datalinks opens Biogenetics. The original Gene
Splicing link and Back change the native article from 0 to 49 to 0,
and list top from 0 to 14 to 11. Exit restores Laboratory Technology
selection and Close returns to MY2101 with the same observed world.
[Alien Crossfire compact report navigation](ui/crossfire-report-navigation.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-report-navigation.json)

The original compact Save and cold Load adds seventeen checkpoints,
252 viewport rectangles, sixty native logical rectangles and fourteen
actor points. Save writes the named original file and Quit closes the
process. Cold Load selects the file, shows the original difficulty,
leader and year, and restores the measured seven-player world. Show
Base Names stays off on the restored map and in its reopened preference.
The saved bytes remain in the private capture throughout.
[Alien Crossfire compact Save and cold Load](ui/crossfire-compact-save-restart.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-compact-save-restart.json)

The original Hive Supply Crawler comparison adds twelve checkpoints.
Both routes move the original stock unit through (3,3) to (5,3)
and issue the nutrient convoy order. At MY2105 the Hive capital
has adjusted nutrient intake eight with the declared home assignment
and five without one. Surplus and stock are six and fifteen, or three
and twelve. Raw nutrient intake, mineral stock, worked tiles, native
actor positions and the other factions match the recorded scope.
[Original Hive Supply Crawler convoy](state_trace/ai-supply-crawler-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-supply-crawler.json)

The original compact World and Detail Map route adds eleven checkpoints.
It locates both original toolbar tooltips, the shared pane, viewport
anchors and the native camera. The original starts without a painted
overview frame. World clicks move the camera to (19,33) and (25,65).
C restores the camera fields and the same click in Detail keeps them
fixed. The trace measures 140 viewport rectangles, 77 native rectangles
and all original actor and camera coordinate points in the route.
[Alien Crossfire compact minimap](ui/crossfire-minimap-viewport.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-minimap-viewport.json)

The original compact city Rename route adds twelve checkpoints, 314
viewport rectangles, seventy native logical rectangles and fourteen
actor points. The Chief Librarian dialog shows the original selected
name and the entered name's insertion caret. Cancel retains Gaia's
Landing. The second edit and OK store Trace Port, which appears on
the city and map. Original production, nine minerals and the queues
remain in the recorded native scope.
[Alien Crossfire compact city Rename](ui/crossfire-city-rename.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-city-rename.json)

The original compact Workshop Upgrade route adds 27 checkpoints and
1,014 painted rectangles. The original first builds Laser Infantry
in slot 66. Its Upgrade quote shows forty credits. Cancel preserves
the unit, designs and treasury. The original focus moves through No
and Yes. Confirmation changes the treasury from 112 to 72 and moves
the same unit and the active project to slot 65. The native locations,
Workshop usage display, and city project are measured independently.
[Alien Crossfire compact Workshop Upgrade](ui/crossfire-workshop-upgrade.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-workshop-upgrade.json)

The original compact Alien Crossfire Social Engineering route adds
thirteen checkpoints, 1,097 painted viewport rectangles, 504 registered
client and local rectangles and fourteen native actor points. The tour,
four policy rows, ten painted society ratings, effects, three allocation
controls and footer are measured. Cancel restores the original 50/0/50
rates and retains the Labs lock. Reset also shows 50/0/50. The next Psych
increase displays 30/20/50. OK keeps those rates through reopening.
Native allocations, lock bits, draft ratings and original paint are sampled
independently, with all seven players' allocation values and actor state.
[Alien Crossfire compact Social Engineering](ui/crossfire-social-viewport.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-social-viewport.json)

The original compact Workshop Upgrade shortfall adds eleven checkpoints,
377 viewport rectangles, 84 native and local rectangles and 164 actor
points. In the matched setup without the declared 100-credit bonus, the
original quotes forty credits while the treasury holds twelve. The notice
has one OK response. Down leaves it in place, and Return and a later OK
click each dismiss it. The existing unit, designs, active project and
queues stay in their observed state. The city still offers both tested
designs.
[Alien Crossfire compact Workshop shortfall](ui/crossfire-workshop-upgrade-insufficient.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-workshop-upgrade-insufficient.json)

The original Hive Crawler mineral convoy adds seven checkpoints. A
declared tile change on arrival at (5,3) preserves the Farm and adds a
Mine and mineral bonus in place of the nutrient bonus. The original AI
writes order 3. The action's return also reads native resource selector
1, independently corroborated through the original human Convoy
dialog. The next upkeep records adjusted mineral intake and surplus of
six and stock of twenty. The prior matched nutrient route has three
and seventeen. The capture samples all seven factions and the Gaian
HUD while the Crawler remains offscreen.
[Original Hive Crawler mineral convoy](state_trace/ai-crawler-minerals-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-crawler-minerals.json)

The original compact Map zoom and viewport pick adds twelve
checkpoints and 325 painted rectangles. The Map submenu records all
six zoom rows and their shortcut glyphs. The relative Zoom In and
Out clicks close the submenu and keep its parent open. Clicks and
shortcuts sample native zoom 2, 0 and -2, with corresponding tile
pitches and the moving Scout highlight and city caption. Clicking the
empty east tile centers (21,67) while the world stays fixed.
Backspace changes to View mode and C restores (19,67), with lit
view-cursor bounds at both positions.
[Alien Crossfire compact Map zoom and pick](ui/crossfire-map-zoom.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-map-zoom.json)

The original compact Standard and Full Zoom route adds thirteen
checkpoints, 642 viewport rectangles, thirteen native rectangles and
69 location points. Standard In sets zoom 0, Standard Out sets -6,
Full In sets 16 and Full Out sets -14. At Full Out, an 8×4 tile pitch
produces a small centered grid and a 4×4 green square. The
normal city name and unit highlight disappear. Standard In restores
the original camera fields and both anchors. Each command keeps the
parent menu open and the seven factions' observed state stays fixed.
[Alien Crossfire compact zoom presets](ui/crossfire-map-zoom-presets.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-map-zoom-presets.json)

The original Hive Crawler energy convoy adds seven checkpoints. A
declared Solar Collector and energy bonus on the existing route
produce a genuine energy convoy on (5,3). The original action returns
with selector 2, corroborated through the human Convoy dialog.
At MY2105 adjusted energy intake is four rather than the one observed
in the earlier nutrient and mineral paths. The Hive treasury has
thirteen credits and accumulated research three. The previous routes
have eleven and two. The trace observes all seven factions and the
painted Gaian HUD while the Crawler stays offscreen.
[Original Hive Crawler energy convoy](state_trace/ai-crawler-energy-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-crawler-energy.json)

The location index now exposes the original Hunter-Seeker editor
warning and consent OK positions and the Edit Base control before
and after installation. It also exposes both sides of the original
Pact and Battle Plans map-share records, with 21 tile points per
faction in each case. These locations use the existing repeat-verified
source observations.
[Original location index](original_locations.py) ·
[Hunter-Seeker observations](state_trace/observations/smacx-gog-2.0-ai-hive-probe-hunter-seeker.json) ·
[Pact observations](state_trace/observations/smacx-gog-2.0-ai-hive-gift-pact.json) ·
[Battle Plans observations](state_trace/observations/smacx-gog-2.0-ai-hive-battle-plans.json)

The original compact Politics route adds thirteen checkpoints,
981 painted rectangles, 464 native and local rectangles and 182 actor
points. The declared Doctrine: Loyalty source enables Police State.
An original selection covers the Politics heading with a measured
three-line tooltip. Draft Efficiency is red and Support and Police
are green. Reset and Cancel restore the draft. OK sets the pending
model. Holding the ready unit advances to MY2102, activates Police
State and restores the rating values to dark ink. The seven-faction
world records ordinary rival allocation changes in the same turn.
[Alien Crossfire compact Politics](ui/crossfire-social-politics-viewport.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-social-politics-viewport.json)

The original compact Workshop Obsolete route adds 24 checkpoints,
1,048 viewport rectangles, 224 registered client and local rectangles
and 360 actor points. Marking Laser Infantry hides the active project
from City Change, which loses the white focus outline. The city and
unit still use slot 66. The flag remains set through Workshop reopen.
Selecting the marked card restores the draft. Apply preserves the
flag and shifts the card. A second Obsolete click restores the design
to the seven original city choices and focus. Private samples preserve
different red banner visibility sequences and its visible bounds.
[Alien Crossfire compact Workshop Obsolete](ui/crossfire-workshop-obsolete.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-workshop-obsolete.json)

The original compact in-game menu route adds sixteen checkpoints
and 992 800×600 painted rectangles. The nine cascades show 211 row
slots, 170 command captions, 136 shortcuts and 41 separators. Four
panels reach the top edge. The Help highlight moves from Index to
General Concepts, then disappears when the pointer leaves. Escape
dismisses the child while its parent remains. The renderer's menu,
camera and all seven factions are measured separately throughout.
[Alien Crossfire compact in-game menus](ui/crossfire-ingame-menu-viewport.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-ingame-menu-viewport.json)

The original Hive Crawler energy bonus removal adds twenty
checkpoints across two matched scenarios. A declared change removes
the bonus after the first settled energy convoy and keeps the Farm
and Solar Collector. The Crawler stays at (5,3) on order 3 and
selector 2 through MY2107. The 74 observed native events match the
unchanged control. Adjusted energy intake falls from four to two.
Control intake stays four. By MY2107 the changed route has fifteen
credits and five accumulated research, versus seventeen and seven.
All seven original factions and the Gaian HUD remain in the trace.
[Original Hive Crawler energy bonus comparison](state_trace/ai-crawler-resource-loss-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-crawler-resource-loss.json)

The original compact Workshop Tour adds 30 checkpoints across
completion and early End Tour. The original guide moves from left
to right in the viewport. Three of its seventeen lessons reach
the top edge, with independently measured button and line bounds.
The last Continue and first-page End Tour both return to the same
stock draft. Done and reopen lead straight to the editor. The trace
holds all seven factions and records 579 painted rectangles, 480
native and local rectangles, and 420 actor locations.
[Alien Crossfire compact Workshop Tour](ui/crossfire-workshop-tour.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-workshop-tour.json)

The original compact Workshop Retire adds thirteen checkpoints,
552 painted rectangles, 112 native and local rectangles, and 188
actor locations. The decline preserves the original design and unit.
Confirm disbands Laser Infantry unit 7, removes design 66 and changes
the active project to Stockpile Energy at signed ID -69. The original
Done advances to MY2103 after the removal. City Change offers six designs
or projects and focuses Stockpile Energy at positive offer ID 69.
Reopening the Workshop shows the blank slot 66 draft and a roster
without Laser Infantry.
[Alien Crossfire compact Workshop Retire](ui/crossfire-workshop-retirement.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-workshop-retirement.json)

The original AI design lifecycle adds ten checkpoints and 44 native
events. Original setup creates Morgan's Synthmetal Sentinels at
slot 256 and the Spartan Scout Rover at slot 320. Morgan Base selects
the Sentinels in MY2103 and retains them on reevaluation. The original
produces the new Morgan unit in slot 9 at (37,53) in MY2109. The
University's Applied Physics proposal returns the existing Scout Patrol
and leaves its registry unchanged. The trace covers all seven factions,
25 active designs, city queues, native units and measured Gaian HUD
positions. Morgan's new unit is outside the rendered viewport.
[Original AI unit design](state_trace/ai-original-unit-design-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-original-unit-design.json)

The original compact Citizen chooser adds eighteen checkpoints,
570 painted rectangles, 112 registered rectangles and fourteen actor
points. The Doctor starts focused with +2 Psych. Up and a separate
mouse selection move the original paint to Worker. Cancel restores
the Doctor. Mouse OK and, with the Governor disabled, Return both
close the chooser with the Doctor retained in the seeded arid city.
The observed stock, worked mask, queues and seven-player world stay
fixed. The final map restores the city and painted Formers caption.
[Alien Crossfire compact Citizen chooser](ui/crossfire-city-citizen.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-city-citizen.json)

The original compact Scenario Editor adds 28 checkpoints and
857 viewport rectangles. Declining the score warning preserves
editor flags 0x00. Accepting sets 0xE0 and exposes the foreign
U.N. Headquarters caption. Edit Base opens the mineral draft and
Secret Project picker. Cancel retains nine minerals and all 64
project assignments after the observed draft and focus moves.
Ctrl+K deactivates to 0x20, removing both the foreign caption and
the Edit Base control on return. All seven factions, queues,
facilities, treasuries and the camera are guarded throughout.
[Alien Crossfire compact Scenario Editor](ui/crossfire-scenario-editor-viewport.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-scenario-editor-viewport.json)

The original University design-unlock comparison adds ten
checkpoints across two scenarios. Granting Applied Physics at
startup adds one genuine University design proposal. It returns
stock Scout Patrol. All 25 active designs and the University
city's stock project and later Colony Pod match the control.
The University's next research changes to Social Psych. The
recorder retains the original proposal arguments, all seven
factions, city queues and measured Gaian HUD.
[Original University design unlock](state_trace/ai-unit-design-unlock-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-unit-design-unlock.json)

The original compact Edit Minerals confirmation adds 27
checkpoints and 811 viewport rectangles. Typed 12 leaves native stock
at nine until the measured OK. Confirmation stores twelve and changes
the Formers estimate from seven to four. Deactivation and a fresh
city opening retain the edited value. The original Turn Complete
warning allows a later ordinary turn. MY2102 shows thirteen minerals,
three turns and twelve credits. Its observed rival movements,
production changes and University research remain in the trace.
[Alien Crossfire compact Edit Minerals confirmation](ui/crossfire-scenario-mineral-apply.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-scenario-mineral-apply.json)

The original compact Social Engineering Tour adds 34 checkpoints
across all 21 lessons and early End Tour. It measures the changing
window widths and positions, every message line, the original controls
and the sampled green pointer on each page. The third lesson locates
the guide at [462,69,788,160] and the pointer at [624,164,676,499].
Both exits restore the full panel and the seven factions retain their
observed allocations and native world. The two routes add 800 viewport
rectangles and 1,568 registered rectangles.
[Alien Crossfire compact Social Engineering Tour](ui/crossfire-social-tour.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-social-tour.json)

The original compact individual Upgrade adds sixteen checkpoints,
511 viewport rectangles, 28 native rectangles and 224 actor points.
The map action offers three destinations. Canceling the picker and
declining the separate quote each preserve the observed world. The
50-credit Laser Squad confirmation changes Scout 0 in place from
slot 2 to slot 65, spends three movement units and leaves 61 credits
at MY2101. The original next year restores one ready move and has
62 credits. The unit guide and the new map HUD use measured locations.
[Alien Crossfire compact individual Upgrade](ui/crossfire-individual-upgrade.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-individual-upgrade.json)

The original compact Secret Project confirmation adds 37
checkpoints and 1,188 viewport rectangles. The location picker lists
two status choices and all seven named cities. Two Down inputs
move from Reset to Gaia's Landing. The measured OK assigns only The
Weather Paradigm's slot to base 0 at (19,67). Facilities paints the
project name. Reopening the project list shows Gaia's Landing while
its location dialog still focuses Reset. Cancel and editor
deactivation preserve the native assignment and the city label.
[Alien Crossfire compact Secret Project confirmation](ui/crossfire-scenario-project-apply.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-scenario-project-apply.json)

The original compact Workshop pointer route adds eighteen sampled
rectangles across the offer and seventeen lessons. The guide points
to different controls as the note moves. The recorder measures the
connected original stroke against the restored editor. For the
sixteenth lesson the visible bounds are [574,330,616,473].
Original frames without the stroke and variable pixel counts stay
in the private receipts. The public bounds match in two independent
original sessions.
[Alien Crossfire compact Workshop guide pointers](ui/crossfire-workshop-tour-pointers.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-workshop-tour-pointers.json)

The original Spartan Rover lifecycle adds 24 checkpoints and 56
native events. Sparta Command selects its startup Scout Rover design
in MY2103. Original Applied Physics prompts the AI to create its
armed Recon Rover design and keep the current Scout production.
MY2119 produces the new Scout Rover at (32,20), then selects Colony
Pod. The new unit stays at the capital on its first action. The
older Rover moves through (36,24) and (38,24). The trace records
original native design, queue and actor locations alongside the
visible Gaian HUD and four intervening dialogs.
[Original Spartan Rover lifecycle](state_trace/ai-spartan-rover-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-spartan-rover.json)

The original compact individual Upgrade shortfall adds nineteen
checkpoints, 565 viewport rectangles, 28 native rectangles and 266
actor points. The matched source leaves eleven credits available.
All three chooser rows remain selectable. Each opens the original
single-OK shortfall with its displayed price of 30, 50 or 30 credits.
Down leaves the notice in place. The measured OK and Return return
to the original game without changing Scout 0, the ready move,
any of the seven treasuries, or the observed world and designs.
[Alien Crossfire compact individual Upgrade shortfall](ui/crossfire-individual-upgrade-shortfall.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-individual-upgrade-shortfall.json)

The original compact Secret Project location-status route adds 56
checkpoints and 1,958 painted rectangles. The Weather Paradigm
assignment changes from Gaia's Landing to Available by Reset and
to Destroyed by Set to destroyed. Each confirmed removal clears
the city Facilities label. Selecting Gaia's Landing restores that
label from either state. The remaining 63 project assignments and
complete guarded seven-faction state stay fixed.
[Alien Crossfire compact Secret Project statuses](ui/crossfire-scenario-project-status.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-scenario-project-status.json)

The original compact field Upgrade adds 14 checkpoints and 468
painted rectangles. Both Ctrl+U and the visible Action menu open
the same chooser for the Scout at (21,67). Confirming the 50-credit
Laser Squad changes the same unit from slot 2 to slot 65, leaves 62
credits and spends its move in MY2102. It regains a move in MY2103.
The tutorial leader and Close control appear on the right and the
original map returns with the same unit at (21,67).
[Alien Crossfire compact field Upgrade](ui/crossfire-individual-upgrade-field.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-individual-upgrade-field.json)

The original compact map context route adds 18 checkpoints and 385
painted rectangles. Capital, Scout, near-east, far-east and western
clicks open differently placed or populated menus. At the far-east
input the popup opens to the left. The capital's Zoom to Base opens
the measured city and tutorial. The near-east Action highlight leads
to the 23-row Action menu. Move Cursor to Here shifts the camera to
(21,67), where the lit stroke and HUD coordinate are measured while
the Scout remains at (19,67).
[Alien Crossfire compact map context menus](ui/crossfire-map-context-viewport.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-map-context-viewport.json)

The original Spartan Recon Rover follow-through adds 22 checkpoints and
42 native events through MY2138. It locates the intervening Gaian proposal
dialog and the actual No confirmation. Sparta Command's two selector
calls return Colony Pod at one and nineteen stockpiled minerals.
Nineteen production calls increase that stock. The armed Recon Rover
design remains registered and the two Spartan actors retain Scout Rover.
Their end positions are (28,30) and (32,20), outside the painted Gaian
view. The scoped native watch also records its upgrade and allocator
call counts across these turns.
[Original Spartan Recon Rover follow-through](state_trace/ai-spartan-recon-use-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-spartan-recon-use.json)

The original compact square inspection and Move Unit to Here route
adds nine checkpoints and 237 painted rectangles. Inspecting (21,67)
paints the 212 m elevation and clears lower-left unit detail while
Scout 0 stays at (19,67). Inspecting the capital restores its 236 m
elevation and Scout details. The actual move commands send the same
Scout east and home by MY2103. The camera stays on (19,67) and all
faction actors and treasuries are captured after each advance.
[Alien Crossfire compact map context commands](ui/crossfire-map-context-commands.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-map-context-commands.json)

The original compact Workshop named-design route adds 27
checkpoints and 1,063 painted rectangles. The name confirmation
accepts a draft called Ray Scout. Workshop Cancel discards it.
On the matched Done branch, Done commits slot 66 without Apply.
Choose Production offers Ray Scout at three turns, and selected
City Change and Workshop roster rows show its saved recipe. The
original name box, caret and focus controls have measured bounds.
[Alien Crossfire compact Workshop named design](ui/crossfire-workshop-named-done-cancel.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-workshop-named-done-cancel.json)

The original compact Hive Commlink route adds ten checkpoints,
298 painted rectangles, 88 native viewport rectangles and 38
parent-local rectangles. The contact panel reaches x800 and the
negotiation portrait reaches y0. The original treaty refusal
highlight moves to its second row while native Profile focus stays
fixed. The verified refusal preserves the Truce with no Treaty.
Nine native checkpoints agree with the wider trace across all
seven factions and 56 relationship slots.
[Alien Crossfire compact Hive Commlink](ui/crossfire-commlink-viewport.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-commlink-viewport.json)

The original Spartan Colony Pod stock route adds five public
checkpoints and 62 native events through MY2168. Thirty production
calls increase the sole Spartan city's mineral stock from 19 to 49.
Population stays at one and stored nutrients stay at zero at each
public checkpoint. The final selector chooses Colony Pod again.
The scoped observer sees no Spartan allocation or upgrade during
this interval. Each checkpoint records the locations of both
Scout Rovers and the sole Spartan city. Full live tile censuses
agree with the stored baseline and exact native changes. The
reason for the stalled production remains open.
[Original Spartan Colony Pod stock](state_trace/ai-spartan-expansion-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-spartan-expansion.json)

The original compact capital map context adds two production and
Hurry cases with 29 checkpoints and 583 painted rectangles. The
top-edge picker focuses Colony Pod and Cancel preserves Formers.
The original confirms a zero payment with 11 credits and nine minerals
unchanged. A second partial attempt in MY2101 opens the one-payment
notice. In the paired route, Cancel of a seven-credit draft leaves
the next attempt available. Confirming ten credits leaves one credit
and 11 minerals. The input field, caret and dialog controls are located.
[Alien Crossfire compact map production and Hurry](ui/crossfire-map-production.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-map-production.json)

The original compact Council election adds nine checkpoints and 232
painted rectangles. All seven seats are visible while the registered
board extends 22 pixels past the viewport's right edge. The candidate
highlight moves from Abstain to Deirdre. Lal wins the original vote
and the result OK restores the six-row Commlink. Eight full native
checkpoints match the 1024×768 source. Candidate focus is observed
from paint and the Council's native board stays mounted during it.
[Alien Crossfire compact Council election](ui/crossfire-council-viewport.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-council-viewport.json)

The original compact named-design cold Load adds 19 checkpoints and
403 painted rectangles. Original Save writes the named design,
normal Quit ends the process and a fresh original reaches Load.
Ray Scout and the full guarded world are restored by the original
summary. Workshop reopens the named slot 66 and City Change again
offers the same recipe at three turns. The keyboard and measured
file controls, filename selection and load summary are captured.
[Alien Crossfire compact named-design cold Load](ui/crossfire-workshop-named-save.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-workshop-named-save.json)

The original compact destination and home-order route adds 21
checkpoints and 561 painted rectangles. Go to Base and Group Go
to both expose Gaia's Landing and their original sort controls.
Both minimap previews alternate between the same two measured
marker rectangles. Sort Size adds the city size to the row.
Actual Set Home Base associates the Scout with Gaia's Landing.
After the east move, Ctrl+H returns the same unit to the home tile.
[Alien Crossfire compact destination and home orders](ui/crossfire-ordered-travel.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-ordered-travel.json)

The original compact Scout first contact adds seven checkpoints
and 92 painted rectangles. Actual movement reveals the Hive
Scout and opens Channel 4. Down moves focus to Close the Channel.
Return settles in MY2102 and writes the original bilateral contact.
Commlink shows Yang with Truce. The first four guarded native
snapshots match the wide source, which records a distinct calendar
boundary on the later route. All original actors remain traceable.
[Alien Crossfire compact first contact](ui/crossfire-first-contact-viewport.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-first-contact-viewport.json)

The original compact production Help and Workshop scroll route
adds 15 checkpoints and 1,089 painted rectangles. City Change
Help opens Workshop on the focused Ray Scout or Scout Patrol.
The original grounds the titles Examining Previous Design and
Examining Basic Unit in the actual draft slots. Scrolling Weapon
moves the thumb and reveals another row while the draft retains
Laser. Escape returns to Workshop and Cancel restores City
Change on Colony Pod. A real pointer hover anchors the sample
after the initial highlight varied across exploratory runs.
[Alien Crossfire compact design Help and scrolling](ui/crossfire-workshop-context-help.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-workshop-context-help.json)

The separate original Spartan population fixture adds six
checkpoints, 13 native call edges and ten painted warning
rectangles. Actual No dismisses the editor warning, then the
declared fixture changes one population byte from one to two.
The first ordinary original production returns zero at size
two and 49 minerals. Original growth then lowers size to one.
On the next turn the original compares 50 stored minerals to
a requirement of 33 and production returns zero. Colony Pod
stays active through MY2170. All seven factions and both
Spartan Scout positions are captured. The completion gate
remains open beyond the observed comparison.
[Original Spartan population fixture](state_trace/ai-spartan-colony-population-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-spartan-colony-population.json)

The original Classic compact map context route adds 12
checkpoints and 381 painted rectangles. The two eastern menus
open to the left. The active and other rover menus differ by
the Action row. The Bunker 118 context opens its Resource
view through Zoom to Base, and measured OK restores the map.
The full original scenario records seven faction slots, six
cities and nine units during every action.
[Original Classic compact map contexts](ui/classic-map-context-viewport.md) ·
[Original observations](ui/observations/smac-gog-2.0-classic-map-context-viewport.json)

The original Classic native camera route adds six checkpoints
and 139 painted rectangles. Zoom changes native pitch from
96×48 to 112×56 while retaining target (28,22). The return
restores the camera and records the small minimap water paint
change. Move Cursor to Here selects (32,20) and shows the
Ocean Shelf, depth and Minerals Bonus. The lit view cursor,
minimap outline and Bunker 118 glyphs are measured separately.
[Original Classic compact camera](ui/classic-map-camera.md) ·
[Original observations](ui/observations/smac-gog-2.0-classic-map-camera.json)

The original Classic compact Workshop commit route adds 23
checkpoints and 1,485 painted rectangles. Applying the Colony
Module draft selects the stock Colony Pod. Actual Done and
the paired Cancel preserve Scout Patrol until City Change OK
commits Colony Pod at Bunker 118. The city estimate changes
from nine to 27 turns. The original actors, stocks and queues
are guarded through the change.
[Original Classic compact Workshop production](ui/classic-workshop-compact-stock-commit.md) ·
[Original observations](ui/observations/smac-gog-classic-workshop-compact-stock-commit.json)

The original Classic compact Dogpile route adds 31
checkpoints and 575 viewport rectangles. A real Hive turn
handoff mounts a Spartan shield with its password field, OK
and a masked Mission Year 0. Acknowledging it restores the
active Spartan MY2251 scene and measured objective review.
Native boundaries capture all seven factions, 21 bases,
64 vehicles and 2,048 tiles, including verified unit homes.
[Original Classic compact Dogpile handoff](ui/classic-hotseat-dogpile-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-hotseat-dogpile-viewport.json)

The original Classic compact Gamma route adds 21 checkpoints
and 661 painted rectangles. Four Preferences tabs expose
checkbox state and all four audio sliders. Confirming
1.010000 applies a brighter palette and the next dialog
shows 1.000000. Confirming 1.020000 applies a second measured
palette and reopens at 1.010000. The following lower OK
restores the initial RGB and reopened 1.000000. The original
value, controls, gray samples and applied RGB have locations.
[Original Classic compact Gamma](ui/classic-preferences-compact-gamma.md) ·
[Original observations](ui/observations/smac-gog-2.0-classic-preferences-compact-gamma.json)

The original Classic compact protected Hive reload adds
23 checkpoints and 611 viewport rectangles. The original
wrong verification selects eight masked glyphs on the
covered screen. An actual private save and fresh original
reload reproduces the masked challenge. Correct verification
restores the same Hive MY2251 map, 449 credits and Probe
Team at (20,42). The covered rejection and active maps keep
the guarded original native state across all seven factions.
[Original Classic compact protected reload](ui/classic-hotseat-password-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-hotseat-password-viewport.json)

The original Classic compact Workshop preview adds 11
checkpoints and 613 painted rectangles. Three original
Scout Patrol pose rectangles recur in order during the
opening no-input window. The edited Colony Pod preview
holds a stationary five-second tail and the two captured
sessions settle on different poses. The orbit decoration
has matching measured bounds. The route guards the native
city project, all factions, bases and actors.
[Original Classic compact Workshop preview](ui/classic-workshop-preview-locations.md) ·
[Original observations](ui/observations/smac-gog-classic-workshop-preview-locations.json)

The original Classic compact Warning and Map Preferences
adds 13 checkpoints and 378 painted rectangles. More and Back
expose all 17 Warning checkboxes. The original Show Base Names
checkbox paints different bounds in its checked and cleared states.
Cancel preserves the original map captions. Confirming the cleared
option hides three city names and two production captions. Turning
it back on restores their measured positions, and the original
native world and camera remain fixed.
[Original Classic compact Warning and Map Preferences](ui/classic-compact-map-preferences.md) ·
[Original observations](ui/observations/smac-gog-2.0-classic-compact-map-preferences.json)

The original Spartan Colony Pod completion-gate follow-through adds
nine all-player checkpoints and 60 native edges. With stock at 50 and
51 minerals against the requirement of 33, the original reads the
selected design class, population one, an owner-relative value and the
AI-owner mask before returning through the size-one path. No mineral
debit or unit allocation follows. At population two the separately
declared fixture reaches the negative nutrient exit before checking
minerals. Original growth returns population to one, and the next turn
follows the observed size-one path. Size two with nonnegative stored
nutrients remains open.
[Original Spartan completion branches](state_trace/ai-spartan-completion-gate-contract.md) ·
[Stock observations](state_trace/observations/smacx-gog-2.0-ai-spartan-completion-gate-stock.json) ·
[Population observations](state_trace/observations/smacx-gog-2.0-ai-spartan-completion-gate-population.json)

The original Alien Crossfire compact pointer route adds ten
checkpoints with pointer image, hotspot, bitmap origin and
visible bounds. The X server returns a 24×24 image with local
hotspot (3,1). Over Skip Turn, 230 of 272 nontransparent pixels
remain in the visible rectangle ending at the bottom edge.
The hovered HUD Menu tooltip paints a complete frame flush
with the left edge. Original camera, map selection and
all-player state hold through Escape.
[Original Alien Crossfire pointer](ui/crossfire-cursor-viewport.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-cursor-viewport.json)

The original Classic compact Workshop tooltip route adds 24
checkpoints and 683 viewport rectangles. Apply, Done and Cancel
show separate measured tooltips, which replace each other and
clear on departure. The labeled and unlabeled Weapon cells paint
measured hover fills, with no tooltip in the seven sampled frames
per cell. An actual in-place Cancel clears the tooltip on the
returned chooser by the first sampled frame. Bunker 118 keeps
its Scout Patrol project throughout.
[Original Classic compact Workshop tooltips](ui/classic-workshop-compact-tooltips.md) ·
[Original observations](ui/observations/smac-gog-classic-workshop-compact-tooltips.json)

The original Classic compact Planetary Datalinks route adds 13
checkpoints and 1,075 viewport rectangles. The HQ menu opens all
sixteen categories. The technology chart link selects Fusion
Power and scrolls to its list row. Back, the list arrows and a
second history step restore the observed articles and focus.
The inline Probe teams link opens the Probe Team card and its
article scrollbar. Exit returns to the original Conquer world,
with a measured minimap water redraw.
[Original Classic compact Planetary Datalinks](ui/classic-datalinks-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-datalinks-viewport.json)

The original Spartan Colony Pod completion route adds eight
all-player checkpoints and 31 native edges on the unchanged
farm-resource map. In MY2119 Sparta Command spends 33 of 34
minerals at population three and allocates the Pod at (32,20).
Population drops to two. The same native Pod settles at
(32,18), (32,16) and (32,14) on successive rounds through
MY2121, with home and design preserved. The debit and native
actor allocation distinguish completion from the shared scalar
return. Positive completion starting at size two and eventual
founding remain open at this boundary.
[Original Spartan Colony Pod completion](state_trace/ai-spartan-colony-completion-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-spartan-colony-completion.json)

The original Alien Crossfire compact grid route adds nine
checkpoints and 1,853 exact pixel-row rectangles. The Map
cascade shows both controls and measured keyboard captions.
Clicking Toggle Map Grid closes the cascade and leaves the
root Menu open. The HUD Menu button restores the map. The
native bits and paint distinguish all four settings. The
shared map grid contains 1,363 measured pixels, and the red
base grid contains 477 or 473 depending on the map-grid state.
A separately located 379-pixel patch varies near the city
and remains outside the repeat contract.
[Original compact map and base grids](ui/crossfire-map-grid.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-map-grid.json)

The original Alien Crossfire Workshop audio route adds 12
shared checkpoints and 260 viewport rectangles. Two original
paired sessions capture 48 fixed windows. With SFX enabled,
opening Workshop and moving onto Apply, Done or Cancel
produce measurable PCM. Held-pointer controls and subsequent
in-place clicks are quiet throughout the recorded windows.
The same inputs under SFX Off also produce zero PCM. Apply
selects the original stock Scout Patrol and Done or Cancel
returns to the same map and city queue.
[Original Workshop control audio](ui/workshop-control-audio.md) ·
[Original observations](ui/observations/smacx-gog-2.0-workshop-control-audio.json)

The original Classic compact Vehicle Data route adds 26
checkpoints and 1,398 viewport rectangles. It measures the
Scenario Editor enable notice, seven Edit Unit flags, six
buttons and the numeric field focus. Cancel discards damage
05. Confirming changes only the Unity Rover’s damage field
from zero to five, with spent moves staying at three. The
actual change selects the Scout. Picking the original Rover
opens the illustrated damage tutorial and returns to the
yellow 50% bar. The original zero apply and editor
deactivation restore the guarded Conquer actor positions.
[Original Classic compact Vehicle Data](ui/classic-scenario-vehicle-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-scenario-vehicle-viewport.json)

The original Spartan Colony Pod continuation adds eight
all-player checkpoints and 48 native edges. The first Pod
follows 16 observed AI actions through MY2137, reaching
(16,2), (18,2) and (17,3). Eight original vehicle removals
shift its native slot from 18 to 10 without changing its
owner, design or home. The recorded compaction sequence
keeps it distinct from a second Spartan Pod. All seven
cities persist through the observed endpoint, and founding
by the tracked Pod remains open.
[Original Spartan Colony Pod continuation](state_trace/ai-spartan-colony-continuation-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-spartan-colony-continuation.json)

The original Alien Crossfire compact Terrain Survey adds
seven checkpoints and 449 exact changed-paint row rectangles.
The Gaia’s Landing name, its Formers caption and the Scout
highlight disappear. Another survey key and Center keep them
hidden at the same camera. The Flattened Terrain command
restores the measured bounds while Show Base Names stays set.
The camera, actors and all 1,600 native tiles remain guarded.
[Original compact Terrain Survey](ui/crossfire-terrain-survey.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-terrain-survey.json)

The original Classic compact Commlink adds 14 checkpoints
and 428 viewport rectangles. The Hive opens a local negotiation with Santiago. Cancel drops a 10-energy draft
and OK publishes the pending offer. Decline and the pending
amount remain visible after ending and reopening the link.
The actual Hive map returns at MY2251 with 449 energy and
its complete guarded Dogpile world.
[Original Classic compact Commlink](ui/classic-commlink-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-commlink-viewport.json)

The original Workshop Copter route adds 33 checkpoints
and 1,333 viewport rectangles. The Copter chassis clears
the Infantry Drop Pods ability twice. Returning to Infantry
offers Drop Pods again. Applying High Morale creates Trained
Gun Copter at 24 minerals. City Change shows a 15-turn
estimate and 1-1-10. Cancel retains Formers and OK changes
only the first city's project to the new design. Exact
miniature poses and aircraft title paint remain open.
[Original Workshop Copter](ui/design-workshop-copter.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-copter.json)

The original second Spartan Colony Pod adds four all-player
checkpoints and 14 native edges. Sparta Command starts
production at population three, compares 34 minerals to 33
and allocates the second Pod at (32,20). The first Pod
keeps its own actor and position through the allocation.
Production temporarily lowers the city to population two.
The following original growth restores three in the same
turn. The settled size alone would omit that transition.
[Original second Spartan Colony Pod](state_trace/ai-spartan-second-colony-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-spartan-second-colony.json)

The original Alien Crossfire compact Patrol route adds
five checkpoints. It records the transparent X server
cursor, separate yellow game-painted targeting cursor,
original drag arrow and two observed committed dashed
frames. Releasing with Pause at End of Turn off advances
to the same MY2102 world and diplomacy as the earlier
wide Patrol endpoint. The compact camera stays fixed.
[Original compact Patrol](ui/crossfire-compact-patrol.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-compact-patrol.json)

The original Classic compact Hive Security Nexus adds
18 checkpoints and 1,277 viewport rectangles. Scrolling
shows all 11 designs while five filters preserve the
tested Probe Team selection. Select All extends to rows
off screen. The scrollbar clamps at the final observed
AAA Plasma Garrison row. The report's 24 active units
match the Hive roster. The displayed production totals
remain literal report observations.
[Original Classic compact Security Nexus](ui/classic-military-nexus-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-military-nexus-viewport.json)

The original Classic compact citizen route adds 18
checkpoints and 478 viewport rectangles. Cancel keeps
the original Worker. Applying Doctor removes the painted
worked-tile marker and lowers nutrient intake. Reopening
Bunker 118 assigns a Worker with a different marker.
Explicit reassignment after a second Doctor selection
produces another measured marker and mineral surplus.
All original actors and the other five cities stay fixed.
[Original Classic compact citizen assignment](ui/classic-city-citizen-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-city-citizen-viewport.json)

The original Spartan late-unit route adds five all-player
checkpoints and 31 native edges. Six native rounds compare
the queued Laser Squad against its 33-mineral requirement.
Sparta then returns to Synthmetal Garrison, compares 29 to
22, spends 22 and creates the defender at (32,20). Its
first AI action changes native order 24 to 2. A second
action retains order 2 and the same tile alongside the
already present Scout Rover. Both original Pod timelines
and all previous scoped edges remain guarded.
[Original Spartan late-unit production](state_trace/ai-spartan-late-unit-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-spartan-late-unit.json)

Two original Alien Crossfire compact Hold routes add 31
checkpoints. The native signed word starts at ten and
decrements at each year transition before the same Scout
becomes active in MY2111. Two genuine MY2106 Research
dialogs and three skips of another ready unit leave the
same-year word fixed. In the explicit activation route
the Scout becomes active while the word still reads nine.
Ordinary Hold sets zero, and the next timed Hold sets ten.
[Original compact Hold routes](ui/crossfire-hold-ten.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-hold-ten.json)

The original Classic compact Cross brush adds 31
checkpoints. Placing Road affects five measured tiles.
Removal restores their primary item fields and measured
map paint outside the cursor region. Seven secondary words
retain changes. The selected-tile Road caption refreshes
after moving and restoring the cursor. All seven factions
and the measured actor positions stay fixed.
[Original Classic compact Road brush](ui/classic-terrain-brush-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-terrain-brush-viewport.json)

The original authored Copter sortie adds 13 checkpoints.
The original full-price Hurry spends 82 credits and
stocks the actual build. In MY2102 Trained Gun Copter
appears at Gaia’s Landing and flies east to (21,67).
The original next turn keeps its actor, home and tile,
with native damage three and a painted Damaged 30% line.
Movement and the displayed fuel return to their full
values at that boundary.
[Original Copter sortie](ui/design-workshop-copter-sortie.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-copter-sortie.json)

The original Alien Crossfire compact Landmark route adds 19 checkpoints.
The selected map point is (21,67). Cancel closes the naming dialog
without adding a native entry. Creating TRACE RIDGE adds one entry and
an anchored map caption. Reopening measures the selected old text.
Confirming TRACE PEAK updates the same slot and changes the painted
caption at that position. The native map, settlements and units stay fixed.
[Original compact Landmark](ui/crossfire-compact-landmark.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-compact-landmark.json)

The original Classic compact Conquer ending adds 28 checkpoints.
An ordinary turn reaches the MY2170 defeat and its 100-point score.
The trace follows the scoring guide and the Replay controls, including
the terminal MY2169 map and its separate temporary actor table. Selecting
Continue, then selecting and confirming Done, returns to the original
seven-choice title menu with Load Game selected.
[Original compact Conquer ending](ui/classic-conquer-ending-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-conquer-ending-viewport.json)

The original authored Copter recovery adds seven checkpoints. The same
unit returns to Gaia’s Landing at (19,67) at the end of its movement.
Its native damage remains three in MY2104 and reaches zero in MY2105.
The original Research prompt temporarily keeps the previous HUD paint.
After confirmation, the same aircraft flies east with zero damage.
[Original Copter recovery](ui/design-workshop-copter-recovery.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-copter-recovery.json)

The original Hive Gun Penetrator loss adds two all-player checkpoints.
During its second flight the aircraft finishes ten more moves at (1,47).
The native decision compares two elapsed turns against the chassis
limit of two while damage is zero. The original removal call follows
the aircraft-crash message path and the vehicle table drops from eight
to seven. The measured Gaian map shows no crash notice on either sample.
[Original Hive Needlejet fuel loss](state_trace/ai-hive-needlejet-loss-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-needlejet-loss.json)

The original compact Erase Landmark route adds 11 checkpoints.
It measures all 24 rows of the View-mode Map menu, including captions,
shortcuts and separators. The original confirmation opens with No
selected. Confirming No keeps the native slot and the painted caption.
Selecting Yes retains both until confirmation removes them at (21,67).
[Original compact Landmark erasure](ui/crossfire-compact-landmark-erase.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-compact-landmark-erase.json)

The original authored Copter endurance route adds ten checkpoints.
At (21,67), the same aircraft stays away from base, shows full fuel,
and its native damage increases from three to six to nine. The fourth
consecutive year away removes it and clears the selected-unit HUD and
tile marker. The design and city project remain in their original slot.
The shared home-recovery years preserve all other measured world fields.
[Original Copter endurance](ui/design-workshop-copter-endurance.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-copter-endurance.json)

The original Classic compact Conquer victory adds 17 checkpoints. Three
original objectives earn 300 points and Victory adds 100. The terminal
MY2169 Replay draws two measured layers and a temporary actor table.
Confirming Continue returns to the six-city, eight-unit live world and
reopens the original Virgin Soil Hold guide. The Objectives dialogue
remains available after the guide closes.
[Original compact Conquer victory](ui/classic-conquer-victory-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-conquer-victory-viewport.json)

The original nearby Hive Gun Penetrator route adds four all-player
checkpoints. With the single declared launch at (1,5), the aircraft
returns to its capital at (1,3). It uses all movement there and holds
through MY2103 with zero native work and damage. The far route loses its
aircraft in that year. The measured research, treasuries, city records
and other actors agree across the two routes after slot compaction.
[Original Hive Needlejet capital return](state_trace/ai-hive-needlejet-return-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-needlejet-return.json)

The original Classic compact Base Locator adds 15 checkpoints. It
measures all three Spartan city rows, every control and each focus
change. Sort Size puts Sparta Command first and keeps Ironholm selected.
Cancel preserves the camera and reopening restores the selected city.
After OK centers Sparta Command, Sort Distance shows 0, 3 and 7 and
reorders the rows. Zoom opens Bunker 118 and leaves its tile centered.
[Original compact multi-city Base Locator](ui/classic-multibase-locator-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-multibase-locator-viewport.json)

The original Pirates delivery continuation adds three all-player
checkpoints. After releasing its Scout, the Foil changes the native
destination to Safe Haven at (2,76), reaches it and holds through MY2107.
The Scout moves inland independently to (4,70). The later settled
world shows a land Scout Rover and a queued Sea Colony Pod at Port
Svensgaard. Four Pirate actor locations are indexed at that boundary.
[Original Pirates delivery return](state_trace/ai-pirate-delivery-return-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-pirate-delivery-return.json)

The original Classic compact in-game Load route adds 13 checkpoints.
Cancel preserves the moved Conquer Rover and reopening restores the
original Classic file selection. Loading it in the same process restores
the saved Rover and the measured world. Confirming the original Crossfire
file opens the Classic Load Error. Live dimensions reach zero at that
last sampled boundary.
[Original compact in-game Load](ui/classic-live-load-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-live-load-viewport.json)

The original authored armored Sea Former route adds 26 checkpoints.
The city selects design slot 68 over the same-name design and pays
220 credits for its Hurry. The built unit sails to the 488 m shelf at
(21,67) and starts the actual Cultivate Kelp Farm order. Native work
reaches two, four and six. After the original Research confirmation,
the program clears the order and paints Kelp Farm at the same tile.
[Original armored Sea Former](ui/design-workshop-sea-former.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-sea-former.json)

The original compact Landmark proximity route adds 19 checkpoints.
Opening the naming dialog from (22,66) selects the existing landmark at
(21,67). The replacement changes its name and keeps its original anchor.
Naming from (16,68) opens a blank field and adds another native slot.
Erasing the first landmark moves the surviving entry to slot 0 and
keeps its measured map tile and painted caption at the same positions.
[Original compact Landmark proximity](ui/crossfire-compact-landmark-proximity.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-compact-landmark-proximity.json)

The original Pirates sea-port Rover route adds two all-player
checkpoints and 53 native events. Port Svensgaard selects Rover 448,
later pays 20 of 22 minerals, allocates it at (37,75) and queues a Sea
Colony Pod. The new Rover receives destination words (39,71), stays
on the port tile through 17 action pairs, and then a separate native
write changes its spent movement to six.
[Original Pirates sea-port Rover](state_trace/ai-pirate-seaport-rover-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-pirate-seaport-rover.json)

The original authored Sea Former Tidal Harness adds ten checkpoints.
The original work order changes the shelf at (21,67). The city assigns
a worker to the improved shelf and its observed energy intake rises
from two to four. On the next ordinary turn the native treasury rises
from 45 to 47 and research from one to three at the same assignment.
[Original Tidal Harness and city income](ui/design-workshop-tidal-harness.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-tidal-harness.json)

The original Classic compact Disband route adds 20 checkpoints.
Cancel preserves the field Rover. In Ironholm, Cancel reopens the
original Hold guide. Confirming the city Rover's Disband removes its
native slot and selects the nearby Rover. Ironholm gains nine minerals,
support falls from three to two, and the surviving Former compacts.
[Original compact field and city Disband](ui/classic-disband-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-disband-viewport.json)

The original Classic compact stock Upgrade route adds 14 checkpoints.
The partly spent field Rover produces the movement warning. Unspent
field and home units produce the no-superior-prototype notice. The
city and field Action menus have different rows and Upgrade positions.
All measured actors and the treasury remain fixed through these inputs.
[Original compact Upgrade eligibility](ui/classic-upgrade-eligibility-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-upgrade-eligibility-viewport.json)

The original coastal recruitment route adds two all-player checkpoints
and 96 native events. Five rivals build at their capitals in a single
round, including Morgan's native Synthmetal Sentinels and four Scout
Patrols. The native mineral checks and allocations are recorded for
each. The five new units all hold in place on their first action.
[Original coastal recruitment](state_trace/ai-coastal-recruitment-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-coastal-recruitment.json)

Three original Applied Physics audio routes add 40 checkpoints. The
original plays a virtual-audio signal with Voice alone and the matched
muted branch is silent. An early OK still leaves signal in a separate
sample taken after the next original chooser is visible. In both quiet
routes the left quote-area control stays silent through the clicked
sample. The switch faces, chooser, breakthrough and controls are indexed.
[Original Applied Physics audio](ui/crossfire-research-voice.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-research-voice.json)

The original Mining Platform replacement route adds 23 checkpoints.
Cancel preserves the Tidal Harness. The actual Continue choice starts
order 6. Tidal remains through the work and two original science prompts.
Completion swaps its tile flag for the platform flag. The same worked
shelf changes displayed intake to two minerals and two energy. The next
ordinary turn delivers two minerals and one credit to the measured state.
[Original Mining Platform replacement](ui/design-workshop-mining-platform.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-mining-platform.json)

Two original compact neighboring-landmark routes add 44 checkpoints.
They place the same labels in opposite orders. At cursor (20,66) the
original prefills and erases Trace Peak at (21,67) in either order. The
native slot differs between the two routes, and Trace Basin stays on
its original tile and at its measured viewport position after erasure.
[Original neighboring landmark selection](ui/crossfire-compact-landmark-neighbors.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-compact-landmark-neighbors.json)

The original Classic compact Go to Home Base route adds eight
checkpoints. The Rover moves from (26,20) through (24,20) and arrives
at its Ironholm home (23,21) in the same year. The original order
clears at arrival. The destination menu exposes Set Home Base, which
reaffirms the recorded home and keeps the measured support intact.
[Original compact Go to Home Base](ui/classic-go-home-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-go-home-viewport.json)

The original healthy-target Hive Scout route adds three all-player
checkpoints and 144 native events. The adjacent Scout is evaluated 17
times and both retain their positions and health. A separate native
original write sets spent movement to three. The matched injured-target
route records a committed attack under its declared starting damage.
[Original Hive Scout healthy-target choice](state_trace/ai-hive-scout-healthy-target-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-scout-healthy-target.json)

The original Workshop Heavy Artillery route adds 26 checkpoints. In the
declared starting scenario, applying the renamed Field Gun design reuses
the existing Laser Battery prototype slot. Gaia’s Landing builds the
runtime unit after the actual Hurry interaction. Its first observed Long
Range Fire attempt spends the move, displays the failure notice and
leaves the recorded actor coordinates and damage intact. The original
Workshop, city, map, target cursor and failure presentation are indexed.
[Original Workshop Heavy Artillery](ui/design-workshop-heavy-artillery.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-heavy-artillery.json)

The original compact Message Window routes add 16 checkpoints. The
actual build caption offers Zoom to Message and Zoom and Erase. Both
open Gaia’s Landing at its native tile and expose the same registered
city controls. Escape returns to the map. The build notice survives a
later Message click only after the first choice.
[Original compact Message Window](ui/crossfire-compact-build-notice.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-compact-build-notice.json)

The original compact Classic Group Go To route adds ten checkpoints.
Cancel leaves the stack unchanged. Confirming Sparta Command assigns
both Rovers the same destination. The field Rover reaches the first
measured waypoint and spends its last move while the Ironholm Rover
waits with its order recorded.
[Original compact Group Go To](ui/classic-group-go-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-group-go-viewport.json)

The original compact Classic Support From Here route adds 18
checkpoints. The Rover stays in Bunker 118 while its home changes from
Ironholm to that base. The supported-unit lists and Ironholm's displayed
mineral consumption and Scout Patrol estimate reflect the transfer.
[Original compact Support From Here](ui/classic-support-transfer-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-support-transfer-viewport.json)

The original compact Military Nexus Cancel Orders route adds 13
checkpoints. Canceling with Formers selected preserves the two Unity
Rover routes. The same action with Unity Rover selected clears both
orders while preserving their positions and stored route destinations.
The returned map HUD confirms No Orders for the selected Ironholm Rover.
[Original compact Cancel Orders](ui/classic-nexus-cancel-orders-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-nexus-cancel-orders-viewport.json)

The original rival first-research trace adds three checkpoints and 67
native events. Five faction capitals install their first targets across
two rounds. The Believer target remains unset in the recorded interval.
The measured worlds preserve each faction's original tech ownership.
[Original rival research targets](state_trace/ai-first-research-targets-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-first-research-targets.json)

The original Morgan Industrial Economics award trace adds two
checkpoints and 15 native events. Morgan Industries adds two labs to
its existing nine and crosses the observed ten-lab requirement. The
original awards Industrial Economics, resets labs and installs
Biogenetics as the next target. The measured award takes place with
94 credits and the recorded Economics model still Simple.
[Original Morgan research award](state_trace/ai-morgan-research-award-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-morgan-research-award.json)

The original compact three-city navigation route records 13
checkpoints. Previous and Next cycle in opposite directions through
Bunker 118, Ironholm and Sparta Command. Support and Psych retain their
painted selection during browsing. Closing from Sparta Command returns
to the unchanged Bunker 118 map camera.
[Original compact city arrows](ui/classic-city-cycle-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-city-cycle-viewport.json)

The original compact Headquarters help route measures five
checkpoints after the matched city prefix. Consult Datalinks opens the
Base Facilities library on Headquarters. Its real Exit control returns
to the same Sparta Command Support view and map camera.
[Original Headquarters contextual help](ui/classic-facility-help-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-facility-help-viewport.json)

The original Classic Group Go To follow-through records eight
checkpoints with a declared seed at the ordinary year confirmation.
In MY2170, successive original Tab inputs make the two Rovers arrive
at Sparta Command and clear their travel orders. Their movement costs
differ and both keep Ironholm as home.
[Original next-turn group travel](ui/classic-group-go-turn-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-group-go-turn-viewport.json)

The original six-rival research round records two checkpoints and 53
native events. Sparta earns Applied Physics while the Hive falls short
at a different observed cost. Morgan earns Biogenetics and the
Peacekeepers earn Centauri Ecology. All three select Social Psych
next. The settled actor and terrain locations cover all seven factions.
[Original six-rival research round](state_trace/ai-rival-research-round-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-rival-research-round.json)

The original Peacekeeper Sensor Array route records five settled
checkpoints and 26 native events. A stock Formers at (14,56) is
assigned the Sensor Array order. Four original work calls advance
and complete the work. The last clears the order and adds the
sensor bit to that native tile.
[Original Peacekeeper Sensor Array](state_trace/ai-peacekeeper-sensor-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-peacekeeper-sensor.json)

The original occupied Field Gun route records 31 checkpoints after
the matched design and build. A real original editor placement provides
the Hive target on a measured tile. The original opens a Vendetta
decision. Cancel preserves Truce and movement. Confirm changes
diplomacy, displays both combat cards, spends the move and leaves the
target at its recorded position with zero damage.
[Original Field Gun occupied targeting](ui/design-workshop-artillery-target.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-artillery-target.json)

The original compact Headquarters restrictions add ten checkpoints.
The ordinary local and all-bases choices open the same notice and
keep Headquarters present. After both attempts, Sparta Command
retains its Support view and the original map shows 91 energy.
[Original Headquarters restrictions](ui/classic-headquarters-scrap-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-headquarters-scrap-viewport.json)

The original two-city Classic Recycling Tanks sale adds 32 checkpoints.
The original Scenario Editor establishes both installations and is
closed before the sale. Cancel preserves both. Confirm clears both
native facility bits and credits 40 energy on the same turn.
[Original two-city Recycling Tanks sale](ui/classic-facility-bulk-sale.md) ·
[Original observations](ui/observations/smac-gog-classic-facility-bulk-sale.json)

The original compact Explore Automatically route adds seven checkpoints
using the declared seed. The Rover spends all its movement and reaches
the discovered supplies. Dismissing the notice credits 150 energy.
Reselecting the Rover clears its exploration flag and keeps its tile.
[Original Classic Explore Automatically](ui/classic-explore-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-explore-viewport.json)

The original compact Military Nexus automation route adds nine
checkpoints. Automate Units sets the measured flag on three Spartan
Rovers. Repeating it leaves all unit records equal. Cancel Orders
restores every byte across the nine records, including the unaffected
Gaian Rover. The closed report restores the original map selection.
[Original Military Nexus automation](ui/classic-nexus-automate-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-nexus-automate-viewport.json)

The original stock arid Scout removals add three settled checkpoints
and 38 native events. Five rivals lose their original Scout Patrols
during their own processing, before their movement dispatch. The
record guards the shared original call and exact survivor compaction.
[Original stock Scout removals](state_trace/ai-stock-scout-removals-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-stock-scout-removals.json)

The original separate-city Recycling Tanks sales add 12
checkpoints after the matched bulk cancellation. Bunker 118 accepts
a local 20-energy sale and leaves Ironholm's Tanks in place.
Ironholm independently accepts a local sale in the same year.
Returning to the original map shows both facilities gone and 131
energy.
[Original Classic separate local sales](ui/classic-facility-local-sales.md) ·
[Original observations](ui/observations/smac-gog-classic-facility-local-sales.json)

The original active Military Nexus close adds five seeded
checkpoints. Two automated Rovers move as the report closes.
The original supplies notice credits 150 energy. Subsequent Tab
inputs process the third Rover at Ironholm. It remains on its
tile, spends its movement and takes native order 2.
[Original Military Nexus dispatch](ui/classic-nexus-dispatch-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-nexus-dispatch-viewport.json)

The original Bunker 118 one-facility limit adds 38 checkpoints
across both sale orders. The first local command accepts either
Recycling Tanks or Recreation Commons for 20 energy. The original
denies the second local command in the same turn, preserves the
remaining facility and keeps the treasury at 111.
[Original Classic same-city sale limit](ui/classic-facility-sale-limit.md) ·
[Original observations](ui/observations/smac-gog-classic-facility-sale-limit.json)

The original stock Peacekeeper Formers sequence adds four settled
checkpoints and 77 native events. The original sees Centauri Ecology
owned and queues Formers after the earlier Colony Pod hold. It later
uses 20 minerals to build the new actor at U.N. Headquarters,
queues Colony Pod and moves the Formers to its first settled tile.
[Original Peacekeeper Formers production](state_trace/ai-peacekeeper-formers-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-peacekeeper-formers.json)

The original Algorithmic Enhancement comparison adds 66
checkpoints across the stock and enhanced Probe Team routes.
The original shows different widespread and specific sabotage
quotes at The Hive. Both completed widespread missions
disable Perimeter Defense and return the undamaged Probe Team
to Gaia's Landing with Hardened morale.
[Original Algorithmic Enhancement](ui/design-workshop-algorithmic-enhancement.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-algorithmic-enhancement.json)

The original compact Base Operations Governor sequence adds nine
checkpoints. Set to Build on Ironholm changes the current Scout
Patrol project to Recycling Tanks. Turning Governor off keeps the
new project and its six minerals. The independently reopened
original Ironholm city shows the same project.
[Original Base Operations Governor](ui/classic-baseops-governor-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-baseops-governor-viewport.json)

The original late stock Morgan rollover adds four checkpoints
and 41 native events. Morgan replaces Colony Pod with Synthmetal
Sentinels, builds the second actor for 20 minerals and queues
Recycling Tanks. The original facility bit stays clear at the
settled boundaries. The new defender holds its birth tile.
[Original late Morgan production rollover](state_trace/ai-morgan-rollover-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-morgan-rollover.json)

The original local sale allowance adds 12 checkpoints across
an actual next-year boundary. The matched Bunker 118 refusal leaves
Recreation Commons installed at 111 energy. In MY2170 its local
sale is available again. Confirming clears the facility bit and
credits 20 energy while preserving the recorded new-year actors.
[Original Classic next-year sale](ui/classic-facility-sale-reset.md) ·
[Original observations](ui/observations/smac-gog-classic-facility-sale-reset.json)

The original two-city Hive production adds three settled checkpoints
and 50 native events. Proletarian Knot produces a Scout at (8,68)
one turn before the capital's new Scout at (4,68). Each city uses
nine minerals and queues Colony Pod. Complete native site records
match. Background contour bytes varied between captured launches.
[Original two-city Hive production](state_trace/ai-new-hive-city-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-new-hive-city.json)

The original Unity Foil Explore branch adds seven seeded
checkpoints. The original creates a Spartan Unity Foil at (29,17)
with Bunker 118 as home. The notice and nutrient guide lead to its
unspent selected state. The exploring Rover retains its order
through the original handoff.
[Original Classic Unity Foil discovery](ui/classic-explore-foil-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-explore-foil-viewport.json)

The original Explore Monolith outcome adds three checkpoints
after four matched opening stages. The Rover takes the measured
route to (28,18), and the original dialog and tile panel identify
the Monolith. The native tile words remain stable after the notice.
Reselecting the Rover clears its exploration flag.
[Original Classic Monolith discovery](ui/classic-explore-monolith.md) ·
[Original observations](ui/observations/smac-gog-classic-explore-monolith.json)

The original targeted Probe production comparison adds 15
checkpoints across stock and Algorithmic Enhancement designs.
The original shows stock odds of 0 and −50 percent and enhanced
odds of 50 and 25 percent. The stock team is removed when the
mission report closes. The repeat-backed enhanced trace ends at
Proceed because repeated terminal outcomes varied.
[Original targeted Probe production](ui/design-workshop-algorithmic-target.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-algorithmic-target.json)

The original compact Survey Pod outcome adds three checkpoints.
The gold status message marks a mineral deposit and the reselected
original tile panel locates the bonus at (28,18). The native item
word and each actor's map position are recorded.
[Original Survey Pod mineral deposit](ui/classic-survey-deposit-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-survey-deposit-viewport.json)

The original University Secrets sequence adds three checkpoints
and 13 native events. The University reaches 24 labs, receives
Secrets of the Human Brain and shows the original notice.
Dismissing the notice precedes the Ethical Calculus bonus and
selection of Industrial Base. The trace measures the notice frame,
caption, body and OK control.
[Original University Secrets tech bonus](state_trace/ai-university-bonus-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-university-bonus.json)

The original Monolith and Unity supplies continuations add 26
checkpoints. Two Gaian dialogs pause human maintenance. The Rover
recovers its movement. A blocked west attempt opens the original
Zone of Control guide. South and north movements return the Rover to its
starting tile in both branches. The trace records the guide and
map sprite locations and the distinct native item words.
[Original Rover year and movement](ui/classic-explore-rover-return.md) ·
[Original observations](ui/observations/smac-gog-classic-explore-rover-return.json)

The original authored Supply Crawler sequence adds 32 checkpoints.
Continue moving preserves the crawler and Weather Paradigm stock.
Assign applies 40 minerals to the same project and consumes the
crawler. The reopened city shows 49 minerals and a 111-turn estimate.
The trace measures the Workshop recipe, assignment and city controls.
[Original Supply Crawler project contribution](ui/design-workshop-supply-project.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-supply-project.json)

The original later Peacekeeper Formers sequence adds seven
checkpoints and 32 native events. The Formers reaches (16,60)
through three observed actions, builds a Road there in one action
and completes Forest in four calls across actor-slot compaction.
The earlier Sensor Array stays in place.
[Original Peacekeeper relocation and work](state_trace/ai-peacekeeper-relocation-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-peacekeeper-relocation.json)

The original Peacekeeper Formers home-field sequence adds four
settled checkpoints and 24 native events. During faction upkeep the
same actor records successive city slots 6, 3, 4 and 5. A city-word
update precedes each write, and later dispatch preserves each new
value. Native city and actor locations accompany the original HUD
measurements.
[Original Formers home-field writes](state_trace/ai-peacekeeper-formers-home-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-peacekeeper-formers-home.json)

The original compact Unity minerals cache adds 12 checkpoints.
The original Bunker 118 receives nine minerals before the notice
closes. Scout Patrol remains queued and the city forecast changes
from nine turns to zero. The matched viewport records the notice,
city grid and related controls at their physical locations.
[Original Classic Unity minerals cache](ui/classic-mineral-cache-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-mineral-cache-viewport.json)

The original mineral-funded Scout Patrol adds nine checkpoints
through the incoming Gaian call, its separate hostility notice,
and the resulting Spartan birth at Bunker 118 (30,20). The city
retains one mineral, starts Colony Pod and has an empty queue.
The trace measures both original dialogs, the finished unit card,
and the reopened city's production panel.
[Original Unity-funded Scout Patrol](ui/classic-mineral-completion-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-mineral-completion-viewport.json)

The original armored Sea Colony route adds 30 checkpoints.
Build Base is refused at (21,67). At (23,67), Cancel preserves
its actor. Confirmation founds Garden of the Deep, consumes the
pod and installs a Pressure Dome at the new city. The trace measures
Workshop, naming, founding, guide and city states.
[Original armored Sea Colony](ui/design-workshop-sea-colony.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-sea-colony.json)

The original University Recreation Commons sequence adds four
checkpoints and 17 native events. The University pays 36 minerals,
installs the facility and queues Synthmetal Garrison. At a later
selector, the city works four tiles with the same population.
Its newly worked locations are (13,9) and (12,10).
[Original Recreation Commons and worker allocation](state_trace/ai-recreation-commons-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-recreation-commons.json)

The original Monolith comparison adds 34 checkpoints. The original
offer defaults to Leave It Alone. Confirming that choice preserves
the Rover's damage. Confirming Investigate restores its health,
advances spent movement and displays Veteran (+). The trace measures
all three choices, the separate report, and the original map return.
[Original Monolith investigation and decline](ui/classic-monolith-decisions.md) ·
[Original observations](ui/observations/smac-gog-classic-monolith-decisions.json)

The original compact Alien Artifact link adds 17 checkpoints.
The pending Artifact remains at (29,21) while Bunker 118 offers
Link to Our Network Node. Confirming removes it and the seeded
original shows High Energy Chemistry. The trace measures the
Node, city, offer, link result and technology card.
[Original Alien Artifact link](ui/classic-artifact-link-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-artifact-link-viewport.json)

The original Pirates naval attack adds three checkpoints and 18
native events. The original Gunship commits its attack against the
Gaian ship at (1,75). The survivor and the original camera are at
Safe Haven (2,76). The trace records both ships and all factions.
[Original Pirates naval attack](state_trace/ai-pirate-combat-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-pirate-combat.json)

The original second Artifact link adds 13 checkpoints. Bunker 118
still offers Link in the arrival dialog. The original Science Officer
refuses confirmation on the used Network Node. The independent
Artifact survives at (30,20) and appears in the city tile stack.
[Original second Artifact link refusal](ui/classic-artifact-reuse-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-artifact-reuse-viewport.json)

The original Monolith automation choice adds 25 checkpoints.
Always Investigate repairs the Rover, returns directly to the map
and checks the original Automation Preferences control. The single
investigation also repairs the Rover, shows the Veteran notice and
leaves the option unchecked. Both checkbox states survive reopening.
[Original Always Investigate preference](ui/classic-monolith-automation.md) ·
[Original observations](ui/observations/smac-gog-classic-monolith-automation.json)

The original Carrier Deck comparison adds 29 checkpoints. The
carrier moves its boarded Needlejet east without spending the jet's
movement. Unload activates the jet and a real west flight separates
it from the ship. The stock transport leaves the jet on its prior
tile, and its displayed Unload command issues a refusal.
[Original Carrier Deck relocation](state_trace/design-workshop-carrier-relocation.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-carrier-relocation.json)

The original Pirates Commlink refusal adds seven checkpoints. Two
hails open the original Communications Officer refusal. Each OK
returns to the still-open list before the original toggle retracts it.
The trace measures painted controls, native windows and actor locations.
[Original Pirates postbattle hail refusal](state_trace/ai-pirate-parley-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-pirate-parley.json)

The original second Monolith visit adds nine checkpoints. The Bunker
Rover reaches the same tile at (28,18) in both branches. The original
upgrades it on entry with Always Investigate, or after the observed
confirmation with the option unchecked. Both final raw states match.
[Original second Monolith visit](ui/classic-second-monolith.md) ·
[Original observations](ui/observations/smac-gog-classic-second-monolith.json)

The original Artifact project contribution adds 16 checkpoints. The
original configured city offers The Human Genome Project. Confirming
consumes the Artifact and adds 50 minerals to the same project.
The reopened city shows the shorter forecast and the linked Node.
[Original Artifact Secret Project contribution](ui/classic-artifact-project-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-artifact-project-viewport.json)

The original Hive loan comparison adds ten checkpoints. Accepting
transfers 83 energy credits. Both original paths preserve the Treaty.
An ordinary next turn shows a two-credit repayment relative to the
refusal control, with all other measured campaign state matching.
[Original Hive loan and first repayment](state_trace/ai-hive-loan-followup-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-loan-followup.json)

Separate local opening-movie pilots used traditional 32-bit Wine 11.20 at
16-bit and 24-bit Xvfb display depths with DirectDraw enabled. The original
located the installed opening movie and Wine displayed Program Error in both
pilots. The movie viewport and playback controls remain unverified.
[Opening lookup and Wine fault](ui/opening-movie-request.md)

The original armored Sea Former adds 26 checkpoints. The original shows
Terraform UP but refuses the sea-going unit at (21,67). Terraform DOWN
quotes 36 of the available 42 credits. Cancel preserves the state, and
paying starts the order. The original completes the work in MY2113 and
deepens both the work site and the occupied Gaia’s Landing tile. The
city retains its owner, coordinates and production project.
[Original Sea Former height actions](ui/design-workshop-sea-floor.md) ·
[Original observations](ui/observations/smacx-gog-2.0-design-workshop-sea-floor.json)

The original Hive research quote adds 29 checkpoints over three paths.
Paying transfers 100 energy credits and gives the Gaians Doctrine
Loyalty. A funded refusal preserves the original balances. With the
original 11-credit treasury, the Hive names the 100-credit minimum and
offers no Pay choice. The three routes retain the Treaty.
[Original Hive research sale](state_trace/ai-hive-research-sale-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-research-sale.json)

The original Human Genome Project completion adds 20 checkpoints. The
declared Scenario Editor stock of 179 minerals reaches completion on
the ordinary MY2170 turn. The original displays the Datalinks card,
the map announcement and a Secret Project Reports row that points to
Bunker 118. The trace measures the orange locator pulse and the city’s
next production choice.
[Original Human Genome Project completion](ui/classic-secret-project-completion-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-secret-project-completion-viewport.json)

The original Classic Artifact Voice comparison adds 19 checkpoints. The
award and the following acknowledgment produce a signal with Voice on.
The muted path records silence, and its original Main switch shows Off
after the last audio channel is disabled and Preferences is reopened.
The link confirmation and sampled map windows are silent in both paths.
The trace measures the audio controls, awards and next unit proposal.
[Original Artifact award Voice settings](ui/classic-artifact-voice.md) ·
[Original observations](ui/observations/smac-gog-classic-artifact-voice.json)

The location index now includes native local survey tiles, assigned
worker tiles and coordinates painted in a unit’s map readout. These
map points retain their source paths and original coordinate space.
[Location index](original_locations.py) ·
[Location regression checks](test_original_locations.py)

The original mixed Carrier adds 34 checkpoints. The Workshop combines
Carrier Deck and Repair Bay in one prototype. The original boards a Scout
and Needlejet, takes both east, clears both orders on Unload, and reboards
the Scout when the ship is selected after the jet’s departure. The trace
records both passengers’ map positions and raw transport links.
[Original dual-ability Carrier and mixed cargo](state_trace/design-workshop-mixed-carrier.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-mixed-carrier.json)

The original University Probe adds eight checkpoints. When it already
knows Centauri Ecology, it copies 19 Gaian-known map tiles. With stock
starting technology, it steals Centauri Ecology. The observed writes
follow the original OK and precede the Probe’s return to University Base.
[Original University Probe map and technology theft](state_trace/ai-university-probe-tactics-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-university-probe-tactics.json)

The original first Sky Hydroponics Lab launch adds 33 checkpoints. An
ordinary turn completes Bunker 118’s satellite and opens the original
first-satellite and build notices. Satellite Summary locates the Spartan
count of one. The reopened city reports four nutrient intake and a
surplus of two, and the world overview paints more terrain.
[Original first Sky Hydroponics Lab launch](ui/classic-sky-hydroponics-launch-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-sky-hydroponics-launch-viewport.json)

The original Hive Needlejet repair adds five checkpoints. The declared
damaged aircraft stays in its capital. Native writes reduce damage from
six to three and then zero before successive original dispatches. Once
repaired, the aircraft resumes the observed Scout target evaluation.
[Original Hive Needlejet capital repair](state_trace/ai-hive-needlejet-repair-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-needlejet-repair.json)

The original Classic nutrient comparison adds 52 checkpoints. A negative
reserve triggers a starvation notice and population loss on acknowledgment.
With eight starting reserves, the city spends four to cover its deficit,
keeps population six, and earns six minerals before the low-nutrient
warning pauses the game. Both notices locate the original Psych Chaplain,
Zoom, Proceed, suppression and OK controls.
[Original Classic Bunker nutrient notices](ui/classic-nutrient-shortage-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-nutrient-shortage-viewport.json)

The location index reads verified native tile records from AI convoy routes,
University city and Scout sites, and the original Peacekeeper Sensor target.
It checks the source profile, staggered-map coordinates and native byte
offset before returning the original tile point and its archive pointer.
[Location index](original_locations.py) ·
[Location regression checks](test_original_locations.py)

The original Classic orbital attack adds 13 checkpoints. An ordinary
attack destroys an editor-staged Gaian Sky Hydroponics Lab after the
editor is deactivated. The original shows the selected target, Attack
button and result notice. Its seven-faction report loses the target and
spends the Spartan Defense Pod’s available attack.
[Original Classic Orbital Attack View](ui/classic-orbital-attack-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-orbital-attack-viewport.json)

The original compact Fog of War route adds nine checkpoints. The checked
state changes 11 measured upper-map regions. Turning it off restores the
sampled pixels. The trace locates both checkbox bounds and the original
Apply and Cancel controls while tracking the native camera and world.
[Original compact Show Fog of War](ui/classic-compact-fog.md) ·
[Original observations](ui/observations/smac-gog-classic-compact-fog.json)

The original Classic Info on This Square route adds three checkpoints.
The measured context command opens the tile HUD for Ocean Shelf at
(32,20), including depth 844 m and a mineral bonus. The camera target
remains at (28,22). The trace locates the menu rows and tile HUD glyphs.
[Original compact Info on This Square](ui/classic-compact-tile-info.md) ·
[Original observations](ui/observations/smac-gog-classic-compact-tile-info.json)

The original Needlejet sortie comparison adds 54 checkpoints across
stock and Fuel Nanocells. The two designs accept ten and twelve ordinary
tile moves respectively before the original sets a Move to Gaia’s
Landing order. The trace locates the automatic order dialog and its
Never Mind and Cancel branches, the separately inspected aircraft tile,
and the warning on another move attempt that turn.
[Original Needlejet sortie movement limits](state_trace/design-workshop-nanocell-sortie-limit.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-nanocell-sortie-limit.json)

The original Human Genome Project citizen effect adds 22 checkpoints.
After completion, each of the three Spartan cities displays one new
Talent and the Secret Projects Psych modifier. The observed Gaian city
keeps its two Content portraits. The trace measures the original
modifier, citizen rows, Base Locator and each city's native position.
[Original Human Genome Project effect on citizens](ui/classic-genome-citizen-effect-viewport.md) ·
[Original observations](ui/observations/smac-gog-classic-genome-citizen-effect-viewport.json)

The original Classic Drone Riot Details route adds six checkpoints.
It locates all 27 Help rows, opening the tour on Sparta Command’s
Resource tab. The trace measures five tutorial lines and their
highlights, Continue and End Tour, then the return to the city and map.
[Original compact Drone Riot Details](ui/classic-compact-drone-riot-help.md) ·
[Original observations](ui/observations/smac-gog-classic-compact-drone-riot-help.json)

The original Classic production-caption route adds seven checkpoints.
Turning its Map Preferences option off removes the measured project
captions for Bunker 118 and Ironholm while preserving the name glyphs
for three cities. Turning it on restores the measured project paint.
[Original compact production captions](ui/classic-compact-production-captions.md) ·
[Original observations](ui/observations/smac-gog-classic-compact-production-captions.json)

The original Classic Activate Unit Here route adds three checkpoints. The
context command selects Ironholm’s Unity Rover at native tile (26,20),
with two moves available. The previously selected Rover and the camera
stay at (28,22). The trace measures the original context menu, selection
label, and unit panel against the complete original roster.
[Original Classic Activate Unit Here](ui/classic-compact-activate-rover.md) ·
[Original observations](ui/observations/smac-gog-classic-compact-activate-rover.json)

The original Classic Secret Project capture adds 23 checkpoints. The
Spartan Rover enters Gaia’s High Garden at (28,12) while the Gaians still
own the city. Acknowledging the original project-seizure notice transfers
ownership and opens a separate city-capture notice awarding 87 energy
credits. The original report and Facilities pane show The Weather Paradigm
under Spartan control at the captured base. These records use stable
interior unit-paint anchors and retain the actual sprite-edge variation
in the private runs.
[Original Classic Secret Project capture](ui/classic-conquer-project-capture.md) ·
[Original observations](ui/observations/smac-gog-classic-conquer-project-capture.json)

The original Infantry Air Superiority comparison adds 12 Workshop and
16 gameplay checkpoints. The original refuses the stock Scout’s attack
without spending movement. The SAM Infantry gets 14:7 odds, regains its
movement on Cancel, and destroys the Needlejet when the attack is
confirmed. The original promotion panel reports Disciplined. The visible
milestone and seven-faction world agree across repeats. The battle HUD
behind the full-screen milestone varies between native modes 0 and 10.
[Original Infantry Air Superiority](state_trace/design-workshop-ground-sam.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-ground-sam.json)

The original Classic Map interchange adds 28 checkpoints at physical
800×600. Both exports match all 1,152 native 44-byte terrain records at
their respective save points. Cancel keeps the Road at (27,19) and all
six cities and nine actors. Confirmed Load removes the Road, clears
the cities and actors and preserves MY2169. The original additionally
clears byte 4 on 116 tiles and occupancy on 11 tiles.
[Original Classic Map interchange](ui/classic-map-terrain-interchange.md) ·
[Original observations](ui/observations/smac-gog-classic-map-terrain-interchange.json)

The original Automate Air Defense comparison adds 12 Workshop and
32 gameplay checkpoints. The Needlejet and Tactical fighter spend 30
and 24 thirds of movement respectively and keep original order 2 at
Gaia’s Landing through the next year. The original city Cancel Orders
clears the order while retaining spent movement. The recorder measures
the Action menu, original city garrison, aircraft HUD, and all factions.
A hostile scramble remains open.
[Original Workshop Air Defense order](state_trace/design-workshop-air-defense-order.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-air-defense-order.json)

The original Alien Crossfire drone-riot and denial route adds ten
checkpoints. The original shows a nutrient warning followed by a riot
at Gaia’s Landing in MY2102. The city has six painted workers and two
drones. Hovering the red city icon displays Nerve Staple. At Police −1,
the original refuses the command and dismissal preserves the native city,
actors, factions, and terrain.
[Original Crossfire drone riot and denial](ui/crossfire-drone-riot-staple-denial.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-drone-riot-staple-denial.json)

The full original Classic Drone Riot Details tour adds 12 checkpoints at
physical 800×600. Seven measured Continue actions display six further
guide panels and then end the tour. The city OK control returns to the
map. The recorder measures the rendered guide rails, tab focus, text,
and footer faces at each supported placement. The final guide points at
Psych while the Resource tab remains selected.
[Original full Drone Riot Details tour](ui/classic-compact-drone-riot-continue-pilot.md) ·
[Original observations](ui/observations/smac-gog-classic-compact-drone-riot-continue.json)

The original Scout Fusion retrofit adds 21 checkpoints. A stock Scout
first receives the original no-prototype refusal. Workshop Apply makes the
matching Fusion target available. The original Upgrade quote is 30 credits.
Cancel preserves the native Scout and reserves. Confirm replaces its
prototype in the same native slot and tile. Stored damage stays 5 while
the original HUD changes from 50% to 25%.
[Original Fusion retrofit](state_trace/design-workshop-fusion-retrofit.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-fusion-retrofit.json)

The original eligible Crossfire Nerve Staple route adds 19 checkpoints.
It resumes from the reproduced Police −1 refusal, uses the original
editor to discover Doctrine: Loyalty, then activates Police State on
the following ordinary turn. At native Police +1, the city control
opens a confirmation. No preserves eight painted inhabitants, the red
icon, and the original native world. Yes opens the original acceptance
notice. That notice states the prospective effects. Their duration and
effect on mind control remain open observations.
[Original eligible Crossfire city command](ui/crossfire-nerve-staple-eligible.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-nerve-staple-eligible.json)

The original Classic Name Landmark cases add eight Cancel checkpoints
and thirteen Confirm and readback checkpoints at physical 800×600.
The original Map cascade opens the name field for Ocean Shelf (32,20).
Cancel preserves the map. Confirm applies the declared `BLUE REEF` label,
and the original reopening reads the name back at the same native tile.
[Original landmark Cancel](ui/classic-compact-name-landmark-cancel-pilot.md) ·
[Original Cancel observations](ui/observations/smac-gog-classic-compact-name-landmark-cancel.json) ·
[Original landmark Confirm](ui/classic-compact-name-landmark-confirm-pilot.md) ·
[Original Confirm observations](ui/observations/smac-gog-classic-compact-name-landmark-confirm.json)

The original Alien Crossfire Energy Banks maintenance case adds twelve
checkpoints for Gaia’s Landing. Recreation Commons displays one credit
of annual maintenance and zero net income. The native paid counter
increases from 0 to 1 after the ordinary MY2102 turn. The Gaian treasury
stays at 11, and the original stock control reaches 12. All six rival
reserves and the measured actor, city, and research states match the control.
[Original human facility maintenance](ui/crossfire-human-maintenance.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-human-maintenance.json)

The original human Social Engineering cases add eighteen checkpoints
on Transcend. The Police State quote is 40 credits with 111 in reserve.
Paying leaves 71 credits and records Police State as pending. The next
ordinary turn activates it, clears the paid ledger, and leaves 72 credits.
Declining leads to Frontier and 112 credits after the same turn. The six
rival policy and treasury records and all observed world locations agree.
[Original paid Social Engineering](ui/crossfire-paid-upheaval.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-paid-upheaval.json)

The original Human Social Engineering refusal and reversal cases add
twenty checkpoints. With 11 credits, the original refuses the 40-credit
switch. Dismissing its warning preserves the draft. After actual payment,
Cancel preserves 71 credits and pending Police State. Confirming the
original Frontier reversal restores 111 credits and clears the paid ledger
within MY2101. The native actor and city locations agree across both cases.
[Original refusal and refund](ui/crossfire-upheaval-limits.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-upheaval-limits.json)

Original Fusion Power acquisition and the Production Chief offer add 73
checkpoints across two branches. The original marks the Fission design
obsolete as it creates its Fusion successor after a normal research turn.
Yes moves current and waiting production to slot 65 at no cost and leaves
an existing fielded unit on slot 64. No restores slot 64 to the available
roster and keeps both city production references. The Chief Engineer notice,
research breakthrough, city production picker and Workshop roster are
observed separately. Yes to ALL is located and remains untested.
[Original Fusion acquisition](state_trace/design-workshop-fusion-acquisition.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-fusion-acquisition.json)

The original 39- and 40-credit Police State threshold adds 18 checkpoints.
The original warns that 39 cannot cover the expense and shows only OK.
With 40 it offers Pay. Paying leaves zero reserves and records the pending
policy. The ordinary next year activates Police State, clears the ledger
and leaves one credit. All seven city and fourteen unit locations and
six rival accounts match the earlier same-source controls.
[Original Police State threshold](ui/crossfire-upheaval-threshold.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-upheaval-threshold.json)

Two matched original Eudaimonic Future Society branches add 18 checkpoints.
Drafting the model raises measured energy and labs before commitment.
Cancel restores the default projections. Paying 40 credits activates the
model in MY2102. Gross energy and labs remain at 3 and 2, respectively.
The declined control settles at 2 and 1, with the same research target.
All original rival and actor locations are observed.
[Original Eudaimonic policy](ui/crossfire-eudaimonic-policy.md) ·
[Original observations](ui/observations/smacx-gog-2.0-crossfire-eudaimonic-policy.json)

The original compact Classic landmark Save and fresh Load add 20
checkpoints. The fresh original restores the camera and native world, paints
BLUE REEF in its original location, and opens Name Landmark showing the same
selected field. The initial loaded view’s transient tile HUD remains
unqualified. The Load selector and naming dialog carry measured locations.
[Original landmark persistence](ui/classic-compact-landmark-save-load-pilot.md) ·
[Original observations](ui/observations/smac-gog-classic-compact-landmark-save-load.json)

Two matched original Colony Pod founding audio cases add 16 software-monitor
windows. Opening and reopening Name Your Settlement and confirming the new
city produce qualified playback with SFX active. Cancel and the quiet windows
are silent. All corresponding windows with SFX disabled are silent. Both
branches preserve the same original native states and measure the dialog and
Audio/Visual settings locations. Individual asset requests remain open.
[Original founding audio](ui/colony-founding-audio-original.md) ·
[Original observations](ui/observations/smacx-gog-2.0-colony-founding-audio.json)

A separate original Alien Crossfire replay from turn 270 adds eleven matched
checkpoints and traces the actual Load controls. The original restores the
whole native world. From the first ordinary replay turn, some unit records,
terrain and relations diverge from the uninterrupted original. New Jerusalem
keeps Research Hospital in the replay on MY2380 while the primary switches to
Hab Complex. Both assign the same workforce. Additional recorded original
runs vary in neutral unit count and retain the same target city sequence.
[Original Believer fresh reload](state_trace/ai-believer-reload-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-believer-reload-oscillation.json)

Two original Fusion Production Chief routes add 86 checkpoints at two
cities. Both Yes and Yes to ALL redirect all three observed Synthmetal
references and open the next separate Gatling offer. Declining Gatling
restores its original availability and preserves the fielded Fission unit,
mineral stocks and faction treasuries. Both routes reach the genuine Fusion
breakthrough with the same native state and measured selection.
[Original two-city Fusion replies](state_trace/design-workshop-fusion-all.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-design-workshop-fusion-all.json)

The original Compact Classic I/M switch adds five checkpoints. I clears the
painted Scout Patrol notice, M restores both lines and displays the actual
message tooltip. Clicking the caption opens Zoom to message, Erase message
and Zoom and Erase. Escape closes the popup while the tooltip and event
caption remain. The original turn label is partly covered and its exposed
paint stays consistent with the earlier viewport.
[Original Classic message window](ui/classic-compact-map-messages-pilot.md) ·
[Original observations](ui/observations/smac-gog-classic-compact-map-messages.json)

Two fresh original replays from MY2451 match eleven settled city and
faction checkpoints and four original modal observations. The Weather
Paradigm authorization matches the primary transition. The Security Chief
eradication notice appears one turn earlier in the replay. On opening the
notice, the University’s native alive field has already cleared and its last
city is Spartan-owned at `(17,1)`. Full private source records preserve
variation in other late native actor and research states.
[Original late-campaign replay](state_trace/ai-late-campaign-replay-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-late-campaign-replay.json)

Two original Compact Classic message action routes add five new checkpoints
and recheck the accepted popup prefix. Erase Message clears the notice in
place. Zoom and Erase opens Bunker 118’s Resource tab, then the original OK
returns to the map. Selecting M again leaves the notice erased in both cases.
The original world and camera remain at the measured locations, including all
1,152 native terrain cells in the matched census.
[Original Classic message actions](ui/classic-compact-message-actions-pilot.md) ·
[Original observations](ui/observations/smac-gog-classic-compact-message-actions.json)

The original Compact Classic Zoom to Message action adds three checkpoints
and rechecks four message-prefix stages. It opens Bunker 118, then its actual
OK returns to the map with the same two build lines. M displays the original
announcement again. The native camera target, actors and terrain agree.
[Original Classic Zoom to Message](ui/classic-compact-zoom-to-message-pilot.md) ·
[Original observations](ui/observations/smac-gog-classic-compact-zoom-to-message.json)

The original Hive design replay adds ten checkpoints. From the verified
turn-20 save, the Hive acquires Industrial Base, registers Synthmetal
Sentinels as slot 128 and selects it for production. The unit first appears
at The Hive, `(1,3)`, in MY2124. The replay retains all factions' original
positions, and documents differences from the uninterrupted campaign.
[Original Hive researched design](state_trace/ai-hive-researched-design-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-hive-researched-design.json)

The original Weather Paradigm load replay adds seven checkpoints. The
original near-breakthrough report precedes the observed installed location
at Peacekeeper U.N. Headquarters. Merchant Exchange becomes the next
project on the same pending clock, with the Weather Paradigm still present.
[Original Secret Project replay](state_trace/ai-project-chain-replay-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-project-chain-replay.json)

Fresh original T380 Sunspot replay matches seven measured checkpoints.
After loading, the original shows five eligible Commlink contacts. One
click on Lal's live glyph leaves that list open and native session and
modal remain zero across five samples. The native world stays exact and the
last-dialog peer resets on Load. The original catalogue includes both
hidden and visible list bounds and measured contacts and reload controls.
[Original Sunspot fresh replay](state_trace/original-sunspot-reload.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-original-sunspot-reload-t380.json)

The original Merchant Exchange replay adds eleven checkpoints and matches
both project assignments at Peacekeeper HQ. The exchange completes while
the native clock still reads MY2486. By the actual Gaian research notice,
the HQ is building The Planetary Transit System. The original chooses
Doctrine: Air Power and records its native follow-up.
[Original Merchant Exchange replay](state_trace/ai-merchant-exchange-replay-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-merchant-exchange-replay.json)

The original Compact Classic M message Save and fresh Load route adds seven
checkpoints and rechecks the I/M baseline. The Bunker 118 notification paints
before Save. The first map after original Save OK shows faction information.
The earlier build lines are absent on the fresh map and after M. The sampled
native terrain, cities, units and camera match the saved world.
[Original Classic message Save and Load](ui/classic-compact-message-save-load-pilot.md) ·
[Original observations](ui/observations/smac-gog-classic-compact-message-save-load.json)

Fresh original replays from MY2501 record the Planetary Transit System
progress and completion notices. Weather Paradigm and Merchant Exchange
remain at U.N. Headquarters when the Planetary Transit System is added.
The city selects Chaos Artillery afterward. The replay's mineral stocks
differ from the original uninterrupted campaign and the exact values are
recorded separately. The later perihelion notice has its own pending clock.
[Original Planetary Transit replay](state_trace/ai-planetary-transit-replay-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-planetary-transit-replay.json)

The original replay from MY2471 follows the Spartan Chaos Penetrator
queued at University Base. The observed stocks rise from 47 to 50 to 53.
The original fields aircraft 45 at the same city tile `(12,8)` in MY2474,
then the city selects Recreation Commons with one mineral. The separate
prior original evidence preserves Doctrine: Air Power and design slot 327.
[Original Spartan aircraft production](state_trace/ai-spartan-air-production-contract.md) ·
[Original observations](state_trace/observations/smacx-gog-2.0-ai-spartan-air-production.json)

## Consecutive original campaign

The recorded original Alien Crossfire campaign covers 71 settled mission
years from MY2101 through MY2171. Each settled record carries all seven
factions’ research, city queues and actor positions. The Gaians authored
and built Laser Squad and Recon Rover through the original Workshop and
city production, then deployed both units using normal orders. Eight save
receipts cover the opening and every ten completed turns. The asset-free
location catalogue exposes the measured campaign HUD, city and unit tiles,
research and Workshop controls, and camera evidence. This record follows
one continuous original campaign and has a separate observation count.
[Consecutive original campaign](state_trace/original-campaign-longitudinal.md) ·
[Original observations](state_trace/original-campaign-observations/citizen-gaian-farm-turn-070.json)

The same consecutive original campaign extends through 280 completed turns
and MY2381, retaining the first 71 normalized world checkpoints exactly.
The archive has 281 settled worlds and 29 Save Game receipts, including
all seven living factions, research and queues, map positions and measured
HUD paint. An observed Believer city alternates the current build project
and specialist allocation over five mission years. The record carries the
settled values. Decision order and any dependency remain open.
[Extended original campaign](state_trace/original-campaign-longitudinal.md) ·
[Original observations](state_trace/original-campaign-observations/citizen-gaian-farm-turn-280.json)

The original Garden of Paradise riot and Doctor assignment adds 13
primary campaign observations and five from a fresh Save Game continuation.
The original Doctor adds two Psych. The next settled year paints the end
of the riot, and ordinary production resumes and builds a Recon Rover.
The two original routes match the city changes and differ in some rival
actor locations. The location catalogue carries each observed world and
camera with its own provenance.
[Original Garden riot and Doctor recovery](state_trace/garden-riot-campaign-original.md) ·
[Original observations](state_trace/garden-riot-campaign-observations/citizen-gaian-garden-doctor.json)

The original campaign records six stages of Lal’s Council election and a
later native Governor readback. The original seats and ballot expose all
seven voting weights. The human chooses Deirdre and the original result
shows Lal winning 25 to 21. Native Governor slot 7 stays active after the
result closes and at MY2291. The campaign catalogue exposes the measured
seats, choices, result, and all original unit and base locations.
[Original Lal Council election](state_trace/lal-organic-council-original.md) ·
[Original observations](state_trace/lal-organic-council-observations/citizen-gaian-lal-governor.json)

Eleven original MY2301 checkpoints capture Lal’s map barter, Treaty offer,
Commerce tutorial and closure of the discussion. The native barter adds map
visibility at 1,100 measured tiles and transfers Industrial Economics to Lal.
His active target remains 53 until the separate MY2305 advance. The later
MY2321 Gaia’s Landing view paints its Peacekeeper Commerce contribution as
+0 and says the other side gets +1. Actual partner receipts remain unmeasured.
The separate campaign catalogue includes the actor tiles, changed visibility
coordinates, painted controls and their selection state.
[Original Lal barter and Treaty](state_trace/lal-barter-original-campaign.md) ·
[Original observations](state_trace/lal-barter-campaign-observations/citizen-gaian-lal-barter.json)

Fourteen one-campaign checkpoints follow original Rover Probe Team design,
selection, Hurry, actual production and ordinary movement. In MY2351 the
actual payment reduces reserves from 508 to 86 and stores 48 minerals. In
MY2352 the new native unit appears at Gaia’s Landing and moves west from
(19,67) to (17,67). The earlier occupant of runtime slot 48 is a neutral
Mind Worm. The location catalogue retains the original owner, prototype,
measured paint and selected production card at each checkpoint.
[Original Rover Probe Team campaign](state_trace/workshop-probe-original-campaign.md) ·
[Original observations](state_trace/workshop-probe-campaign-observations/citizen-gaian-workshop-probe.json)

The original MY2372–2412 New Jerusalem trace records the Believer workforce
and selected projects over 41 turns. Eighteen checkpoints retain the whole
original native world. Fresh original reloads at MY2391 and MY2401 bound the
first observed Hab Complex installation. Nine live facility readbacks include
the disappearance of Hologram Theatre at MY2410. The catalogue exposes the
actual city and actor positions, facility sets and original reload controls.
[Original New Jerusalem campaign](state_trace/new-jerusalem-original-campaign.md) ·
[Original observations](state_trace/new-jerusalem-campaign-observations/believer-new-jerusalem.json)

Original MY2431–2451 records ten newly observed rival city sites and three
later ownership transfers across 21 all-faction world checkpoints. Nine
new sites have at least one same-faction Colony Pod on the previous settled
tile. The original catalogue covers native city and actor positions, the
site terrain and visibility, named city locations, and two map HUD controls
per year. The private grid reader resolves every native original tile over
this same campaign and keeps the full source receipts local.
[Original rival city settlements and transfers](state_trace/rival-expansion-original-campaign.md) ·
[Original observations](state_trace/rival-expansion-campaign-observations/citizen-gaian-rival-cities.json) ·
[Full private grid locations](state_trace/original-campaign-longitudinal.md#looking-up-locations)

The original MY2460–2461 Security Chief notice records the Spartan
elimination of the University. The last University city at `(17,1)`
changes owner and the two remaining University actors disappear before the
pending turn’s acknowledgment. All seven original faction slots remain.
The catalogue includes before, pending and settled actor and tile positions,
and the measured original notice and OK control.
[Original University elimination](state_trace/university-elimination-original-campaign.md) ·
[Original observations](state_trace/university-elimination-campaign-observations/citizen-gaian-university-elimination.json)

The original Weather Paradigm campaign traces authorization, nearing
breakthrough, completion, Merchant Exchange authorization and persistent
installation across seven full native world checkpoints. Nineteen ordinary
capital records carry queue and mineral progress at `(14,60)`. The measured
original notices have separate viewport provenance, and the native project
index changes to the Peacekeeper capital only at actual completion.
[Original Weather Paradigm campaign](state_trace/weather-paradigm-original-campaign.md) ·
[Original observations](state_trace/weather-paradigm-campaign-observations/citizen-gaian-weather-paradigm.json)

The original Sunspot episode records 15 campaign stages, including disruption
and restoration notices, attempts on Lal's measured Commlink row and the
full later exchange. The actual row opens no session in the first interval
and opens a session after the restoration notice. The later choices record
the bilateral status change after declining Lal's request for help.
[Original Sunspot and Commlink episode](state_trace/sunspot-original-campaign.md) ·
[Original observations](state_trace/sunspot-campaign-observations/citizen-gaian-sunspot-commlink.json)

The original Gaian first aircraft route records 15 consecutive campaign
stages. Laser Penetrator is designed in Workshop, hurried with 88 credits
and fielded at Gaia’s Landing in MY2522. The same native actor flies to
`(21,67)` and returns to `(19,67)`, with measured fuel 20, 19 and 18 and
no damage. The later home-base readback keeps its separate native slot and
provenance. The original catalogue includes all actor locations, Workshop
controls, city selection, notices and fuel paint.
[Original first Gaian air sortie](state_trace/workshop-air-original-campaign.md) ·
[Original observations](state_trace/workshop-air-campaign-observations/citizen-gaian-first-air-sortie.json)

Four original MY2533–2535 worlds record the Prometheus Virus notice and
acknowledgment. New Jerusalem goes from population eight to four and
another city from four to two on the same pending transition. The next
settled year records their separate population paths. The original catalogue
includes all native positions and the measured notice and controls.
[Original Prometheus notice and city populations](state_trace/prometheus-original-campaign.md) ·
[Original observations](state_trace/prometheus-campaign-observations/citizen-gaian-my2534.json)

## Late campaign and compact Save observations

The original campaign verifies the Rover Formers’ Solar Collector, including
the start of work, intermediate work values and the tile item change at
completion. Separate Solar Flares replays capture the original notice and
the stored energy differences among Gaian, Hive and Peacekeeper cities.
[Solar Collector and research](state_trace/post-retirement-t560.md) ·
[Solar Flares archive](state_trace/solar-flare-campaign-observations/citizen-gaian-my2666.json)

The original asteroid notice captures four absent Hive city sites and a
native dust timer of ten. Later samples include dust expiry and a Maritime
Control Center completion after the surviving cities’ native slots compact.
The continuous campaign and independent reloads retain their measured
differences. The location catalogue includes the confirmation hits,
native actor and terrain locations, and the original city slot where the
project was installed.
[Uninterrupted asteroid campaign](state_trace/asteroid-original-campaign.md) ·
[Independent strike replay](state_trace/ai-late-asteroid-contract.md) ·
[Dust expiry replay](state_trace/ai-late-dust-expiry-contract.md) ·
[Maritime installation replay](state_trace/ai-peacekeeper-maritime-contract.md)

The original Drone Mound trace measures two different AI project writes
within one turn. In the Command Nexus race, the Hive completes the project
at New Jerusalem while both candidate cities are still queued for it.
After confirmation, both cities change production. The fresh runs record
56 minerals at Morgan Industries. The uninterrupted campaign records 54.
[Drone Mound project switch](state_trace/ai-hive-tachyon-switch-contract.md) ·
[Command Nexus campaign](state_trace/command-nexus-campaign.md) ·
[Command Nexus reloads](state_trace/ai-late-nexus-race-contract.md)

At 800×600, two original Classic runs accept the typed path and show the
same overwrite warning. The actual Cancel button returns to the Save
selector and preserves the disposable save bytes.
[Compact overwrite refusal](ui/classic-compact-save-overwrite-refusal.md)

Two separate 800×600 Classic runs confirm that warning after zooming from
native factor 0 to 2. The confirmation overwrites the disposable save and
the live camera retains its zoom. A fresh original Load of the resulting
bytes restores the camera observed before the zoom. The viewport catalogue
indexes both warning choices, the actual confirmation hit, and the camera
locations at each boundary.
[Compact overwrite acceptance and fresh Load](ui/classic-compact-save-overwrite-acceptance.md)

The original campaign records the two Chief Planetologist notices about
Hercules perihelion at MY2670 and MY2690, their original acknowledgment
control, and the adjacent original city and unit locations. The nearby
native censuses are observed samples of those years.
[Original Hercules perihelion observations](state_trace/perihelion-campaign.md)

Two original Classic runs at 800×600 click the measured western and
eastern terrain paint on the minimap. The native camera target advances
from (28,22) to (18,26) to (33,23). The viewport catalogue retains the
physical click points and changed minimap-outline strokes. Native camera
locations are indexed separately.
[Compact minimap recenter](ui/classic-compact-minimap-recenter.md)

The original MY2737 snapshots retain both missing Gaian city sites and
the new stack at (5,29). Two fresh loads of the recovery save consume
the same native Pod and found Chiron Preserve at the same tile. The
uninterrupted original later observes the Hive ending its Pact, two Hive
units moving out of Gaian territory, and the next Gaian research choice
after Cyberethics. The preceding city loss remains a separate observation.
[Gaian relocation campaign](state_trace/gaian-relocation-campaign.md) ·
[Chiron Preserve founding reloads](state_trace/chiron-preserve-founding-contract.md) ·
[Pact termination and Cyberethics](state_trace/pact-break-campaign.md)

The uninterrupted original loses Chiron Preserve between MY2741 and
MY2742, then accepts the actual founding of Thorny Vineyard at (39,37).
Two fresh loads of the original turn 640 save instead keep Chiron
Preserve and all eight Gaian units on its original tile. A separate
paired route opens the Workshop with zero Gaian cities, applies a new
Plasma Defensive design, and reselects it after reopening.
[Second Gaian relocation](state_trace/gaian-second-relocation-campaign.md) ·
[Chiron Preserve one-turn reloads](state_trace/chiron-preserve-turn-replay-contract.md) ·
[Cityless Workshop](state_trace/workshop-cityless-contract.md)

The uninterrupted original installs The Planetary Datalinks at Hive
city (1,3), then reports the Hive capture of Morgan Industries (37,53).
Two fresh turn 640 loads reproduce the installation and preserve
Peacekeeper ownership at Morgan Industries through MY2746. The capture
and installation have independent native and viewport records.
[Original Datalinks and capture sequence](state_trace/datalinks-capture-campaign.md) ·
[Datalinks reload comparison](state_trace/hive-datalinks-morgan-replay-contract.md)

Two original Classic runs at 800×600 repeat clicks on the Globe and
Map Display toolbar controls. Map Display removes the earlier sampled
terrain palettes from its lower pane. Both controls keep the observed
native camera and actors intact. The catalogue exposes the measured inputs,
toolbar glyphs, and changed lower-right paint bounds.
[Classic compact map toolbar](ui/classic-compact-map-toolbar.md)

The original campaign activates a Pod from the nine-unit stack, founds
Children of Earth at (0,38), and pays the original 160-credit Perimeter
Defense quote. Two fresh turn 650 runs reproduce the original payment and
installation. The campaign index includes the nine activation rows, the
physical selection and purchase inputs, and 426 local or viewport
projections from the original map and HUD registries.
[Children of Earth campaign](state_trace/frontier-defense-campaign.md) ·
[Perimeter Defense reloads](state_trace/children-of-earth-perimeter-defense-contract.md)

Two fresh Thorny Vineyard runs queue Rover Formers at the restored base.
After one ordinary turn, the city has two minerals and the full hurry
quote falls from 320 to 296. The guarded branch preserves the treasury
at both original quote dialogs.
[Thorny Vineyard first production](state_trace/thorny-vineyard-production-contract.md)

The later Thorny Vineyard runs confirm the original 296-credit full hurry
and then acknowledge the Solar Flares notice. Both runs capture the live
Rover Formers' paint, native design and movement, home city, and paid
production stock.
[Funded Rover Formers](state_trace/thorny-vineyard-funded-production-contract.md)

The original Classic World Map and Detail Map tooltips each appear on hover
and clear on pointer departure. Both independent runs preserve the map
camera and native world. The measured World Map hover pixels also match
the small pane change in the earlier Globe clicks.
[Classic map toolbar tooltips](ui/classic-compact-map-toolbar-hover.md)

The uninterrupted campaign captures its second Hive Pact break and the
exact two relocated actors, then queues Pre-Sentient Algorithms after a
human Superstring Theory award. It records the next three Solar Flares
phases and the subsequent Hercules perihelion receding acknowledgment.
Independent turn 660 reloads agree on stored city energy for all 46 cities
at all three flare phases. Fresh and uninterrupted unit rosters diverge
during the final phase.
[Turn 660 campaign](state_trace/post-retirement-t660.md) ·
[Turn 670 campaign](state_trace/post-retirement-t670.md) ·
[Solar Flares replays](state_trace/third-solar-flares-replay-contract.md)

The original Turn 680 archive measures the Sunspots communications notice,
its real acknowledgment, and the separate settled and saved map frames.
The uninterrupted expansion then records two original Colony Pod moves,
the naming and founding of Resplendent Oak, and the first subsequent
human research award and new target. Both cities survive through Turn 690.
The index includes original native weather and actor boundaries, camera
and terrain points, the physical stack rows, and actual control inputs.
[Turn 680 campaign](state_trace/post-retirement-t680.md) ·
[Turn 690 campaign](state_trace/post-retirement-t690.md)

Two fresh Turn 680 runs reproduce the original Colony Pod movement
and founding of Resplendent Oak with stable paint and measured inputs.
The post-turn native Pod slot and some terrain rows differ from the
uninterrupted run, while both reach the same founding at (4,38).
[Fresh second-city replays](state_trace/children-of-earth-second-city-contract.md)

Two fresh Classic 800×600 runs record what remains after a real
Detail Map click and pointer departure. The old terrain palettes are
absent, both sampled pane regions change, and the tooltip remains
visible at the verified neutral point. The guarded experiment stops
before a second click.
[Classic Detail Map click and departure](ui/classic-compact-detail-map-round-trip.md)

The original Turn 690 through Turn 700 archive records the House of
Martyrs epidemic notice, the Hive's completion of the Hunter-Seeker
Algorithm, the Peacekeepers' elimination, and the Sunspots
communications restoration notice across separate original inputs.
The original city and project readbacks retain their locations and
the Maritime Control Center stays at the captured base.
[Turn 700 campaign](state_trace/post-retirement-t700.md)
In two original Thorny Vineyard runs the new Rover Formers moves west
and accepts Construct Sensor Array. The trace measures the original
submenu, spent movement, and work progress. The next settled boundary
loses that city and actor, leaving no observed Sensor Array at the site.
The fresh and uninterrupted Gaian stacks reappear at different sites.
[Thorny Vineyard Sensor Array order](state_trace/thorny-vineyard-sensor-contract.md)

A separate paired Classic branch verifies the original second Detail Map
click using the remaining control paint. Its eventual neutral samples
have no detected tooltip. Both monitored pane crops remain at their
first-click readings and the native world and camera remain fixed.
[Classic Detail Map second click](ui/classic-compact-detail-map-second-click.md)

The original Turn 700 through Turn 710 archive captures the free switch
to future Recon Speeder production, the separate paid upgrade decline,
and the actual Fusion Power award, next research choice and new Speeder
build. The Hive simultaneously begins an economic countdown, with both
native headquarters and all seven stakes located in the original trace.
[Turn 710 campaign](state_trace/post-retirement-t710.md)
Two fresh Turn 690 runs match across the outbreak, Secret Project,
Peacekeeper elimination, and communication restoration checkpoints.
The Hive garrison at the captured Peacekeeper city differs from the
uninterrupted original. Earlier fresh runs had different late production
at House of Martyrs, retained in the private evidence.
[Fresh Hive project and communications replays](state_trace/hive-hunter-seeker-communications-contract.md)

Two fresh Turn 700 runs decline both free Recon Speeder prompts. They
keep the old production queue and its mineral stock and preserve the
standing Recon Rovers. The uninterrupted free acceptance reaches the
same Chief Engineer notice with the new production queue. The original
actor, registry, and painted prompt differences remain queryable.
[Fresh Workshop upgrade refusals](state_trace/workshop-t700-free-upgrade-contract.md)

The original Turn 710 through Turn 720 archive records the new Recon
Speeder's deployment and movement, the local Heat Wave and stored
energy at both Gaian cities, and the original Advanced Subatomic
Theory award and Applied Relativity choice. All seven original faction
slots and their continuing market state are tracked at measured stages.
[Turn 720 campaign](state_trace/post-retirement-t720.md)

Two fresh Turn 710 runs match the new Recon Speeder's original
city-menu activation and its move to (6,38). The actor retains its
home at Resplendent Oak and shows one move on the original HUD.
Its native route matches the uninterrupted campaign at the measured
gameplay checkpoints.
[Fresh Recon Speeder deployment](state_trace/recon-speeder-deployment-contract.md)

Two fresh Turn 700 runs accept the separate paid field refit. The
original debits 150 energy and changes exactly five standing Rovers
to the new Recon Speeder design in place. The former Rover design
slot is then reused by the original registry for a Fusion Needlejet.
[Fresh paid Recon Speeder refits](state_trace/workshop-t700-paid-upgrade-contract.md)

The original Turn 720 through Turn 730 archive records ordinary map
settlement on both sides of the Hive's advertised economic deadline.
The same native market stake and headquarters remain. The original
human award and research choice, the Hive's Supercollider authorization
and research, and the next Hercules approach are each separately traced.
Children of Earth's stored intake returns to its earlier level at the
measured deadline-turn award.
[Turn 730 campaign](state_trace/post-retirement-t730.md)
Two fresh Turn 710 runs reproduce the first Heat Wave boundary at
Children of Earth and the city's stored energy increase. Resplendent
Oak stays at one. One rival city's stored intake differs from the
uninterrupted original while all 47 native owner and site rows agree.
[Fresh Heat Wave replays](state_trace/children-of-earth-heat-wave-contract.md)

The original Turn 730 through Turn 740 archive tracks the Hive's later
research, the Gaian Progenitor Psych selection, and ordinary completion
of Recycling Tanks in Resplendent Oak. One Hive city site disappears,
and the two surviving Gaian city slots compact. The verified save and
the later Base Control specialist readback retain separate sources.
[Turn 740 campaign](state_trace/post-retirement-t740.md)

Two fresh post-Fusion Workshop runs choose the original Laser Needlejet
card and build one aircraft by ordinary production at Resplendent Oak.
The original city queue and mineral stock, aircraft design and home,
and the five earlier converted Recon Speeders remain attributable.
[Fresh Fusion Laser Needlejet production](state_trace/workshop-t700-needlejet-production-contract.md)
Two fresh Turn 720 runs reproduce the original title Load, the
deadline-turn Applied Relativity award and Advanced Ecological Engineering
choice, and the next ordinary map at MY2827. They retain the same
native market fields while later original actor and treasury counts vary.
[Fresh economic deadline replays](state_trace/alien-crossfire-economic-deadline-trace720.md)

Two fresh Turn 720 climate runs show Children of Earth's stored intake
returning from nine to three by the first native MY2826 research notice.
Resplendent Oak's intake and all city sites hold. The stored city intakes
and actual chooser actions are retained across the nine checkpoints.
[Fresh Heat Wave expiry replays](state_trace/children-of-earth-heat-wave-expiry-contract.md)

The original Turn 740 through Turn 750 archive records the Hive
completing the Supercollider at Proletarian Knot and its placed entry
before and after acknowledgment. It also tracks further Hive research,
the original Hercules receding notice and both native Recon Speeders.
[Turn 750 campaign](state_trace/post-retirement-t750.md)

Two fresh Turn 740 runs reproduce the original Hive Supercollider
installation at (31,1), mineral carry, and confirmation. Their recorded
follow-on Hive research and city production choices differ from the
uninterrupted original.
[Fresh Hive Supercollider completion](state_trace/ai-hive-supercollider-replay-contract.md)

The original Turn 750 through Turn 760 archive traces the Progenitor
Psych award and Organic Superlubricant card and click. The Hive keeps
research target 88 while stored labs fluctuate. Its installed Supercollider,
the pending market fields and both Gaian Recon Speeder locations are
retained at measured stages.
[Turn 760 campaign](state_trace/post-retirement-t760.md)

The original Turn 760 through Turn 770 archive records the Manufacturing
Warrens epidemic notice and its measured acknowledgment. The notice reports
a radius of three squares. Direct native records compare all 46 named city
sites before and during the notice, alongside the original faction research,
installed projects and next numbered save.
[Turn 770 campaign](state_trace/post-retirement-t770.md)

Two fresh Turn 700 Workshop replays follow the first Fusion Laser Needlejet
from production through a short sortie and ordinary home refueling. They
record both native destinations, the painted fuel and remaining moves, the
Yes focus transition and actual confirmation. Both replays also preserve the
Hive research and city queue changes on that same turn.
[Fresh Fusion Laser Needlejet sortie](state_trace/workshop-t700-needlejet-sortie-contract.md)

Two fresh Turn 770 Workshop replays reproduce the Fungicidal Fusion
Formers recipe, native Apply and production selection. They record the
preview price, 14 actual clicks, and the tooltip remaining over Change
when Escape dismisses the original Hurry quote.
[Fresh Fungicidal Fusion Formers design](state_trace/workshop-t770-fungicidal-formers-contract.md)

Two fresh Turn 750 replays retain 14 scoped research checkpoints from
loading the original save through the Organic Superlubricant selection
and final map. The original Hive target stays 88 while its stored labs
differ from the uninterrupted original. The private evidence also retains
native actor and terrain variation at two checkpoints between the fresh runs.
[Fresh late Hive research](state_trace/ai-hive-late-research-replay-contract.md)

Fresh Turn 760 replays reproduce the Manufacturing Warrens epidemic,
its camera shift, notice and acknowledgment, and all 46 native city
populations at the notice. Worker’s Nest subsequently varies during
settlement. The original source evidence preserves those population
paths alongside the reproducible locations and later populations.
[Fresh Manufacturing Warrens epidemic](state_trace/manufacturing-warrens-epidemic-replay-contract.md)

The original Turn 770 through Turn 780 archive records the Fungicide Tanks
focus and confirmation, applies the Fusion Formers design, and retains the
city queue and treasury after declining the original Hurry quote. It also
records the actual Organic Superlubricant award and Orbital Spaceflight
choice, all seven research records and the next numbered save.
[Turn 780 campaign](state_trace/post-retirement-t780.md)

The original Turn 780 through Turn 790 archive records ordinary production
of Fungicidal Fusion Formers and the unit's home, movement and terrain menu.
Its native survey checks all 1,600 tiles at that boundary. The original
also records a separate Great Clustering epidemic and acknowledgment.
[Turn 790 campaign](state_trace/post-retirement-t790.md)

Two fresh Turn 780 replays reproduce the ordinary Fungicidal Fusion
Formers birth and its original home and HUD. The first interruption
reproduces the Great Clustering epidemic and acknowledgment, matching
all 46 city sites and populations at the directly comparable stages.
[Fresh Fungicidal Formers birth and epidemic](state_trace/gaian-fungicidal-formers-replay-contract.md)

The original Turn 790 through Turn 800 archive records the Formers’
activation retry, three actual movement inputs, and the original Plant
Fungus replacement confirmation. It follows native work and tile fields
through planting and removal, and records the Orbital Spaceflight award
and Advanced Spaceflight choice through the next numbered save.
[Turn 800 campaign](state_trace/post-retirement-t800.md)

Two fresh Turn 790 replays reproduce the native Former selection, three
movement steps, original Farm replacement confirmation and the first
completed Plant Fungus. The trace records the input focus, all observed
work counts and the exact Farm and fungus item changes.
[Fresh Plant Fungus completion](state_trace/gaian-plant-fungus-replay-contract.md)

The original Turn 800 through Turn 810 archive follows Cultivate Farm to
restoration of the complete prior tile row and records a second ordinary
Fungicidal Fusion Formers birth. The original Hercules notice has its own
viewport measurement and two transient neutral unit locations.
[Turn 810 campaign](state_trace/post-retirement-t810.md)

Two fresh Turn 800 replays reproduce both the second Formers birth and
Cultivate Farm on the original owned plot. All eight direct checkpoints
retain both home sites and the complete restored native tile row.
[Fresh Farm restoration and second birth](state_trace/gaian-restore-farm-replay-contract.md)

The original Turn 810 through Turn 820 archive records the Aerospace
Complex catalogue and queue change, Advanced Spaceflight award and
Silksteel Alloys choice. One original Hive city snapshot retains population
4 and five specialists. Its derived worker count is unavailable at that
boundary and the next standard readback recovers it.
[Turn 820 campaign](state_trace/post-retirement-t820.md)

Two fresh Turn 810 replays reproduce the original Workshop footer and
Cancel route, then choose Aerospace Complex. Seven measured inputs
retain their original focus, temporary tooltip, queue, native stocks and
treasury readbacks.
[Fresh Aerospace Complex production choice](state_trace/workshop-t810-aerospace-production-contract.md)

The original Turn 820 through Turn 830 archive retains both cancelled
production catalogues, Living Refinery authorization, and two observed
Hive queue sites. It locates the original Hercules recession and the
changed native city census through the next numbered save.
[Turn 830 campaign](state_trace/post-retirement-t830.md)

Two fresh Turn 820 replays reproduce the Hive’s Living Refinery
authorization and the first settled Proletarian Knot queue. They
retain the same project registry and native research readings, with
the original actor and city differences preserved across runs.
[Fresh Living Refinery authorization](state_trace/ai-hive-living-refinery-replay-contract.md)

The original Turn 830 through Turn 840 archive records the Living
Refinery installation and next actual asteroid notice. Its native
location index retains both project slot readbacks, four removed city
sites, 25 changed contours and all surviving-city intake locations.
[Turn 840 campaign](state_trace/post-retirement-t840.md)

Two fresh Turn 820 replays retain both original Gaian production
catalogues and the measured Oak scroll and return. Both Cancel actions
preserve the existing city queues. The trace retains their 12 observed
clicks, focus and the measured production cards.
[Fresh post-Spaceflight catalogues](state_trace/workshop-t820-spaceflight-catalogues-contract.md)

The original Turn 840 through Turn 850 archive records the ten-year dust
interval, the abatement notice and stored energy at all 41 surviving city
sites. It also retains the original Silksteel Alloys award, Photon/Wave
Mechanics choice and ordinary Hab Complex completion.
[Turn 850 campaign](state_trace/post-retirement-t850.md)

Two fresh Turn 830 replays reproduce both original notices. The Living
Refinery completes one native year earlier in the fresh runs. The
asteroid notice still occurs at native 840. The same city sites disappear
and the same 25 tiles change contour, with different final values.
[Fresh Refinery completion and asteroid](state_trace/ai-hive-refinery-asteroid-replay-contract.md)

The Turn 850 through Turn 860 archive records Aerospace Complex stock
rising by one mineral per year in Children of Earth. It also retains the
Living Refinery location, native research and all ten observed Turn
Complete clicks linked to measured controls in the same year.
[Turn 860 campaign](state_trace/post-retirement-t860.md)

The Turn 860 through Turn 870 archive locates the Aerospace Complex
installation at Children of Earth. The later picker offers Sky Hydroponics
Lab and Orbital Power Transmitter. Confirming the transmitter changes the
capital queue and ordinary production raises its mineral stock to five.
The recorded research award and chooser show Photon/Wave Mechanics and
Monopole Magnets. Fifteen original inputs link to measured controls,
including nine of the ten recorded Turn Complete clicks.
[Turn 870 campaign](state_trace/post-retirement-t870.md)

Two fresh Turn 850 originals start from Laser Infantry, select Silksteel
Armor and register Silksteel Sentinels in native slot 71. A real scroll
in Children of Earth shows both designs at zero turns. Cancel preserves
Aerospace Complex and its 49 minerals. The trace records 12 original
Workshop and production clicks, focus, city positions and treasury.
[Fresh Silksteel design and production offer](state_trace/workshop-t850-silksteel-armor-contract.md)

The Turn 870 through Turn 880 archive records the 364-energy hurry
payment and the original Orbital Power Transmitter launch on the next
turn. Four complete Satellite Summaries locate 140 faction counter
readings. The trace preserves 533 city intake locations, the two distinct
payment controls, and the original Oak Fusion Speeder Probe Team birth
and home location.
[Turn 880 campaign](state_trace/post-retirement-t880.md)

Two fresh Turn 860 replays record both sides of the actual Aerospace
Complex installation. The pre-installation catalogue has 23 native
options. The later catalogue has 24 and offers both orbital projects.
The trace binds the actual transmitter selection and its unchanged
zero mineral stock to 16 recorded mouse inputs.
[Fresh Aerospace installation and orbital choice](state_trace/children-of-earth-aerospace-replay-contract.md)

The original campaign event query now locates design registry changes
by source and native slot. The original records through MY2981 include
1,135 changes across global and faction blocks, with 533 in the Hive
block.
[Original campaign events](state_trace/original-campaign-longitudinal.md)

Two fresh Turn 850 originals confirm the Silksteel Sentinels project at
Children of Earth and build it in one ordinary turn. The original unit
spawns at (0,38) with home slot 39. The design becomes prototyped. The
trace records the four original clicks, city stock, all faction reserves
and the original build message.
[Fresh Silksteel Sentinels birth](state_trace/workshop-t850-silksteel-production-contract.md)

The Turn 880 through Turn 890 archive records Sky Hydroponics Lab
selection, the 380-energy payment and the original next-turn launch.
It retains every measured Satellite Summary counter and the first
Gaian nutrient increases after settlement. It also locates the
Monopole Magnets award, Nanominiaturization choice and renewed
Hercules perihelion notice.
[Turn 890 campaign](state_trace/post-retirement-t890.md)

Two fresh Turn 870 originals decline the Orbital Power Transmitter
Hurry quote and reopen it. The original amount is 364 credits. The
trace records the unchanged treasury and minerals after decline and
focus, the full payment, next-turn launch and first changed satellite
counter. All 22 original clicks retain their coordinates.
[Fresh transmitter decline and launch](state_trace/children-of-earth-orbital-hurry-contract.md)

The Turn 890 through Turn 900 archive locates the original Former and
the Terraform menus at the sampled farm. Building a road adds one raw
terrain bit. The later Mag Tube order completes after three work
samples and adds a second terrain bit. The trace retains both
original order clicks, the native terrain, eight camera projections
and the two Formers’ final home locations.
[Turn 900 campaign](state_trace/post-retirement-t900.md)

Two fresh Turn 880 originals register Photon Garrison from Laser
Infantry. The original Armor picker shows Photon Wall with shielding
five. The capital shows a 23-turn quote for the new design. The trace
retains the original draft and Apply stages and twelve mouse clicks,
including the final Cancel that preserves the city’s queue and stock.
[Fresh Photon Wall design and production offer](state_trace/workshop-t880-photon-wall-contract.md)

Two fresh Turn 880 originals exercise funded Photon Garrison production.
The full Hurry charge is 144 energy credits. Confirming it raises
stored minerals from one to 24. After one ordinary turn the new unit
spawns at Children of Earth and the design becomes prototyped. The
trace retains the seven original clicks and the birth location.
[Fresh funded Photon Garrison birth](state_trace/workshop-t880-photon-funded-production-contract.md)

The Turn 900 through Turn 910 archive records the same Former crossing
the same two tiles before and after the second Mag Tube is installed.
The matched round trip spends two movement points before the connection
and zero afterwards. The trace locates both Hive Sky Hydroponics Lab
launches at U.N. Headquarters and the Gaian Nanominiaturization award
and Industrial Nanorobotics choice.
[Turn 910 campaign](state_trace/post-retirement-t910.md)

Two fresh Turn 890 originals build the road and then the first Mag Tube
at the sampled farm. Both retain the highlighted Menu button before the
second click opens the later Terraform menu. The trace records all 14
original mouse actions, work progression, terrain and recovery of
movement on the same tile.
[Fresh road and Mag Tube construction](state_trace/gaian-road-mag-tube-replay-contract.md)

The Turn 910 through Turn 920 archive records the original Hovertank
chassis, Recon Tank design, paid production, next-turn appearance and
first movement. Three original Hive launches raise the report’s Sky
Hydroponics Lab count from two to five. Their builder locations and the
separate Locusts of Chiron queue and actor observations remain visible.
[Turn 920 campaign](state_trace/post-retirement-t920.md)

Fresh Turn 910 originals record Algorithmic Enhancement in Workshop
and its native draft through reopening and Cancel. Another pair pays the
original 19-credit Hurry quote at Resplendent Oak and records the next
turn’s enhanced Probe Team at its home tile. The first pair also records
Oak’s original specialist-code update on opening the city. Both routes
retain their original input locations.
[Fresh Algorithmic Enhancement offer](state_trace/workshop-t910-algorithmic-probe-contract.md) ·
[Fresh funded enhanced Probe Team](state_trace/workshop-t910-algorithmic-funded-production-contract.md)

Fresh Turn 900 originals record two Hive Sky Hydroponics Lab launches
from Society Grid. The uninterrupted original records both at U.N.
Headquarters. The trace retains four measured Satellite Summaries,
both cities’ native production and intake, and the 31 original mouse
inputs. The companion notes retain genuine late replay differences.
[Fresh Hive Hydroponics launches](state_trace/ai-hive-hydroponics-replay-contract.md)

Two fresh Turn 920 originals select the Hive and its Sky Hydroponics Lab
in Orbital Attack View. Pressing Attack opens the original notice that
Gaia has zero Orbital Defense Pods. Acknowledgment preserves both
selections through the tab round trip and the report closes to the same
world state. The trace retains all eleven original clicks and 35
satellite values before and after the attempt.
[Fresh Orbital Attack refusal](state_trace/orbital-defense-zero-pod-replay-contract.md)

Two fresh Turn 920 originals add Photon Wall to the existing Recon Tank
recipe, creating Photon Evasive with the Hovertank chassis and a
40-mineral prototype quote. The original Oak picker shows zero turns
with 42 stock. The first pair records the two designs and twelve original
clicks through the actual Cancel.
[Fresh Photon Wall Hovertank offer](state_trace/workshop-t920-photon-hovertank-contract.md)

The Turn 920 through Turn 930 archive follows six original Hive Lab
notices at U.N. Headquarters and Society Grid, with measured Hive
satellite totals rising from 5 to 11. It records both Orbital Attack
targets, the original zero-pod guard and return to the map, the Commlink
quit cancellation while one turn is queued, Oak's Hologram Theatre
completion, and the original Industrial Nanorobotics award and selection
of Adaptive Economics. The location index binds the native widgets and
paint to their own frames and preserves six named builder sites and 37
original pointer inputs. The recovered Turn 930 save reaches native 931
with 41 cities and 313 units across all seven factions.
[Turn 930 campaign](state_trace/post-retirement-t930.md)

Two fresh Turn 930 originals open Commlink and show Yang's Treaty and 17
Council votes. Escape opens Quit with No selected. The original OK
dismisses Quit and leaves Commlink open, then its close returns to the
same map and year. The trace retains the three original click locations
and measured controls through quit cancellation.
[Fresh Commlink quit cancellation](state_trace/sunspot-commlink-quit-replay-contract.md)

Two fresh Turn 920 originals queue Photon Evasive with 42 stored minerals.
One ordinary turn pauses at the Hive Lab and Sunspot notices, then
produces the unit at Resplendent Oak. Design 72 becomes prototyped. Its
first east movement enters a friendly stack with the Recon Speeder
unchanged. The trace retains all eight original pointer inputs and both
native and viewport locations for the new unit.
[Fresh Photon Evasive birth and movement](state_trace/workshop-t920-photon-hovertank-production-contract.md)

Fresh Turn 930 originals confirm the 11 available Infantry abilities
and reproduce the Paradrop preset's technology refusal. A genuine
Artillery preset creates a Shard Battery, and the original full
368-credit Hurry produces it at Resplendent Oak after two Hive notices.
The first-use tutorial and active Long Range Fire row are measured.
Both original runs retain the same 22 click locations.
[Fresh Paradrop and Shard Battery presets](state_trace/workshop-t930-paradrop-artillery-presets-contract.md)

Fresh Turn 930 originals reproduce the Shard Battery birth, then enter
Long Range Fire. The original refuses the out-of-range tile and accepts
the farm two spaces away after a separate canceled targeting attempt.
The successful order removes the farm's native item bit, spends six
movement points, and clears selection. The index preserves the actual
pointer motions and four original clicks.
[Fresh Shard Battery targeting and bombardment](state_trace/workshop-t930-shard-battery-targeting-contract.md)

Fresh Turn 930 originals reproduce the spent Shard Battery, its native
stack activation, the same-turn refusal, and the next ordinary turn's
restored fire order. The original reports a failed bombardment when
firing again at the cleared farm tile and spends six movement points.
The trace preserves the actor slot at each observation, 11 original
clicks, and the pointer move to the cleared target.
[Fresh Shard Battery turn recovery](state_trace/workshop-t930-shard-battery-recovery-contract.md)

Two fresh Turn 930 originals separately move the pointer over Yang's
contact and click it. The original hover highlights the row. The click
leaves the list open and call fields at zero across 17 samples per
replay. Commlink closes to the same map and year. The trace retains
the actual hover, clicks, and measured highlighted row.
[Fresh Yang Commlink hail](state_trace/t930-yang-commlink-hail-contract.md)

The Turn 930 through Turn 940 archive records the original 252-credit
Hab Complex payment, native completion, and growth from seven to eight
at Children of Earth. It locates the newly worked tile at (38,38), all
three original Hive mining launches, four Lab launches, and the original
Nano Factory installation at The Colony. The report shows Hive Nessus
Mining Stations rising from zero to three. All seven original faction
slots retain their annual research and map observations.
[Turn 940 campaign](state_trace/post-retirement-t940.md)

The Turn 940 through Turn 950 archive records the original Robotic
Assembly Plant payment, installation, and persistent mineral fields.
It preserves the Hive's eleven Nessus launches, the disappearance of
Laborer's Throng, and the Planetary Energy Grid authorization at
Sparta Command. A directly verified original acknowledgment bridges
one native workforce observation boundary. The original raw fields,
next strict settlement, Adaptive Economics award, Probability Mechanics
choice, and all 40 final named city locations have linked sources.
[Turn 950 campaign](state_trace/post-retirement-t950.md)

The Turn 950 through Turn 960 archive keeps 49 original checkpoints,
48 physical pointer inputs, and seven faction slots. The original
Laboratory report changes from eight to nine labs per turn after
applying 60 percent Labs, and the annual native research advances
from 13 to 103. The three Hive market deadlines have matching native
and painted readings. The index includes both HQ sites, 123 native
Social widgets in each of two coordinate spaces, 18 city Labs samples,
13 Hive Power builder sites, and the capital's newly worked tile.
Sparta Command retains the installed Planetary Energy Grid at the
final original Save Game checkpoint.
[Turn 960 campaign](state_trace/post-retirement-t960.md)

The Turn 960 through Turn 970 uninterrupted archive keeps 54 original
checkpoints and 58 original physical inputs. It records six painted
Hive market deadlines, the three exact exceptional workforce rows
at the original Prometheus epidemic, and the strict observation
recovery. Reserves fall from 49 to zero while both original Energy
Banks reports retain income 9, maintenance 16, and the same installed
facilities at both Gaian city sites. All seven original faction slots
and 513 final units remain tied to the settled native map.
[Turn 970 campaign](state_trace/post-retirement-t970.md)

The Turn 970 through Turn 980 campaign preserves the original
Probability Mechanics award and the four measured research title
positions. Choosing Nanometallurgy carries five labs into target 15,
which reaches 63 at the final settlement. Nine original Hive market
notices retain their painted dates and native deadlines. The trace
covers 76 checkpoints, 78 physical inputs, 132 installed facility
sites and the original Save Game panel. The final map has 571 units.
[Turn 980 campaign](state_trace/post-retirement-t980.md)

The Turn 980 through Turn 990 campaign preserves 99 checkpoints and
96 journal inputs. The original Hercules recession follows the
measured onset by 20 native years. Ten original Hive market notices
and 93 passive native economic readings preserve the observed timing,
balances, stakes, and deadlines. The final Save Game records 40 cities
and 593 units with all seven original faction slots.
[Turn 990 campaign](state_trace/post-retirement-t990.md)

The Turn 990 through Turn 1000 campaign preserves 58 checkpoints and
52 journal inputs. Nanometallurgy awards native technology 15 in MY3098,
and the original Matter Compression choice sets target 19. At Oak,
the original haze notice names a ten-year penalty. Direct city intake
samples show two energy at settlement compared with three in the notice.
Ten original Hive market notices and the four-digit Save Game preserve
their observed states. The final map records 40 cities and 633 units.
[Turn 1000 campaign](state_trace/post-retirement-t1000.md)

The Turn 1000 through Turn 1010 campaign preserves 48 checkpoints and
43 physical inputs. The later journal resolves the previous Save Game
confirmation to its measured original control. The original MY3110 hail
notice names Hive U.N. Headquarters. Exactly six native map sites lose
the Solar Collector bit and retain that change through MY3111. Eleven
local haze measurements track Oak energy returning to three after the
raw city byte reaches zero. The final original save has 40 cities and
772 units across all seven native faction slots.
[Turn 1010 campaign](state_trace/post-retirement-t1010.md)

The Turn 1010 through Turn 1020 campaign preserves 48 checkpoints, 44
physical inputs and 11 settled faction and queue samples. Across those
samples the Hive roster grows from 751 to 908, with design 131 ECM Stasis
Garrison growing from 455 to 572. The original catalogue indexes 161
queued city readings for that design. Three exact pending and settled
Hive reserve pairs retain their recorded balances and active market state.
The final original save has 40 cities and 928 units across all seven slots.
[Turn 1020 campaign](state_trace/post-retirement-t1020.md)

The Turn 1020 through Turn 1030 campaign preserves 52 checkpoints and
47 original inputs. Matter Compression awards native technology 19 in
MY3122. The original two-card chooser offers Unified Field Theory, and
selecting it sets target 20. Four original Geosynchronous Survey Pod base
facility notices retain their actual controls and native cities. A later
installed-facility read identifies the same four sites. The final save
preserves 40 cities and 1,099 units across all seven native faction slots.
[Turn 1030 campaign](state_trace/post-retirement-t1030.md)

The Turn 1030 through Turn 1040 campaign preserves 46 checkpoints and
42 physical inputs. The original MY3140 HUD reports a Habitation Dome
requirement at Children of Earth. Four native samples keep its population
at 14. A separate original facility reading confirms Hab Complex and
checks that the Dome is absent. The Yang Mine Survey Pod notice matches
an installed local facility. An exact native 1034 market pair retains the
same 48,758 Hive credits at both endpoints. The final save holds 40 cities
and 1,310 units across all seven native faction slots.
[Turn 1040 campaign](state_trace/post-retirement-t1040.md)

The Turn 1040 through Turn 1050 campaign preserves 52 checkpoints and
46 original inputs. Unified Field Theory is awarded in MY3146, and the
original Super Tensile Solids choice sets target 31. The Hive authorizes
and completes The Theory of Everything at U.N. Headquarters. Six native
queue readings preserve the same city site. Other actual observations
include the first sampled stake of 1,033, the original MY3150 Hercules
notice and its native-life samples, and the verified 106-save cadence.
The final map has 40 cities and 1,365 units across all seven native slots.
[Turn 1050 campaign](state_trace/post-retirement-t1050.md)

The original location index now includes 116 registered Turn 920
Workshop rectangles, the Hovertank title glyph, and 24 original
Terraform menu separators. It also exposes the named original city
queue sites whose measured catalogue lacks a label for the active
project. Each queue site uses its own original receipt and native slot
across the recorded campaign. The native window geometry keeps its
original local and viewport coordinates.
[Late Workshop and city location checks](test_late_workshop_city_locations.py)

Two fresh Turn 930 originals reproduce the 252-credit Hab Complex
payment at Children of Earth. Both record facility 24 during the
completion notice, the settled city queue, and growth to eight at
MY3035. The native worker adds tile (38,38) and the original city
screen reads nutrient intake and use of 24 and 16. The replay keeps 22
original pointer inputs, four Hive notices, and the original differences
from the uninterrupted campaign.
[Fresh Hab Complex purchase and growth](state_trace/t930-children-of-earth-hab-complex-contract.md)

Two fresh Turn 940 originals reproduce the 292-credit Robotic Assembly
Plant purchase at Resplendent Oak. Both record facility 19 already
installed during the completion notice. At settlement, adjusted mineral
intake rises from two to three and surplus from one to two, with the
same raw intake. The readings persist at MY3043. The trace keeps both
original Hive mining notices and 18 original click locations.
[Fresh Robotic Assembly Plant purchase and effect](state_trace/t940-oak-robotic-assembly-contract.md)

Two fresh Turn 940 originals record the original Social Engineering
allocation draft, Cancel, and OK. Opening the panel changes two
specialist assignments at Resplendent Oak before either arrow click.
Those assignments persist across Cancel. In that city state, the
original Laboratory Summary reads eight labs per turn at 50 percent
Labs and nine at 60 percent. An ordinary turn advances native research
from 144 to 153 on the same target. The trace preserves 29 real clicks.
[Fresh research allocation](state_trace/t940-labs-allocation-contract.md)

Two fresh Turn 950 originals follow the Hive's Planetary Energy
Grid at Sparta Command from one stored mineral through its original
completion notice in MY3055. The native registry already identifies
Sparta Command while the original queue still shows the Grid. The
following notice and settled map show Pressure Dome with 52 minerals.
The trace keeps all six original Hive notices and ten physical clicks.
[Fresh Hive Planetary Energy Grid](state_trace/t950-hive-energy-grid-contract.md)

Four fresh Turn 950 originals record two matched runs with a Labs
increase and two with unchanged spending. By MY3053, the increased
Labs route has 31 research and 105 energy. The unchanged route has
29 research and 109 energy. The original Hive notice sequence,
policies, treasury and recorded market fields agree across these
scoped routes. The trace retains all 25 original clicks.
[Fresh research allocation and Hive comparison](state_trace/t950-allocation-market-contract.md)

Two fresh Turn 950 originals follow the Planetary Energy Grid through
completion and the first ordinary follow-up. All 40 direct city
facility flag sets agree at the completion boundary. Twenty-two of 38
Hive cities have a direct Energy Bank flag through MY3056. The original
Datalinks article describes a free Energy Bank at every base and 25
percent higher Stockpile Energy returns. Separate direct readbacks
preserve the stored city energy fields and faction reserves. The trace
keeps 19 original clicks, including navigation into the article.
[Fresh Grid energy and Datalinks](state_trace/t950-grid-energy-contract.md)

Two fresh Turn 960 originals restore the Hive's market stake of 1,374
and native deadline of 980. Four ordinary turns reproduce original
market notices for MY3082 and MY3084, with stakes 1,358 and 1,342.
The 13 checkpoints keep native research, both headquarters, six
orbital build sites, and the 12 measured turn and acknowledgment
clicks.
[Fresh Hive market through Load](state_trace/t960-market-load-contract.md)

Two fresh Turn 950 originals design a Super Former, change Oak's
active production, decline an unaffordable 144-credit Hurry quote,
and pay the later 96-credit full quote after three ordinary turns.
The original next turn produces the unit at Oak (4,38), native home
slot 39. The city Support view advances from one to two paid support
markers while mineral surplus drops from two to one. The trace keeps
39 checkpoints and 36 original clicks, including both Oak map picks.
[Fresh Super Former birth and support](state_trace/workshop-t950-super-former-stock-contract.md)

Two fresh Turn 960 originals follow Gaian reserves to zero over six
ordinary turns from the matched market prefix. The final four settled
years keep the native maintenance counter at 16 and both cities retain
their installed facilities. The original shows five riot notices and
the Prometheus epidemic. The trace keeps 42 actual viewport inputs,
280 named facility-site samples, and the original budget and market
readings.
[Fresh depleted reserves and upkeep](state_trace/t960-maintenance-contract.md)

Two fresh Turn 950 originals reproduce the Super Former's birth and
follow it to farm tile (5,37). The original Terraform menu offers a
four-turn Soil Enricher and six-turn Condenser. The Soil Enricher job
completes after three ordinary advances from assignment. Original
work counters, the cleared job, the terrain bit and the displayed
improvement all match the repeats. Fourteen actual clicks resolve to
their original controls.
[Fresh Soil Enricher construction](state_trace/workshop-t950-soil-enricher-contract.md)

Two fresh Turn 970 originals confirm that selling Oak's Robotic
Assembly Plant pays 100 credits, clears the installed facility, and
drops adjusted mineral intake from three to two. The original Energy
Banks report changes projected maintenance from 16 to 12 in the
same year. The native counter reaches 12 after an ordinary turn,
with 99 credits left. The trace keeps 31 original physical inputs,
including the Oak map pick and its direct native tile.
[Fresh Oak facility sale and upkeep](state_trace/t970-oak-sale-contract.md)

Two fresh Turn 950 originals choose Condenser from the verified Super
Former Terraform menu. The job completes after five ordinary advances.
The target gains the original Condenser item bit, and 18 original map
cells show climate-byte changes at settlement. The trace preserves
all 15 actual controls and both native and viewport coordinates for
each of those 18 cells.
[Fresh Condenser construction and climate](state_trace/workshop-t950-condenser-contract.md)

Two fresh Turn 950 originals cancel an active Soil Enricher through
Military Command Nexus. Cancel Orders clears the unit order and the
original worker retains work four. One ordinary turn restores movement
while the original farm and retained work persist. The trace keeps all
eight original click locations and their measured controls.
[Fresh Military Command Nexus cancellation](state_trace/workshop-t950-terraform-cancel-contract.md)

Two fresh Turn 950 originals reopen Soil Enricher after cancellation.
The original quote drops from four turns to three. Reissuing at the
same tile advances stored work from four to eight. Two ordinary turns
complete the improvement. The full recorded native worlds match the
three corresponding uninterrupted checkpoints, and all eight new
physical inputs have measured same-stage controls.
[Fresh Soil Enricher restart](state_trace/workshop-t950-terraform-restart-contract.md)

Two fresh Turn 950 originals choose the enabled land Terraform Up row.
The original Planetary Ecologist quotes four energy with a zero reserve
and offers only OK. After the measured acknowledgment the original
Former retains movement and the selected Farm retains elevation 244 m.
Both physical inputs link to their measured original controls.
[Fresh land Raise Terrain quote at zero reserve](state_trace/workshop-t950-land-raise-shortfall-contract.md)

Two fresh Turn 970 originals reach the Probability Mechanics award,
then select the original Planetary Economics card. Native target 61
starts with five labs and reaches 14 after one ordinary turn. The
trace preserves 28 checkpoints, 27 measured inputs, all four original
research choices, and both HQ locations throughout the recorded route.
[Fresh Probability Mechanics and Planetary Economics](state_trace/t970-probability-research-contract.md)

Two fresh Turn 980 originals expose both complete city catalogues.
Children of Earth offers Tachyon Field with Perimeter Defense installed.
Oak offers Perimeter Defense in its 24-entry list. The original Workshop
Probability Sheath draft changes the Shard Rover armour rating from
two to six and its quote from 72 to 120 minerals. All 11 original
clicks, including both independent map projections, are indexed.
[Fresh Tachyon Field catalogues and Probability Sheath](state_trace/t980-tachyon-field-contract.md)

Two fresh Turn 980 originals apply a Probability Sheath Shard Rover,
then queue the exact unprototyped design at Oak. The queue retains one
mineral and the sampled stored economy falls from six to five. Original
Hurry quotes 1,892 energy. Its partial-payment field allows zero, and
Cancel preserves the original post-queue state. The trace keeps all 13
measured physical clicks and the original Oak map site.
[Fresh Probability Sheath Apply and zero-reserve Hurry](state_trace/t980-probability-rover-apply-contract.md)

Two fresh Turn 1000 originals load the exact post-Nanometallurgy original
save and expose six eligible abilities for a Foil Transport draft. Repair
Bay sets the original ability field and raises the displayed quote from
24 to 32. Apply adds one original Repair Fusion Transport in vacant slot
72 and preserves the other 183 designs. All eight physical clicks link
to measured original controls, and the five focus changes have their
own original rectangles.
[Fresh Repair Bay Workshop eligibility and Apply](state_trace/t1000-repair-bay-contract.md)

Two further fresh Turn 1000 originals replay the certified Repair Bay
Workshop route and inspect both stock original city production lists.
Two measured pages at each city expose all 25 Children of Earth and
24 Oak choices. Both omit the registered transport. Cancel preserves
existing Stockpile Energy queues and mineral stocks. The trace preserves
eight original physical input points, six direct controls, and both
original city map picks.
[Fresh Repair Fusion Transport production limits](state_trace/t1000-repair-catalogue-contract.md)

Two fresh Turn 1030 originals apply Neutronium Armor to the vacant
Shard Rover design. The original material and prototype quote rises
from 72 to 144 minerals. Oak offers and queues the registered design,
with one stored mineral, surplus two and zero credits. The original
production card estimates 72 turns. Nine physical inputs resolve
with measured controls and the independent original Oak map pick.
[Fresh Neutronium Armor and Oak production](state_trace/t1030-neutronium-contract.md)

The next consecutive original campaign through MY3161 preserves 46
checkpoints and all seven factions across eleven settled worlds. The
terminal has 40 cities and 1,521 units. At Leader’s Horde [19,5], the
original Survey Pod notice, queue and installed facility have local
native evidence. Hive treasury moved from 127,071 to 31,785 with the
same stake and deadline. This endpoint is 18 credits above the rounded-down
quarter. The archive retains the earlier measured quarter and unchanged
cases. The archive verifies 107 scheduled saves for the primary game.
[Original MY3151–MY3161 campaign](state_trace/post-retirement-t1060.md)

The separate original Oak Workshop fork follows the queued Shard Rover
through twenty ordinary years. Two fresh originals match the first
batch, and one genuine isolated reload continues the second. Oak gains
two minerals each year to reach 41, with project 72 still active and
no Shard Rover at MY3151. The resumed game records original research and
Hive construction notices. The later save verifies the original’s
embedded path uses the isolated writable shadow, and the primary saves
remain byte-exact.
[Original Oak production and save milestones](state_trace/oak-production-milestones.md)

The original MY3161–3171 campaign includes all factions across eleven
settled maps and 49 journal points. It records the actual Super Tensile
Solids award, Frictionless Surfaces choice, three original Society Grid
orbital notices, the Discipline Tubes local Survey Pod, and the original
Hercules recession notice. The Space Elevator remains queued at the
Hive headquarters in both observed authorization samples. The original
primary game verifies its 108th scheduled save.
[Original MY3161–3171 campaign](state_trace/post-retirement-t1070.md)

Two fresh originals match the scoped Thermal Borehole route through
MY3067. The trace preserves the original Farm replacement warning,
Cancel and Continue, worker progress through eleven ordinary turns,
completed terrain at [5,37], and five original nearby climate changes.
The local work and terrain match while late rival activity varies. Four
strict late workforce reads remain unsupported, with exact affected
native cities and supported local readings retained.
[Original Thermal Borehole work and completion](state_trace/workshop-t950-thermal-borehole-contract.md)

A separate bounded original MY3171 sidecar opens the production picker
at Children of Earth [0,38] with population 14. The original offers
Habitation Dome and shows the measured focus and Cancel. All five input
points retain their physical source frames. The native map before and
after the interaction is byte-exact, with Stockpile Energy unchanged.
[Original Habitation Dome availability and Cancel](state_trace/habitation-dome-availability.md)

The isolated original Oak continuation verifies the thirtieth and
fortieth ordinary turn saves. Oak reaches 81 minerals with the original
Shard Rover still queued and no design-72 actor. The trace preserves the
actual Super Tensile Solids award, Frictionless Surfaces choice, and Hive
Space Elevator notice in this separate original world. The native save
path remains private and the earlier saves stay byte-exact.
[Original Oak onward milestones](state_trace/oak-production-milestones.md)

The original MY3171–3181 campaign verifies construction and persistence
of the Hive Space Elevator at its headquarters [14,60]. It preserves the
actual market stake increase from 1,033 to 1,072 and all seven factions
across eleven settled maps. Forty-seven chronological input points include
the five measured same-year availability actions and the previous save
confirmation. The primary game verifies its 109th scheduled save.
[Original MY3171–3181 campaign](state_trace/post-retirement-t1080.md)

The original MY3181–3191 campaign records a severe hail notice at Hole
of Aspiration [1,7] and 21 measured native radius tiles. Two original
Solar Collector bits disappear at [0,6] and [3,5]. The whole-grid count
moves from nine to seven and holds through the last sample. The original
primary game verifies its 110th scheduled save.
[Original MY3181–3191 campaign](state_trace/post-retirement-t1090.md)

The isolated original Workshop campaign verifies saves at fifty and
sixty ordinary turns, with 101 and 121 minerals in the unchanged Shard
Rover queue. The original reload restores the exact source checkpoint,
and both later histories preserve distinct rival and actor readings.
The original Workshop fork’s Space Elevator build notice is located at
Sparta Command. Its two new saves are confined to the private shadow.
[Original Oak fiftieth and sixtieth milestones](state_trace/oak-production-milestones.md)

The original Workshop fork produces the Neutronium Shard Rover on
MY3203. Oak changes from 143 stored minerals to one, and design 72
becomes prototyped. The new native unit, measured HUD, actual Hold, two
more genuine saves, and fresh read-only OAK080 reload have original
source evidence. The same fork records the original asteroid notice,
three missing Hive city sites and 18 measured contour changes.
[Original Shard Rover birth and persistence](state_trace/oak-production-milestones.md)

The original MY3191–3201 campaign records the actual Frictionless
Surfaces award and the sole subsequent Secrets of the Human Brain choice.
The original asteroid notice at Proletarian Knot links to measured terrain
and three missing native city sites, and the post-strike dust and city
intakes have direct native receipts. One separately measured original
checkpoint contains 2,048 actors. The primary game verifies 111 scheduled
saves and finishes this interval at 37 cities and 1,674 native actors.
[Original MY3191–3201 campaign](state_trace/post-retirement-t1100.md)

Two fresh originals reload the exact protected TRACE1070 save and
confirm Habitation Dome in the original production picker. Children of
Earth changes from Stockpile Energy to facility 25 in its queue. After
one ordinary original turn, capital population stays 14, mineral stock
and surplus stay zero, and the original facility list stays unchanged.
The trace keeps each measured load, production and dialog input.
[Original Habitation Dome queue and first turn](state_trace/workshop-t1070-dome-queue-contract.md)

Two fresh originals reload the exact OAK080 save and inspect its completed
Shard Rover in the Workshop. The original shows “Prototype Complete” and
its measured material quote. The original map action activates the held
Rover and one eastward move changes its native tile [4,38] to [6,38], while
the nearby Recon Speeder remains. Both original runs preserve the input
save, all other native actors and the recorded interface locations.
[Original Shard Rover Workshop and movement](state_trace/oak-shard-rover-workshop.md)

Two fresh originals match the capital worker release from [1,37] and
assignment to [1,41], after the verified Habitation Dome queue route.
The original city shows the corresponding portraits, resource markers,
nutrient and Psych changes, and later restored workforce count. The
Dome queue and zero mineral surplus persist on the same original year.
[Original Dome workforce relocation](state_trace/workshop-t1070-dome-workforce-contract.md)

Two fresh originals independently move the protected OAK080 Shard Rover
from Oak to Children of Earth and use the enabled Set Home Base action.
The original keeps native movement spent at six and moves the Rover
from Oak’s support list to the other city. Mineral surplus is unchanged
at the command boundary. The later city screens show Children of Earth
at minus one and Oak at two, with the original support rosters attached.
[Original Shard Rover home-base transfer](state_trace/oak-shard-rover-rehome.md)

The original MY3201–3211 campaign records dust abatement and the two
Gaian cities’ measured energy restoration. The same live original
continued after runtime files were restored. Two genuine original
Windows driver acknowledgments fill the physical input evidence at the
riot prompt, with their independently measured original frame controls.
The normalized record preserves the campaign journal’s missing rows and
verifies 112 scheduled primary saves.
[Original MY3201–3211 campaign](state_trace/post-retirement-t1110.md)

Two fresh originals match the sampled Shard Rover Go To Home Base
route from [2,38]. The enabled original action immediately uses the
remaining movement. The observed destination is Children of Earth
[0,38] while the assigned home still resolves to Oak [4,38]. The route
preserves the original transient coordinates and order before it clears.
[Original Shard Rover Go To Home Base](state_trace/oak-shard-rover-go-home.md)

Two fresh originals also issue Go To Home Base from east of Oak at
[6,38]. This route reaches Oak at [4,38] and clears order 24 in the same
year. The east and west captures preserve the native transit sequence,
the distinct endpoints, and the original viewport positions used to
inspect each sampled segment.
[Original Shard Rover east route](state_trace/oak-shard-rover-go-home-east.md)

The original MY3211–3221 campaign verifies 113 scheduled primary saves.
It records all seven factions across eleven settled maps and reaches 37
cities and 2,007 actors at the last native sample. The capital loses an
observed nutrient resource at [0,38]. Its pending intake remains 42 and
the first settled intake reads 40. The trace preserves all 21 observed
radius tiles, three Hive orbital completion notices and nine associated
queue phases at Society Grid [17,13]. Twenty original capital riot
inputs resolve to their same-frame Proceed or OK controls.
[Original MY3211–3221 campaign](state_trace/post-retirement-t1120.md)

Two protected TRACE1070 pairs exercise the shared city tile [3,37].
Clicking it from Children of Earth while Oak works it preserves both
original workforces and the resource panel. A second pair releases it
from Oak before assigning it at the capital. The two city views preserve
the distinct input locations, marker changes, workforce counts and
resource balances. Both production queues retain their project and stock.
[Blocked original shared-tile click](state_trace/workshop-t1070-dome-overlap-contract.md) ·
[Original two-city worker transfer](state_trace/workshop-t1070-dome-transfer-contract.md)

Two fresh OAK080 runs record the completed Shard Rover’s Obsolete and
reactivation controls, including eleven roster scroll clicks and three
separate views of the original production list. Marking Obsolete hides
the design from that list. Reactivating it restores the prior 26 offers
and focus while the operating unit and Oak’s current build stay in
place. The separately measured Retire prompt shows one operating unit
and the default acknowledgment preserves it.
[Original Workshop status and catalogue](state_trace/oak-shard-rover-workshop-status.md)

The original MY3221–3231 campaign retains 114 scheduled primary saves,
an actual Secrets of the Human Brain discovery and the subsequent
Planetary Economics selection. The solar storm notice, energy transition,
four Satellite Survey views and 78 orbital completion notices preserve
their observed original frames and measurements. Twelve notices also
resolve to original city and queue records. The remaining notices retain
their own native census and exact original acknowledgment geometry.
[Original MY3221–3231 campaign](state_trace/post-retirement-t1130.md)

The original MY3231–3241 campaign verifies 115 scheduled primary saves.
It records the industrial-collapse counter at Resplendent Oak returning
to zero before the first settled mineral intake returns to two. The
same trace captures Oak’s separate Children’s Creche protest, its
native facility bit, and two Morgan Collections orbital project
notices and queue transitions. The original Save confirmation controls
resolve to their measured pre-action frames.
[Original MY3231–3241 campaign](state_trace/post-retirement-t1140.md)

## Other gameplay and presentation domains

| Domain | Existing original observations | Scenario families still needed |
| --- | --- | --- |
| Launch, setup and first-city journey | Menu selection/navigation including separate classic Start Game, map size, difficulty, custom rules, faction identity and Planetfall geometry, custom dimensions, roster/faction identity, first base and one turn, opening backdrop samples, sampled pod landing and tutorial paths. [UI inventory](ui/README.md) · [Opening sequence](ui/opening-sequence-contract.md) · [Setup controls](state_trace/setup-controls/contract-v1.md) | Intro playback and skip, complete menu/option branch transitions, map/scenario/save selectors, min/max and rejected inputs, stock expansion and mixed rosters, preference side effects and launch/return paths. |
| Map and exploration | Bounded distance routines, selected generated-world dimensions, road and full-movement fungus traces, first-city tile census, rendered anchors, three zoom levels, eastward pan, and viewport and minimap picking. [Helper contracts](contracts.md) · [Road network](ui/road-network-contract.md) · [Fungus entry](ui/reference-drafts/fungus-full-entry-contract.md) | Additional generation, topology, picking and scroll contexts, additional fog, reveal and shared visibility, altitude and coastlines, landmarks, pods and artifacts, pathfinding and wrapping, map/scenario editor and file round trips. |
| Terrain, terraforming and ecology | Declared land yields and a subset of Former execution, AI Forest completion, menus and road interactions. [Economy contracts](economy/README.md) · [Former work](ui/former-work-contract.md) · [Terraform menu](ui/terraform-menu-work-contract.md) | Sea and advanced orders, work cooperation and automation, completion/cancellation, transport and network infrastructure, height and adjacent effects, ecological damage, random phenomena, sea level and native growth/encounters. |
| Unit orders, travel and support | Selection, Hold/Skip/Wait/Sentry and scoped activation/movement, disbanding and recycling. [UI inventory](ui/README.md) · [Former movement](ui/former-movement-contract.md) · [Unit recycling](ui/unit-recycling-contract.md) | Order/context discovery across unit classes, durable automation, queued routes, stacking and zone restrictions, further naval and air travel, fuel exhaustion, further transport and cargo variants, healing, morale, support/home base, and probe operations. |
| Combat and conquest | Original helper odds and morale, human and Hive attacks, psi, native life, and an ordinary defeated defender followed by a separate Classic ownership transfer. [Defended base capture](ui/classic-conquer-capture.md) | Further air, naval, artillery and stacked combat, retreat, base defense and capture variants, scenario objective completion and conquest victory. |
| Bases, citizens and production | Bounded founding, joining, rename, first-city HUD and citizen choice locations, starvation, startup stocks, switch loss, Choose Production focus, waiting-queue insert and delete, confirmed partial and full Hurry payments and actual Workshop unit births. [UI inventory](ui/README.md) · [Economy](economy/README.md) · [Startup production](ui/initial-production-controls-contract.md) | Multi-city navigation, growth and starvation across conditions, drones/talents/specialists, further allocation and Governor contexts, remaining queue and Hurry branches, facility and Secret Project lifecycles, capture, relocation and loss. |
| Research, economy, social policies and reports | Technology helpers, early progress and two original AI research completions, Laboratory Summary, Datalinks history, Energy Banks and first-turn reserve change, Base Operations and Politics preview, queueing and first-next-turn activation. [Helper contracts](contracts.md) · [Early science](ui/early-science-variants-contract.md) · [Base Operations](state_trace/base-operations-contract.md) | Additional research and unlock paths, policies and cost variants, policy application in other years and factions, Energy/Labs/Psych edits, commerce and inefficiency, maintenance cases, further Datalinks routes, and other reports. |
| Diplomacy, probes, council and endings | First contact, Truce and Treaty, Pact formation and cancellation, trade and borrowing, Probe Team infiltration, Governor and Supreme Leader, Global Trade and Unity salvage. The Economic Victory reaches score, Replay, world exit or continued play. Classic Conquer reaches separate victory and time-limit defeat reports. Transcendence reaches the project chronicle, credits and score. [Trade](ui/planetary-global-trade-vote.md) · [Economic ending](ui/energy-market-ending.md) · [Classic victory](ui/classic-conquer-eradication.md) · [Transcendence](ui/transcendence-projects.md) | Remaining first-contact and negotiation branches, probe missions and counters, further Council outcomes and the Governor call interval, alternate victory and defeat paths, score variants and other post-victory controls. |
| Save/load, settings, maps and scenarios | First-city Save, Cancel and same-process Load, painted selector geometry, and restoration of a retired Workshop design are recorded. One Audio/Visual preference edit covers Cancel and reopening. A fresh Classic single-player Load restores a saved scenario Rover, its remaining movement and all six cities and nine units, with a measured camera recenter. The two cross-edition cases cover acceptance of the tested Classic save in Alien Crossfire and Classic's Load Error for the tested Alien Crossfire save. [Classic fresh load](ui/classic-conquer-save-resume.md) · [Cross-edition load](ui/classic-to-crossfire-load.md) · [Saved-fixture scope](ui/reference-archives/unit-menu-context-saved-v26/README.md) | Other save phases, additional autosave slots and overwrite variants, invalid saves, setup changes and persistent preferences, additional scenario-editor tool branches, map exchange and other save versions across editions. |
| Multiplayer | TCP/IP and Hotseat setup menus, both human handoffs, a protected save and fresh resume, and complete native actors and tiles in the Classic Dogpile views. A protected Play-by-Email save also transfers between private original installations. [Protected save and resume](ui/classic-hotseat-save-resume.md) · [Dogpile world](ui/classic-hotseat-dogpile-world.md) · [Play-by-Email transfer](ui/classic-pbem-transfer.md) | Further rounds and faction combinations, additional Play-by-Email turns, host and join sessions, lobby and role setup, chat, reconnect, network synchronization and failures. |
| Presentation and accessibility | Bounded menu text and ordering, selected HUD values, sampled backdrop/landing visuals. Separate original telemetry proves constructor, destructor and focus/modal writes in an intro-disabled prefix. Repeat-backed captures enumerate the upper map and lower HUD registries, including Preferences, Workshop, Social Engineering and the first-city picker transition. Additional captures measure gameplay menus, Datalinks, reports, prompts, first-city tooltips and world anchors. The Classic title, map menus and Workshop have paired 800×600 and 1024×768 location records. The original Main audio control has a paired virtual PCM capture. The startup movie asset lookup is repeat-verified up to the Wine fault. [Opening movie lookup](ui/opening-movie-request.md) · [Opening art](ui/opening-art-contract.md) · [Pod landing](ui/pod-landing-contract.md) · [Presentation capability record](state_trace/presentation-original-capability-v1.json) | Other native roots, unregistered paint, intermediate lifecycle and focus timing, additional viewport sizes and live resize, more tooltips and their timing, typography, animation frame pacing, video, sound and music requests, individual playback, physical devices and timing. Record audio requests and actual playback separately. |
| Installed data and customization | Declared edits to source labels, faction data, rules and production inputs, with corresponding observed changes. [Installed-data and UI scope](README.md) | Broader rule tables, alternate language/encoding, data precedence and invalid inputs, user scenarios/custom factions, prerequisites, and source-dependent presentation or side effects. |

## Capturing the remaining scenarios

1. Freeze the scenario input with the edition, executable and installed-data
   identities, fixture mutations, random controls, input sequence and expected
   checkpoint plan. Use the same original build only where it runs the
   feature under study.
2. At each action checkpoint capture every player's declared state, every
   native unit and base on the map, the acted-on controls and any intervening
   events. Include entities outside the active player's visibility. A world
   snapshot and a presentation event stream have their own completeness checks.
   Distinguish a verified no-change checkpoint from a missing observer.
3. Record through the existing runner with at least two fresh independent
   executions. Bind the accepted output to inputs and the recorder version.
   Preserve partial, divergent and rejected evidence with its cause. Keep raw
   game files and assets in private capture storage.
4. Update the scenario row and list the observed fields, controls, event
   channels, boundaries and exclusions. Add separate cases for positive,
   rejected and canceled transitions, alternate actors and late-game branches
   where applicable. A completion count requires each in-scope scenario family
   and channel to have an explicit verified result or an outstanding entry.

[Reference isolation](AGENTS.md) · [Reference recorder](compare.py) ·
[All-player recorder and replay](state_trace/run.py) ·
[Checkpoint and field contract](state_trace/schema-contract.md)
