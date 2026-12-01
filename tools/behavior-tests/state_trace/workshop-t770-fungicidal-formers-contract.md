# Original TRACE770 Fungicidal Fusion Formers

Two fresh original Alien Crossfire processes load an owner-only copy of the
same sealed TRACE770 save. The checkpoints cover MY2871 from the map through
Workshop authoring and a production change in Children of Earth (0,38),
native city 44. There are no technology or stock edits to the save.

The original Workshop opens on empty native slot 70 with a Chaos Speeder
preview at 72 minerals. Choosing the Terraforming Unit replaces the weapon
and shows Fusion Formers Mk2 at 56. Choosing No Armor shows Fusion Formers
at 24. Special Ability 1 offers Fungicide Tanks with the painted Cost 1.
Focusing this option leaves the native ability flags at zero. The actual
picker OK sets flag 8192 in the draft and displays Fungicidal Fusion Formers
at 32 minerals. Applying registers it in slot 70 and marks old Fusion
Formers slot 66 obsolete. The new design has chassis 1, equipment 18, armor
0, reactor 2, stored cost 4, flags 269 and a completed prototype. Done
returns to the map with the new design and obsolete flag retained.

The real Base Locator opens Children of Earth. City Change contains 23
native offers. Its first visible cell is native position 5, which offers the
new design at 15 turns with stats 0-1-2*2. The former Fusion Formers is absent
from the native offer list. The original focus changes from index 21 to 5
without changing active production. City Change OK moves the active project
from Stockpile Energy (−69) to 70. Its two minerals and empty waiting
queue remain. Both original city positions, every living actor, and all
faction reserves are preserved across the Workshop and city actions.

The original Hurry dialog quotes 210 of the available 841 energy credits
and has Never Mind focused. Escape dismisses it. The native project,
minerals and every faction reserve remain equal. The painted Hurry tooltip
still covers part of Change after dismissal. The trace ends here in MY2871.

The independent original reload agrees with the sealed uninterrupted native
snapshots at load, Apply, queue and Hurry dismissal. The inactive native
peer field is 0 in the copied-save context and 2 in the uninterrupted
context. Their original locator and map controls take different routes to
the same city. The trace retains all seven native faction, unit and city
samples and measured 1024×768 rectangles for the exercised Workshop,
pickers, city and quote. Raw original saves, primary reads and frames are
owner-only and stay outside the repository.

## Re-record

Use the sealed TRACE770 save, named original receipts and pinned expansion
runtime required by the case.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/workshop-t770-fungicidal-formers.json \
  --command "python3 tools/behavior-tests/state_trace/workshop_t770_fungicidal_formers_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_T770_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
