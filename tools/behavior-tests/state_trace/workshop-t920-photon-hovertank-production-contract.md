# Original TRACE920 Photon Wall Hovertank production and first move

Two fresh original Alien Crossfire processes load an owner-only TRACE920
copy at MY3021 and reproduce the accepted Hovertank design and city
Cancel sequence. They return to Resplendent Oak with its original Base
Locator row selected. The genuine city Change control offers Photon
Evasive at index 3 with 0 turns. Actual OK changes the active project from
Hologram Theatre (−11) to design 72. Its 42 stored minerals, empty waiting
queue and Gaian treasury of 614 credits remain unchanged.

One actual Turn Complete pauses for two original Operations Director
notices. The first, at native turn 921, reports that the Hive's U.N.
Headquarters builds Sky Hydroponics Lab. Actual OK advances to the
Sunspot Disruption notice at native turn 922. The original warns that
communications are disrupted and diplomatic Commlinks may be disabled
for up to 20 turns. The second actual OK returns to the settled MY3022
map. Oak's project still has 42 stored minerals and there is no design
72 actor at either notice. The original Hive reserve reads 55 before
the turn, 72 at the first notice and 110 at the second.

The actual settled turn produces Photon Evasive at native actor slot
302, Gaian owner 1, home city slot 40 and tile (4,38). Oak keeps
project 72 with one stored mineral, and the Gaian reserve reads 615.
Design 72 retains Hovertank, Laser, Photon Wall and Fusion. Its raw flags
change from 1 to 5 and its native prototyped flag becomes true. The old
Recon Tank at slot 257 remains held at (2,38) and homed in Children of
Earth, whose original Recon Tank project and one mineral stay intact.

With the new unit active, a real KP_Right input moves it from (4,38)
to (6,38) and increments native spent movement from 0 to 3. It remains
the active unit with its original home, zero damage and no orders. The
separate friendly Recon Speeder at native slot 34 already occupies the
destination and keeps its position, home, movement and order. The
selected unit panel displays `(2-5-3*2)`, Green, Resplendent Oak,
Moves: 2 and No Orders after arrival. This replay ends on that stack.

Painted controls, modal text, city and active-unit HUD bounds use a
physical 1024×768 viewport with a top-left origin and exclusive right
and bottom edges. Actor projections are separate from native tile
coordinates. The original seven faction, city, unit and queue samples
remain present. Private original frames, saves and other raw receipts
stay outside the repository.

## Re-record

Use the sealed TRACE920 save, named original receipts and pinned expansion
runtime required by the original Hovertank design case.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/workshop-t920-photon-hovertank-production.json \
  --command "python3 tools/behavior-tests/state_trace/workshop_t920_photon_hovertank_production_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_T920_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
