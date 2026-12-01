# Original TRACE880 Photon Wall design and production offer

Two fresh original Alien Crossfire processes load an owner-only TRACE880
copy at MY2981. Native technology 40 is present in both fresh worlds and
in the uninterrupted MY2968 Photon/Wave Mechanics award, where the
original displays Photon Wall with shielding 5. The loaded world agrees
with the uninterrupted MY2981 checkpoint across the recorded scopes.
The inactive peer field reads 0 in the copied-save processes and 2 in the
uninterrupted original.

Select Laser Infantry in the Workshop. Old design 68 has Infantry, Laser,
No Armor, Fusion and no ability. Its preview shows 24 minerals and
Prototype Complete. The Armor picker paints 14 card frames and labels six
of them. Photon Wall is the fifth card in the first row and displays
Shielding 5. The other eight cards have measured frames without labels.

Click Photon Wall to create the unsaved slot 71 draft, Photon Garrison.
Armor 0 changes to 4, and the other recipe components stay the same.
The original preview shows Cost 24 and Prototype Cost 24. Reopening
Armor highlights Photon Wall. Escape keeps its native draft but moves the
roster highlight from Laser Infantry to the new slot and changes New
Design Based on Old to Designing New Unit (Slot #8). Apply registers
Photon Garrison with native cost 3, flags 1, obsolete 0 and unprototyped
status. It hides Apply and shows Examining Previous Design. Old design 68
stays active, with raw flags 197 to 69 observed on the roster selection.

After Done, use the original Base Locator and Children of Earth Change
button. The 25-entry native catalogue starts at index 5 with Stockpile
Energy focused at index 23. The up arrow shows the first page, with Laser
Infantry at index 0 and Photon Garrison at index 3. Both original native
and painted estimates show 23 turns. The effect lines display 2-1-1*2
and 2-5-1*2, respectively. Focusing Photon Garrison changes the selected
card. Cancel preserves Stockpile Energy (−69), its one stored mineral, an
empty waiting queue and the 928-credit Gaian treasury. Resplendent Oak's
Hologram Theatre (−11) retains two minerals. This trace ends at MY2981,
after returning to the map.

The initial city page also paints Sky Hydroponics Lab (native ID 65) and
Orbital Power Transmitter (native ID 67). Both quote 95 turns. Children
of Earth has installed facility 29, Aerospace Complex, in these samples.
The archive preserves those two original offer cards and their measured
positions at the initial catalogue checkpoint.

The trace retains all seven native faction, unit and city samples,
prototype registry and queues. Painted and native rectangles use the
original 1024×768 viewport with a top-left origin and exclusive right and
bottom edges. The twelve original mouse clicks retain their coordinates
and source stages. Native tile points and projections retain their source spaces.
Private saves, frames and original receipts stay outside the repository.

## Re-record

Use the sealed TRACE880 save, named original receipts and pinned expansion
runtime required by the case.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/workshop-t880-photon-wall.json \
  --command "python3 tools/behavior-tests/state_trace/workshop_t880_photon_wall_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_T880_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
