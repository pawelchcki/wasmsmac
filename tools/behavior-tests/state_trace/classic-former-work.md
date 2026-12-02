# Original Classic stock Former land work

[Cases](cases/classic-former-work.json) ·
[Single-order observations](observations/smac-gog-classic-former-work.json) ·
[Follow-up order observations](observations/smac-gog-classic-former-work-sequences.json) ·
[Interruption observations](observations/smac-gog-classic-former-work-interruptions.json) ·
[Recorder](classic_former_work_original.py) ·
[Asset-free verifier](../test_classic_former_work_reference.py)

The original GOG `terran.exe` starts each branch at Citizen difficulty with
standard rules, seed 1 and a declared 40×80 flat arid map. The original Gaian
source grants one stock Former and the specific starting technology required
by a case. The Scout receives the original Hold order. The independent stock
Former leaves Gaia’s Landing `[36,52]`, reaches `[38,52]`, and starts work
through the measured Terraform menu in MY2102. Real Pause at End keeps move,
turn and work boundaries observable. The executable, rule-file hashes, RNG
readback, and private starting inputs are recorded with each branch.

Ordinary progress records the same unit's native order, work, spent movement,
home and waypoint. The recorder retains all seven faction rosters and
reserves, the native camera, the work tile, and hashes of the complete
1,600-tile census. Terrain deltas preserve the changed sample fields and
world coordinates. Every original pointer receipt refers to the measured
preceding control in the physical 1024×768 display. The original menu can
stay visible after a command. Later commands use the already open original
Terraform header when it is present. A glyph without OCR consensus keeps its
measured bounds and an ambiguous readback marker.

The standalone Farm, Solar Collector and Forest jobs begin at two work units
and finish in MY2105. The standalone Mine finishes in MY2109. Road is immediate, then Mag Tube
uses three work turns on the new Road. Soil Enricher uses eight work turns
after the original installs Farm on the same tile. Both compound
orders have the same normalized stock work and improvement sequences as the
prior Alien Crossfire observations. Farm + Solar + Road finishes its three
effects in MY2105, MY2109 and MY2110. Farm + Mine + Road finishes in MY2105,
MY2113 and MY2114. The recorded interruption dialogs and locations remain
individual parts of each original route. Classic land fungus removal also
passes the original MY2110 Book of Planet cover and story. It returns to
the same year and advances the pending work from four to six without an
extra Turn Complete input.
[Expansion Farm + Solar + Road](gaian-compound-former-contract.md) ·
[Expansion Farm + Mine + Road](gaian-former-work-and-routes.md)

Use the [original capture dependencies](../README.md#capture-or-compare-with-the-original)
with the shared Wine bootstrap lock. The single-order records were made with
the exact recorder source at `a6b40c36`. The Road/Mag Tube and Farm/Soil
Enricher records use `a03ca766`. The interruption records use the final
recorder with explicit acknowledgment and pending-work settlement guards.
Each branch fits its own original
process and 600-second recording bound. For parallel capture, keep each
part's original case input and assemble complete compatible references with
`combine_observations.py`.

```sh
python3 -m unittest discover -s tools/behavior-tests -p 'test_classic_former_work_reference.py' -v
```
