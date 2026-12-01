# Original Workshop Rover Probe Team in the campaign

On MY2351, the Gaian player chose the original stock Probe Team in the Design
Workshop and replaced No Armor with Synthmetal. The native draft keeps the
Speeder chassis, Probe Team equipment and Fission Plant. The original Apply
adds Rover Probe Team at slot 127 with armor ID1, costing six stored rows in
the native design registry. The original stock Probe Team remains slot 6.

Gaia's Landing shows the new design at original production catalogue index 6.
Its measured card is `[311, 177, 443, 282]` and the selected highlight is
`[312, 178, 442, 281]`. The true confirmation sets capital project 127. The
city's original Hurry popup quotes 422 energy from 508 available. The visible
selection moves from Never Mind to the full 422 payment. Confirmation debits
energy from 508 to 86 and deposits 48 minerals. City project and unit census
stay fixed through the rest of MY2351.

The next ordinary End Turn settles MY2352. Capital mineral stock drops to
zero while project 127 remains selected. The new Gaian design is present as a
selected unit in slot 48 at `[19, 67]`. A single original leftward step moves
it to `[17, 67]`, spending three movement thirds while retaining the same
order and selection. Its observed native home is Gaia's Landing in slot 0.
The map HUD paints `ROVER PROBE TEAM` at `[19, 642, 122, 657]` before and after.

The normalized observation has 14 stages with all seven original factions,
city queues, registries, native actor ownership and coordinates, diplomacy,
private original source fingerprints and measured controls. Map coordinates
use the original staggered tile grid. Painted rectangles are client pixels
from the top left of the original 1024×768 viewport, with exclusive right and
bottom edges. The adjacent ordinary turn also reduces the settled Spartan
prototype-322 census by one. Slot 48 held a neutral Mind Worm in the pre-turn
world. That slot reuse establishes no identity correspondence, removal cause,
or espionage outcome.

The source is one consecutive original campaign. The public file contains
normalized observations and hashes. Original screenshots, saves, memory reads
and game data stay in owner-only storage. Validate the public file without the
original game from the repository root.

```sh
python3 tools/behavior-tests/state_trace/workshop_probe_campaign_record.py validate \
  tools/behavior-tests/state_trace/workshop-probe-campaign-observations/citizen-gaian-workshop-probe.json
python3 -m unittest discover -s tools/behavior-tests -p test_workshop_probe_campaign_record.py -q
```
