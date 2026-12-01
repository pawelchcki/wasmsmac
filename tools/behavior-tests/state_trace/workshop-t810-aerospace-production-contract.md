# Original TRACE810 Aerospace Complex production choice

Two fresh original Alien Crossfire processes each load a verified owner-only
TRACE810 copy. At MY2911 Gaia owns native technology 77, Orbital Spaceflight.
Children of Earth is native city 44 at (0,38). Its active project is design
70, Fungicidal Fusion Formers, with 9 minerals and an empty waiting queue.
The Gaian treasury has 1012 energy. The original Base Locator opens the city.

City Change has 23 native options with the first 20 visible. It opens focused
on the existing Formers project at native index 5. The real Workshop footer
opens that selected design with its existing component recipe, Fungicide
Tanks, and a 32-mineral completed prototype. The original Cancel returns to
the same catalogue, page and focus. The Workshop's Cancel tooltip remains
briefly over part of the production Cancel button in the sampled return.

Aerospace Complex is facility ID 29 and native catalogue index 19. Its
painted card reads 55 turns and +2 Morale: Air. The native focus changes
from index 5 to 19 while city production stays on the Formers. The original
production OK changes the active project from 70 to −29. Its nine minerals,
empty waiting queue, existing facilities [1,3,4,6,7], treasury and current
actors are preserved. Closing the city retains the project and shows the
Aerospace Complex label on the original map. The trace ends in MY2911 with
the facility queued.

The full native catalogue records the availability observed in this city
and year. Its 23 options lack the four satellite entries Sky Hydroponics
Lab, Nessus Mining Station, Orbital Power Transmitter and Orbital Defense
Pod. The trace samples facility IDs 1–69 for every city and preserves native
actor and city coordinates for all seven factions. It also checks native
agreement with sealed primary checkpoints at load, focus, queue, and map
return. The inactive native peer field reads 0 in the copied-save context
and 2 in the uninterrupted context.

The physical measurements use the original 1024×768 viewport with an
upper-left origin and exclusive right and bottom edges. Raw original save,
frames and native receipts stay in owner-only artifact directories.

## Re-record

Use the sealed TRACE810 save and named primary reads declared by the case
with the pinned original expansion runtime.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/workshop-t810-aerospace-production.json \
  --command "python3 tools/behavior-tests/state_trace/workshop_t810_aerospace_production_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_T810_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
