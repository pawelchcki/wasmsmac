# Original Algorithmic Enhancement at Hive headquarters

The two installed Alien Crossfire cases use the seed-1 Citizen Gaian opening
on the established flat arid 40×80 map. Both use the same private Gaian source
with Planetary Networks, Doctrine: Mobility, Nanominiaturization and the
declared stock Probe Team bonus. The observed opening still has seven actors,
with a Gaian Scout Tank and no deployed Probe Team. The executable, map and
effective faction source are fingerprinted. The stock rules file is untouched.

Both cases select the stock Probe Team card in the original Workshop and
inspect its Speeder, Probe Team equipment, No Armor and Fission Plant recipe.
The Special Ability picker displays No Special Ability and Algorithmic
Enhancement, with a one-unit add-on quote. Choosing the ability raises the
Workshop mineral quote from 24 to 32. Apply creates Enhanced Rover Probe Team
in slot 127 with the same components, stored cost 4 and native ability bit
`0x10000000`. The native stock Probe Team stays in slot 6 with stored cost 3.

The original Scenario Editor warning precedes placement. The original
minimap and map cursor locate (1,5), one movement step south of The Hive
in (1,3). In the matched branches Create Unit places either the stock Probe
Team or the authored Enhanced Rover Probe Team on that same tile as runtime
unit 7. The next original window is Chairman Yang's Channel 10. Closing
the channel leaves reciprocal Truce. The editor is disabled before the
ordinary northward input opens the original Hive operations menu.

Both teams select Activate Sabotage Virus and accept the Operations Director's
warning that a detected mission can provoke Chairman Yang. The original scope
dialog presents two percentages in each row.

| Actual selected design | Widespread havoc | Specific target |
| --- | --- | --- |
| Stock Probe Team | 100%, 50% | 50%, 0% |
| Enhanced Rover Probe Team | 100%, 75% | 75%, 50% |

Both original cases confirm the widespread row. The mission announces that
Perimeter Defense is disabled at The Hive. Native production still has
Scout Patrol active and five stored minerals. Acknowledging the announcement
returns each Probe Team to Gaia's Landing at (19,67), with six movement spent,
the original unit and design identity retained, and the original Hardened
promotion. The native morale value moves from 2 to 3. Chairman Yang declares
Vendetta. The final acknowledgment returns to the original map with the
starting Scout Tank selected and the Probe Team still at home. All seven
factions, cities, treasuries, relationships and actor locations are recorded
at each checkpoint.

This comparison covers the displayed effect on the two scope quotes and
one completed widespread mission per original variant. The specific target
row is measured. Its actual mission and outcomes, the Hunter-Seeker special
case, and statistical success frequencies remain separate research.

The 32 stock and 34 enhanced checkpoints contain 1,438 viewport rectangles
and 1,282 original map points. The intermediate enhanced Create Unit scroll
page preserves the visible row and text bounds. Its narrow unit-name strokes
are ambiguous to the original-paint reader. All rectangles use the measured
physical 1024×768 viewport, a top-left origin, and exclusive right and bottom
edges. The recorded frame size qualifies the projected staging points. Native
camera origin, actor tiles, and viewport coordinates retain their own
coordinate spaces. Raw original captures remain private.

Record using `compare.py record --repeat 2 --jobs 1` with the original
`workshop_algorithmic_enhancement_original.py` adapter, a configured Wine and
Windows Python runtime, and an owner-only artifact directory. The focused
`test_workshop_algorithmic_enhancement.py` suite runs without original assets.
