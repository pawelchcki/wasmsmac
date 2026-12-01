# Original TRACE930 Paradrop refusal and Artillery preset production

The stock GOG Alien Crossfire opens a private copy of the exact TRACE930
save at MY3031. Its Gaian faction has Industrial Nanorobotics and lacks
Mind/Machine Interface. The real Workshop Infantry preset fills slot 72
with a Trained Shard Squad draft. Its components are Infantry, Plasma
Shard, Photon Wall, Fusion and High Morale. The original shows 72
minerals. The first Special Ability chooser offers eleven rows. Its
selected row reads No Special Ability even though High Morale remains in
the native draft. Drop Pods is absent from this chooser. Actual Cancel
preserves the draft.

The original Paradrop preset is visible and clickable. It opens a Chief
Engineer notice stating, “We cannot design that kind of unit with our
current technology.” The same native draft, complete roster, units,
queues and treasuries persist through the notice and actual OK. No
Drop-equipped design or map Airdrop Here order is reached from this save.

The original Artillery preset instead fills the same draft slot with
Shard Battery. Its native recipe is Speeder, Plasma Shard, No Armor,
Fusion and Heavy Artillery, ability mask 32768. Its displayed quote is
48 minerals. Actual Apply registers slot 72 with native cost 6, flags
1, and no completed prototype. At Resplendent Oak the original city
picker offers the new design at index 0 with 44 turns. Selecting and
confirming it changes the project's ID from −4 to 72 and leaves its four
stored minerals in place.

The city offers full Hurry at 368 credits against a 673-credit reserve.
Actual selection of the full amount leaves the stock and reserve unchanged
until OK. Confirmation reduces the Gaian reserve to 305 and raises
stored minerals from 4 to 48. One ordinary turn pauses at two separately
acknowledged original Hive satellite notices. U.N. Headquarters reports
Nessus Mining Station. Society Grid reports Sky Hydroponics Lab. Both
pending snapshots retain the paid stock and have no Shard Battery actor.

Settled MY3032 produces the original Shard Battery at native actor slot
313, Gaian owner 1, tile (4,38), and home city slot 40. Oak retains
project 72 with one mineral. The design has flags 5 and a completed
prototype. The original tutorial introduces Long Range Fire, and the
actual map Action menu shows the enabled order for the selected newborn.
The replay ends with that menu open.

Locations use the physical 1024×768 viewport with a top-left origin and
exclusive right and bottom edges. Actor and city map locations use native
tile coordinates. The captured Tech, roster, queue and world samples
include all seven faction slots. Each recording starts a fresh original
process. Copied-load comparison preserves the observed idle peer reset
and the raw occupant slot at tile (3,1), and records them independently
of actual actor positions. The save and private original frames remain
outside the repository.

## Re-record

Use the sealed input files named by the case, the pinned original
installation and the private Wine and Windows Python runtime.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/workshop-t930-paradrop-artillery-presets.json \
  --command "python3 tools/behavior-tests/state_trace/workshop_t930_paradrop_artillery_presets_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_T930_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
