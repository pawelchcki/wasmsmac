# Original TRACE850 Silksteel Armor design and production offer

Two fresh original Alien Crossfire processes load an owner-only copy of the
same MY2951 save. The uninterrupted original Silksteel Alloys award at
MY2946 displays Silksteel Armor with shielding 4. Native technology 11 is
owned in the award and both fresh loaded maps. The loaded world agrees
with the uninterrupted MY2951 checkpoint across the recorded scopes.
The inactive peer field reads 0 in the copied-save processes and 2 in the
uninterrupted original.

Select the Laser Infantry roster card in the Workshop. Its native design
is slot 68 with Infantry, Laser, No Armor, Fusion and no ability. Its
preview costs 24 minerals and displays Prototype Complete. The Armor
picker has 14 visible card frames. Five have names. The fourth top-row
card displays Silksteel Armor and Shielding 4. The original highlights No
Armor on the first opening and Silksteel Armor after the actual choice and
reopen. The unnamed cards are measured without asserting eligibility.

The actual choice puts Silksteel Sentinels into the native draft at slot
71. Its only recipe change from Laser Infantry is armor 0 to 3. The
preview displays Cost 24 and Prototype Cost 24. The roster remains focused
on Laser Infantry while the Workshop says New Design Based on Old. Escape
from the reopened Armor picker preserves the unsaved draft and both
quotes. The status now says Designing New Unit (Slot #8), and the roster
highlight moves to the eighth design. Apply registers slot 71 with native
cost 3, flags 1, obsolete 0 and unprototyped status, hides Apply and
switches the caption to Examining Previous Design. Slot 68 remains active.
Its raw flags change from 197 to 69 on the initial roster selection.

After Done, open Children of Earth through the original Base Locator. The
production picker starts on native index 5 with Aerospace Complex focused
at index 20. The original up arrow returns to index 0 and reveals both
Laser Infantry and Silksteel Sentinels. Both native and painted cards show
0 turns. The cards display 2-1-1*2 and 2-4-1*2, respectively. Selecting
Silksteel Sentinels moves native and painted focus to index 3. Actual
Cancel preserves Aerospace Complex (−29), its 49 minerals and empty
waiting queue. Resplendent Oak retains its Fusion Speeder Probe Team
project (67) with 4 minerals. All original faction treasuries, living units,
city sites and map tiles remain unchanged during the sequence. No unit
build, production purchase, turn advance or research action is part of
this replay.

Painted and native rectangles use the original 1024×768 viewport with a
top-left origin and exclusive right and bottom edges. Native tile points
and map projections have distinct coordinate spaces. Rotating preview
poses and other animation timing are outside the measured checkpoints.
Private saves, frames and original receipts stay outside the repository.

## Re-record

Use the sealed TRACE850 save, named original receipts and pinned expansion
runtime required by the case.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/workshop-t850-silksteel-armor.json \
  --command "python3 tools/behavior-tests/state_trace/workshop_t850_silksteel_armor_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_T850_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
