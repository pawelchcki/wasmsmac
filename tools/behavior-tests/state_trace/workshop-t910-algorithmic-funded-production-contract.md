# Original TRACE910 full Hurry and enhanced Probe Team production

Two fresh original Alien Crossfire processes load an owner-only TRACE910
copy at MY3011. They replay the accepted Algorithmic Enhancement design,
Apply and city catalogue sequence through focus on the enhanced Probe
Team at Resplendent Oak. Actual City Change OK changes Oak's project
from Hologram Theatre (−11) to design 71. It keeps 32 stored minerals,
an empty waiting queue and the Gaian reserve of 714 credits. The city
shows Turns: 8. No living unit uses design 71 at this checkpoint.

Actual Hurry opens the Operations Director quote. The original shows
19 energy credits required and 714 available. Never Mind is initially
highlighted. Clicking Spend 19 Energy Credits moves the highlight and
preserves the native queue, stock, actors and all treasuries. Actual OK
charges exactly 19 from the Gaian reserve, leaving 695. Oak's stored
minerals rise from 32 to 40. The city shows Turns: 0. Its project and
waiting queue remain unchanged. The design is already prototyped, and
there is still no design 71 actor.

One ordinary Turn Complete settles at MY3012. The original map message
says Resplendent Oak builds Enhanced Fusion Speeder Probe T. The new
active Gaian unit is original native slot 283, design 71, home city slot
40 at tile (4,38). Damage, spent movement, order and work read zero.
Design 71 retains Algorithmic Enhancement bit 268435456 and flags 261.
The unit panel paints `(0-2-2*2, ENHANCED)`, Hardened, Resplendent Oak,
Moves: 2 and No Orders. Oak keeps project 71 with one stored mineral.
Gaia's reserve reads 697 and the Hive reads 0 after the ordinary year.

The settled census records the nearest Hive actors by wrapped coordinate
step lower bound. The nearest unit is native slot 203 at (5,27), six
steps by that measure. The nearest Hive base sites are (12,48) and
(1,53), nine steps by the same wrapped coordinate measure. This route
ends at birth before the Probe Team moves or opens a foreign mission menu.

The full Hurry option is the only payment selected. Recorded original
geometry includes the quote, choices, selected row, city project, map
message, active HUD and unit projection in a physical 1024×768 viewport.
Right and bottom rectangle edges are exclusive. All seven original native
faction slots and all sampled city and unit locations remain present in
the record. Original frames, saves and other raw receipts stay private.

## Re-record

Use the sealed TRACE910 save, named original receipts and pinned expansion
runtime required by the original Algorithmic Enhancement case.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/workshop-t910-algorithmic-funded-production.json \
  --command "python3 tools/behavior-tests/state_trace/workshop_t910_algorithmic_funded_production_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_T910_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
