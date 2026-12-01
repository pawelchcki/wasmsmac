# Original TRACE700 Laser Needlejet production after field refit

Two fresh original Alien Crossfire processes each load a verified private
copy of TRACE700.SAV and reproduce the archived paid Recon Speeder route.
The original Chief Engineer and Fusion Power acknowledgments lead to the
actual research chooser. Choosing Advanced Subatomic Theory settles
MY2805 with Resplendent Oak (4,38), native city 46, producing Recon Speeder
with 22 minerals and the Gaian reserve at 188.

The original Base Locator selects Resplendent Oak and opens its city screen
through Zoom. City Change contains 27 options with 20 visible. The second
card is Laser Needlejet, original design 65, with a displayed estimate of
two turns and stats 2-1-12*2. Selection moves the original white focus
outline to that card while the active project remains 64. The original OK
changes the city's active project to 65, retaining 22 minerals, the empty
waiting queue and all factions' reserves. The existing Gaian unit fields,
all city positions and the full design registry stay equal at confirmation.

One ordinary turn settles MY2806 with 23 minerals and no design 65 aircraft.
In the next year transition, the original Chief Economist reports the Hive's
Global Energy Market attempt and a deadline of MY2826. The native calendar
still reads 706 at the notice. The program has a sole measured OK control.
The first exploratory replay stopped at that notice without a matching
acknowledgment handler. The subsequent pilot and exact route acknowledge
only the measured notice and retain its pending native state in the trace.

At settled MY2807, the original message says Resplendent Oak builds Laser
Needlejet. The selected Gaian aircraft is native actor 106, design 65, at
(4,38), home city 46, damage 0, order 0 and movement spent 0. The HUD shows
12 moves, fuel 24/24 and No Orders. Oak still has project 65, with stock 0
and an empty waiting queue. The Gaian reserve progresses 188, 193, 198
through the ordinary turns. The design already had prototyped flag 197
and its native recipe stays equal across the route. Five existing Recon
Speeders remain at Children of Earth (0,38). Their native slots shift with
the world arrays, so the trace preserves the five actor samples as a group
across those turns. The intervening Hive notice and wider native faction
changes remain in the record. The route ends after the first actual birth.

Physical rectangles use the 1024×768 viewport measured from the original
paint with exclusive right and bottom edges. Native actor and city positions
use original map tile coordinates. Original saves and screenshots are kept
in owner-only artifact directories outside the repository.

## Re-record

Use the sealed TRACE700 files and pinned expansion runtime described in the
original free-upgrade and paid-upgrade contracts.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/workshop-t700-needlejet-production.json \
  --command "python3 tools/behavior-tests/state_trace/workshop_t700_needlejet_production_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_T700_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
