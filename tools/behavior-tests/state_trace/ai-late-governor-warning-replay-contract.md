# Original TRACE470 Council, Spartan transfer and retirement warning

Two fresh pinned Alien Crossfire processes loaded private copies of
`TRACE470.SAV`. The 227448-byte save has SHA-256
`bfeb4d87095b27e06b766da9d43a5bfa018d559f6c14930927a9c7837de64b07`.
The original 1024×768 selector shows that filename and the Load Summary
confirms MY2571, native turn 471. The source was the declared seed-1 40×80
farm/resource campaign on Citizen difficulty with stock factions and directed
research. The case pins the save, primary campaign and original native and
painted checkpoint receipts. [Case](cases/ai-late-governor-warning-replay.json)

The player held the Gaian units and used the original Turn Complete action.
At native MY2572 the original reports Doctrine: Initiative and opens the
research chooser. The replay follows the primary choice of Optical Computers,
with native target 72 and one accumulated research at settlement. The record
measures the five cards and verifies the selected title. Some incidental card
names have incomplete OCR readings.

## Governor election

The Protocol Director announces Yang's Council session on native MY2576,
pending MY2577. The Council ballot and election result remain on that native
clock. The ballot shows Yang 112 and Lal 97. The candidate picker opens with
Abstain selected. A pointer click at `(510, 464)` selects Lal. The next view
confirms the Lal highlight before the replay presses OK at `(346, 500)`.
The seven native vote weights stay `[14, 112, 0, 0, 7, 0, 90]`. The Gaian
vote changes from 0 to Lal's faction slot 7, giving Lal 111. The actual
result shows **Yang elected**, 112–111, with native outcome code 1 and
Governor changing from slot 7 to slot 2. Acknowledgment returns to the
settled MY2577 map with Governor 2. The sealed primary shows the same vote
and result.

## Spartan transfer and retirement warning

Parade Ground is original base slot 19 at tile `(32, 28)`. It stays
Spartan-owned through settled MY2579 in the replays. The timing differs
from the uninterrupted primary.

| Observation | Primary original | Two fresh replays |
| --- | --- | --- |
| Last Spartan-owned settled map before elimination | MY2577 | MY2579 |
| Security Chief reports eradication | Native MY2577, pending MY2578 | Native MY2579, pending MY2580 |
| Parade Ground at the notice | Hive slot 2, pop. 5, project 133, zero minerals | Same |
| Spartan faction slot 5 at the notice | Dead, zero units and bases | Same |

Before the replay notice, the Spartans are alive with one base and five
units. Parade Ground has six population, project −6 and seven minerals. The
first open eradication notice shows its owner already changed to the Hive.
The trace preserves the sampled state, notice and pointer acknowledgment.
Individual combat actions and their exact order remain unmeasured.

After the eradication notice, the same pending transition reaches native
MY2580 and presents **END OF GAME**, **MANDATORY RETIREMENT YEAR**, and
**GAME WILL END IN M.Y. 2600**. Its original OK bounds are
`[181, 402, 841, 422]`. Clicking `(511, 412)` clears the modal and returns to
an original MY2580 map with Turn Complete visible. The measured outcome is a
warning acknowledgment at MY2580. The game endpoint remains unobserved by
this replay.

The recording also measures the Garden of Paradise nutrient-expiry and
Virtual World authorization notices in the turns between the election and
elimination. The published observation contains original UI locations,
Council session values and Parade Ground state. Viewport bounds are
half-open pixels. All 21 complete private worlds matched byte-for-byte
across the two fresh runs. They retain all seven native faction slots,
actors, queues, research, terrain and directed relations, including
variations from the uninterrupted original. Save bytes and raw original
frames remain private.

[Original observation](observations/smacx-gog-2.0-ai-late-governor-warning-replay.json)

```sh
python3 tools/behavior-tests/original_locations.py --match ai-late-governor-warning-replay --kind all
```
