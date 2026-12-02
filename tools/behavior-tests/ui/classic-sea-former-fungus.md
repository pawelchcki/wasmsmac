# Original Classic Sea Former Workshop and fungus work

[Case](cases/classic-sea-former-fungus.json) · [Observations](observations/smac-gog-classic-sea-former-fungus.json)

This reference uses the pinned original base-game `terran.exe` at 1024×768.
It loads the declared 40×80 coastal map with two additional remote ocean
inputs, seed 1 for the original Classic game and GUI RNGs, and Citizen
difficulty. The copied Gaian source adds Doctrine: Flexibility,
Industrial Base, Ecological Engineering, Environmental Economics and a
350-credit starting bonus. All twenty installed `TERRAIN` declaration rows
match those in the installed Alien Crossfire rules. The recorder verifies
the installed declarations before running the fixture.

In this fixture the original capital starts at `(23,29)`. The real
Classic Scenario Editor lowers the empty east tile `(25,29)` from contour
64 to 41 using the original single-square Elevations tool and declared
seed. The recorder compares the complete original tile census and
preserves the water-region renumbering. The original switches back to
ordinary play before city production and work. The original Scenario
menu independently confirms that its editor-only actions are disabled.

The Classic Workshop offers Terraforming Unit at Equipment row 3,
column 0, with a 32-mineral Sea Former preview. The armored draft costs
40 and displays `0-2-4`. Apply fills native design 68. City Change offers
that design at 31 turns beside the existing unarmored Sea Formers at
23 turns. The original spends 220 credits and stores 40 minerals.
Ordinary MY2102 production consumes the project stock and creates slot 7,
home 0. A real east move sails that unit onto the edited shelf.

| Original sea action | Classic scope in this recording |
| --- | --- |
| Cultivate Kelp Farm | Enabled, 4 turns |
| Construct Mining Platform | Enabled, 8 turns |
| Construct Tidal Harness | Enabled, 4 turns |
| Remove Sea Fungus | Enabled, 6 turns. Actual order 14 clears the planted site in MY2113. |
| Plant Sea Fungus | Enabled, 6 turns. Actual order 15 adds the fungus in MY2107. |
| Terraform UP | Enabled, 12 turns. Executing it on this shelf gives the original sea-going-unit refusal. |
| Terraform DOWN | Enabled, 12 turns. Executing opens the 36-credit quote. Confirming the default Cancel preserves the original state. |

The two completed fungus orders are on the same living unit and tile.
They change the site item word `0x101002 → 0x101022 → 0x101002`. The
original reveals its Explore priorities in MY2105 and pauses at a
breakthrough in MY2111. Independent original attempts showed Social
Psych and Biogenetics in the same pending work state. The trace compares
the common caption, acknowledgment, and local work with the settled
continuation. Title and follow-up details are captured privately for
each source. Complete native tile digests also varied from the opening,
so the exact per-state output preserves the measured local tiles and the
native units, cities, and treasuries for all seven factions.

The Alien Crossfire comparator placed Terraforming Unit at Equipment row
3, column 3 and observed the analogous fungus lifecycle at `(21,67)`.
Its separate paid Lower and funded deep Raise cases use their own declared
map and technology inputs. [Crossfire fungus](design-workshop-sea-fungus.md) · [Crossfire Lower](design-workshop-sea-floor.md) · [Crossfire Raise](design-workshop-sea-floor-raise.md)

Reproduce the original record with `compare.py record`, the
`ui/classic_sea_former_fungus_original.py` adapter, the pinned runtime and
an owner-only artifact directory. Use two fresh sequential runs. Check
the serialized contract with `python3 -m unittest test_classic_sea_former_fungus`
in `tools/behavior-tests`. Raw original artifacts stay private.
