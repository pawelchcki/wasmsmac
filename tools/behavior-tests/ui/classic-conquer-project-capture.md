# Original Classic conquest transfers The Weather Paradigm

In the shipped Classic Conquer scenario, the Spartan Rover defeated the
Gaian defender at Gaia's High Garden, then captured the city with a second
north move. Before that move, the normal Secret Project Reports still showed
The Weather Paradigm at the Gaian city. After capture, the report showed the
same project at the same city under Spartan ownership.

## Original setup and transition

Each original 1024×768 run matches the twenty frozen checkpoints through
the stock defended-capture case's ready-to-attack map. The original shipped
scenario is hashed before and after the private session. The recorder opens
the target's actual Edit Base menu, selects Edit Secret Projects, chooses
The Weather Paradigm, and assigns it to the displayed Gaia's High Garden
row. The city still shows its original Gaian owner, native tile, population
and Formers project after this separate fixture edit. The original editor is
deactivated before either combat input. The recorder verifies this from
the original map toolbar.

The ordinary report confirms the editor-staged project belongs to the Gaians.
The existing declared CRT and game random inputs of `1` are read back before
the first north move. That move defeats the defender. The Rover stays outside
the city on `(28,14)`, with 30% damage in the HUD. A second ordinary report
still shows the project owned by the Gaians.

| Original checkpoint | Native city owner | Rover tile | Project or city readback |
| --- | --- | --- | --- |
| Before combat | Gaians | `(28,14)` | Normal report shows Gaia's High Garden, Gaians |
| Defender defeated | Gaians | `(28,14)` | Normal report still shows Gaians |
| First Security Chief notice | Gaians | `(28,12)` | Original notice says the Spartans seized The Weather Paradigm |
| After first acknowledgment | Spartans | `(28,12)` | Separate city-capture notice reports 87 energy credits |
| After second acknowledgment | Spartans | `(28,12)` | Report shows Spartans and captured Facilities shows The Weather |

The first notice is a distinct original pause. The Rover's native position
has reached the city while the observed city owner is still Gaian. After that
notice's OK, the city owner becomes Spartan and the campaign HUD rises from
91 to 178 energy. The ordinary post-capture report and the city's Facilities
pane corroborate the new ownership. The population remains two. Support is
empty after the Scout Patrol is defeated, and the independent Unity Rover
remains stationed at the captured tile. No mission year advances.

[Case](cases/classic-conquer-project-capture.json) ·
[Frozen defended capture](classic-conquer-capture.md) ·
[Recorder](classic_conquer_project_capture_original.py) ·
[Exact observation](observations/smac-gog-classic-conquer-project-capture.json)

## Locations and scope

The trace locates the actual project and destination pickers, faction and
base labels, report card and its focus, the distinct project notice, standard
city notice, report controls and captured Resource and Support tabs. The
first project notice message is at `[389,293,784,308]` and its OK control at
`[182,422,840,442]` in viewport pixels. The native city location is
`(28,12)` throughout. The original scenario's six cities and all seven
playable faction rosters are recorded, as are the ten actors before combat
and nine after defeat, native focus tile occupancy and camera coordinates.
The original Edit Base tooltip remains painted over two other items'
availability cells and parts of the scroll controls. The trace marks those
visible portions as clipped. The Weather Paradigm row and its availability
are fully visible. The map anchor uses stable interior colors of the city
marker. A stationed Rover covers part of that marker after capture. The
changing outer pixels remain in private screenshots.

The evidence covers an editor-staged Weather Paradigm and ordinary defended
capture in the shipped original scenario. Ownership of the installed
project is read from the original reports and corroborated by the separate
seizure notice and city Facilities entry. Native project-table offsets,
other projects, terraforming performance, additional combat seeds, and
later upkeep remain unmeasured. Raw original frames, logs, and executable
copies stay private.
