# Original TRACE920 Photon Wall Hovertank design and production offer

Two fresh original Alien Crossfire processes load an owner-only TRACE920
copy at MY3021. The source awards display Hovertank at Nanominiaturization
and Photon Wall at Photon/Wave Mechanics. The loaded Gaian native faction
owns technologies 42 and 40. The copied-load comparison preserves the
raw tile reader difference at (3,1), whose `occupant_slot` changes from
2 in the sealed source projection to 0 in the copied process. The entity
location rows agree. The inactive peer field reads 0 in the copied
processes and 2 in the uninterrupted original.

Select the actual Recon Tank card in the Workshop. Old design 71 has
Hovertank, Laser, No Armor, Fusion and no ability. Its preview shows Cost
24 and Prototype Complete. Open Armor and select the fifth first-row
card, Photon Wall with Shielding 5. The new draft becomes Photon Evasive,
slot 72. Its components keep Hovertank, Laser and Fusion. Armor 0 changes
to 4 and its ability field stays zero. The design displays red Cost 40!
and Prototype Cost 40!.

Reopen Armor to see its Photon Wall highlight. Escape preserves the native
draft and switches the roster highlight to the empty design slot. Actual
Apply registers slot 72 with native cost 5, flags 1, obsolete 0 and
unprototyped status. Recon Tank remains active with its original flags 5,
armor 0 and zero abilities. The existing Gaian Recon Tank actor at native
slot 257 remains at tile (2,38) under order 2, home city slot 39. The
capital retains production of Recon Tank and one stored mineral.

After Done, open Resplendent Oak with the original Base Locator. The
26-option city catalogue opens with native focus 15 (Hologram Theatre).
Recon Tank at index 0 and Photon Evasive at index 3 both show 0 turns.
They display 2-1-3*2 and 2-5-3*2, respectively. Actual card focus and Cancel
preserve Hologram Theatre (−11), its 42 stored minerals and its empty waiting
queue. Opening Oak changes its native specialist codes from [3,1,3,1] to
[3,1,1,1], which persists after Cancel and closing the city. All seven
factions' sampled treasuries, actors and positions stay unchanged.
The recording ends at the original MY3021 map after Cancel.

Original 1024×768 painted and native geometry uses a top-left origin and
exclusive right and bottom edges. Twelve original mouse inputs retain
their positions and source stages. Viewport projections and native tile
coordinates retain their own spaces. Private saves, frames and raw
original receipts stay outside the repository.

## Re-record

Use the sealed TRACE920 save, named original receipts and pinned expansion
runtime required by the case.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/workshop-t920-photon-hovertank.json \
  --command "python3 tools/behavior-tests/state_trace/workshop_t920_photon_hovertank_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_T920_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
