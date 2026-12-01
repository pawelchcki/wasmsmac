# Original TRACE700 Fusion Laser Needlejet first sortie and refuel

Two fresh original Alien Crossfire processes each replay the complete paid
Recon Speeder refit and natural Laser Needlejet production from a verified
private TRACE700 copy. The sortie begins with native selected actor 106 at
its home Resplendent Oak (4,38), city 46, in MY2807. It is the only Gaian
unit using the original Fusion Laser Needlejet design, slot 65.

The original Keypad Right moves the active aircraft one tile east to
(6,38), a friendly tile with no living unit or base before the move. The
HUD changes from 12 moves and fuel 24/24 to 11 moves and 23/24. Keypad Left
returns it to Resplendent Oak. The HUD shows 10 moves and 22/24. Native
movement spent progresses 0, 3, 6, and location alone returns to its starting
value. Home city, damage, orders, work and the rest of the living original
actors remain equal during flight. The east tile retains raw occupant field
1 after its living aircraft departs and through the next settled year. The
record separates this raw tile field from the independently observed native
actor position and painted aircraft HUD.

Clicking the original Turn Complete shows the Operations Director warning
about units that have yet to move. Cancel has focus. Clicking the actual
Yes row changes focus while all native state remains equal. The actual OK
settles MY2808. The only Gaian design 65 aircraft is still at Oak with home
46, damage 0, order 0 and movement spent 0. The sample uses native slot 101
at this point, following changes in the wider live actor arrays. The painted
HUD reports 12 moves and fuel 24/24. Oak retains project 65 and its empty
waiting queue and gains one mineral. Gaian reserve increases 198 to 203.

The trace retains all seven native faction, unit and city samples. Its
ordinary next-year checkpoint also records the Hive's technology 21 and
changed designs, including native design 164 now printed as Grav Quantum
Artillery. The Drone Mound (23,5) has this active production project with
51 minerals and no standing Hive design 164 unit at this checkpoint. The
records capture the two observations within the same year transition.

The 1024×768 painted labels and controls use an upper-left origin and
exclusive right and bottom edges. The recorded city and east-tile viewport
points project the measured original camera, including wrap of the native
40-column map. The original source save, frames and full native raw
receipts stay outside the repository. The scope ends with the original
home refueling checkpoint.

## Re-record

Use the sealed TRACE700 files and pinned expansion runtime described in
[the original production contract](workshop-t700-needlejet-production-contract.md).

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/workshop-t700-needlejet-sortie.json \
  --command "python3 tools/behavior-tests/state_trace/workshop_t700_needlejet_sortie_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_T700_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
