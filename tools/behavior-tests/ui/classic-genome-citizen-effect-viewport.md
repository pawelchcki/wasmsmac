# Original Classic Human Genome Project citizen effect at 800×600

In the original compact Conquer game, the completed Human Genome Project
adds a Talent at each of the three measured Spartan cities. The Psych tab
adds a **Secret Projects** row below **Unmodified**. Bunker 118 and Ironholm
each display one Talent. Sparta Command displays one Talent and one Content
citizen. Gaia's High Garden remains at two Content citizens with only the
Unmodified row.

| City | Faction | Native tile | MY2169 Inhabitants | MY2170 Inhabitants |
| --- | --- | --- | --- | --- |
| Bunker 118 | Spartans | `(30,20)` | 1 Content | 1 Talent |
| Sparta Command | Spartans | `(22,26)` | 2 Content | 1 Talent, 1 Content |
| Ironholm | Spartans | `(23,21)` | 1 Content | 1 Talent |
| Gaia's High Garden | Gaians | `(28,12)` | 2 Content | 2 Content |

## Original route

Each capture starts from its own original-generated private Conquer save and
matches the frozen first Artifact link and subsequent 50-mineral contribution.
Before completion, the real previous-city arrow cycles Bunker 118, Sparta
Command and Ironholm with Psych selected. The original Scenario Editor lets
the recorder open Gaia's High Garden in place, view Psych, then close and
deactivate the editor. The original Base Locator Zoom restores Bunker 118.
The same route surveys all four cities after completion. No city settings,
faction ownership or worker assignments are edited during these surveys.

The frozen completion fixture disables Secret Project Movies, sets Bunker
118's mineral stock to 179 through the original editor, deactivates the
editor and advances one ordinary turn using the declared original RNG inputs. All 20 completion checkpoints, including the original project card,
ownership report and Bunker facility entry, are compared with the immutable
completion evidence. The copied source save bytes stay unchanged.

[Case](cases/classic-genome-citizen-effect-viewport.json) ·
[Frozen completion](classic-secret-project-completion-viewport.md) ·
[Recorder](classic_genome_citizen_effect_viewport_original.py) ·
[Exact observation](observations/smac-gog-classic-genome-citizen-effect-viewport.json)

## Locations and native guards

The 800×600 trace locates actual city titles, Psych tabs, modifier labels,
individual portrait frames, arrows, resource flows, facility and queue panes,
the original editor's Gaian map marker and the Base Locator controls. The
gold frames identify the ordinary Worker portrait, called Content in the
citizen summaries. Light frames identify the Talent shown by Secret Projects. Bunker 118 alone displays the
installed project in its own Facilities pane.

| Original element | Measured viewport bounds |
| --- | --- |
| Selected Psych tab | `[466,234,594,254]` |
| Unmodified modifier label | `[467,48,529,57]` |
| Secret Projects modifier label | `[454,87,542,98]` |
| Talent portrait in Psych | `[205,74,235,112]` |
| First Inhabitants portrait | `[268,460,306,508]` |
| Bunker 118 Facilities entry | `[607,72,707,79]` |
| Gaia's High Garden map marker before completion | `[324,3,367,37]` |
| Gaia's High Garden map marker after completion | `[516,3,559,37]` |
| Base Locator Zoom | `[403,190,479,210]` |

Read-only guards compare every measured checkpoint with its native
pre- or post-completion state. They include all six city slots, nine ground
actors, seven faction rosters, selected native tile and waypoint fields, and
verified city facility and worker-allocation fields. The three Spartan cities
keep population, worked-tile masks, specialist counts and measured resource
flows. The original Gaian city's nutrient intake changes from 4 to 5 and its
displayed energy from 87 to 83 over the normal turn, while its measured
citizen mood stays unchanged. Across that turn, the observed Gaian Rover
moves from `(26,14)` to `(27,17)`, and all seven measured faction rosters
retain their city and actor slot membership.

This fixture covers the observed original completion and immediate four-city
readback. Additional non-owner cities, other population and mood combinations,
extended turns and independent native mood offsets remain unmeasured. Raw
saves, screenshots and game logs stay in owner-only private storage.
