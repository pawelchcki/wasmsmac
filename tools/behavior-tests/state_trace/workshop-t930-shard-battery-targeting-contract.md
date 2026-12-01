# Original TRACE930 Shard Battery targeting and farm bombardment

Each independent original replay loads a private copy of TRACE930 and
reproduces all 25 checkpoints of the original Shard Battery production
case, including the actual Workshop Artillery preset, full Hurry and
both intervening Hive satellite notices. The produced Shard Battery is
active at native slot 313, Gaian owner 1, design 72, home city slot 40
and tile (4,38) in MY3032. Its HUD shows two moves and No Orders.

The actual Action menu's enabled Long Range Fire row opens targeting.
The original shows a blocked pointer both over the menu and three
horizontal east steps away at tile (10,38). Clicking the latter emits
“Target is out of range.” The original preserves the selected actor,
spent movement, all seven factions and raw terrain at this point.
The F shortcut re-enters targeting. Moving the pointer two horizontal
east steps away from the city center, to tile (8,38), now shows the
original targeting reticle.

Escape from this aiming state opens the original Quit question, with
“Oops, no, wait!” focused. Confirming that default with the measured OK
returns to the map. Moving back onto (8,38) shows no reticle. The actor
still has both moves. F restores the legal reticle on the same tile.

Both tested target tiles have no entry in the complete native base or
unit census. The raw occupant field still reads 2 for both. The actual
click on the in-range tile proceeds directly to “Artillery bombardment
successful! Farm destroyed.” The original map updates the target tile's
painted terrain. The complete raw map comparison finds one changed tile
field, `items` at (8,38), where 537953280 becomes 537920512. The active
actor stays at (4,38), spends 6 native movement units and loses active
selection. Its HUD shows Already Moved. Its home, damage, orders and
work stay fixed. All other actors, queues, reserves, designs and
relationships remain at their observed before-fire values. This replay
ends at the terrain result. It does not fire at a hostile actor or city.

The 1024×768 rectangles use a top-left origin and exclusive right and
bottom edges. Pointer input readbacks, projected tile centers, painted
cursor pixels and native tile coordinates retain their separate fields.
The target terrain extent is a pixel difference in the original map
around (8,38), comparing the ordinary pointer after the Quit decline
with the frame after the farm destruction. Raw originals remain private.

## Re-record

Use the sealed TRACE930 data and original runtime required by the
original Shard Battery production case.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/workshop-t930-shard-battery-targeting.json \
  --command "python3 tools/behavior-tests/state_trace/workshop_t930_shard_battery_targeting_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_T930_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
