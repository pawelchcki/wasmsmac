# Original Thorny Vineyard founding and first production

Two fresh original Alien Crossfire processes start from the verified
MY2742 `BR641.SAV`. Gaia has nine units at native tile (39,37), no city,
and active Colony Pod slot 144. The actual B key opens the selected
default name Thorny Vineyard. Original OK consumes the Pod and opens
the Chief Librarian’s founding notice. Original notice OK opens owner 1
city slot 45 on the same tile, with five citizens, three workers, two
Doctors, Recon Rover project 65, zero stored minerals and an empty
waiting queue.

The original City Change catalogue contains 24 options, with 20
visible on the first page. It focuses Recon Rover at index 2. Original
Rover Formers at index 5 shows 20 turns and 0-1-2. Its prototype already
exists in slot 67. Clicking the card changes the independent native focus
to index 5 while the city retains project 65. Actual OK sets project 67
with zero stock and an empty waiting queue. The original city shows
two minerals of surplus.

The initial Operations Director quote shows 320 required and 314 in
reserve. The original choices are Never Mind and Make Partial Payment.
Escape returns to the city with the same project and zero minerals.
One ordinary Turn Complete advances to settled MY2743 without an
intervening acknowledged modal. Thorny Vineyard remains owner 1 at
(39,37), city slot 45, with active project 67, two minerals, an empty
waiting queue and Gaian treasury 315. The native Gaian stack still
has eight actors at this site with home slot −1. Its sampled unit
slots move from 136–143 to 135–142.

The original one-city base locator opens Thorny Vineyard again.
Operations Director now quotes 296 against 315 and displays a new
Spend 296 Energy Credits choice. Escape closes that quote. The
ending map retains the city, queue, minerals and all seven treasuries.
The case ends at ordinary stock accumulation and records the actual
shortfall and later affordability. Partial payment, full payment and
new Rover Formers birth are unobserved in this route.

Physical elements use top-left 1024×768 viewport rectangles with
exclusive right and bottom edges. Native city and actor positions
retain their original map space. The recorded scope includes the
Load, founding, city, production picker, map HUD, locator and both
quotes. The complete native worlds at key states include all seven
factions, with full private observations at each stage. The loaded
and founded worlds match the sealed primary witness under the stated
native comparison, with the original idle peer field and replayed
home readbacks reported separately.

## Re-record

Supply the pinned expansion runtime and owner-only source files named
in the case. Each repetition loads a fresh copy.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/thorny-vineyard-production.json \
  --command "python3 tools/behavior-tests/state_trace/thorny_vineyard_production_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_THORNY_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
