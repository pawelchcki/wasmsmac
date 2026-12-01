# Original TRACE880 full Hurry and Photon Garrison prototype production

Two fresh original Alien Crossfire processes load an owner-only TRACE880
copy at MY2981. They replay the accepted Photon Wall design, Apply and
original city catalogue sequence through Photon Garrison focus. Actual
City Change OK commits design 71 at Children of Earth. The capital keeps
one stored mineral, an empty waiting queue and the Gaian treasury of 928
credits. The city still shows 23 turns and no living unit uses design 71.

Actual Hurry opens the Operations Director quote. The original shows
144 energy credits required and 928 available. Never Mind is initially
highlighted. Clicking Spend 144 Energy Credits changes the highlight
while the native queue, stock, actors and all treasuries stay unchanged.
Actual OK charges exactly 144 from the Gaian reserve, leaving 784. The
capital's stored minerals rise from 1 to 24 and the city displays Turns:
0. The project and waiting queue stay unchanged. The design is still
unprototyped and there is no design 71 actor at this checkpoint.

After the city close and one ordinary Turn Complete, the map settles at
MY2982. Its original message reports that Children of Earth builds
Photon Garrison. The Gaians' new active unit at native slot 238 uses
design 71, is homed in native city 39 and is at tile (0,38). Damage,
spent movement, order and work read zero. The design keeps Infantry,
Laser, Photon Wall and Fusion. Its raw flags change from 1 to 5 and
its native prototyped flag becomes true. The capital retains this project
with one stored mineral, and Resplendent Oak's Hologram Theatre retains its
project with three minerals. The ordinary year also changes balances to
790 for Gaia and 28 for the Hive. The funded action and the subsequent
ordinary annual changes are separately sampled.

The full Hurry option is the only payment selected in this route. The
sequence observes the pending production on the map before the turn and
the settled actor afterwards. It observed no blocking completion modal.
Painted controls, quote, selected row, message and active unit title use a
1024×768 physical viewport, upper-left origin and exclusive right and
bottom edges. Native locations retain all seven faction slots and all
sampled city and unit positions. Original frames, saves and other raw
receipts stay private.

## Re-record

Use the sealed TRACE880 save, named original receipts and pinned expansion
runtime required by the original Photon Wall case.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/workshop-t880-photon-funded-production.json \
  --command "python3 tools/behavior-tests/state_trace/workshop_t880_photon_funded_production_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_T880_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
