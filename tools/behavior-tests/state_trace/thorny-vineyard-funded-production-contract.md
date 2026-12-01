# Original funded production in Thorny Vineyard

Two fresh original Alien Crossfire processes load the same sealed
`BR641.SAV`. Each repeats all 14 published opening checkpoints of the
original no-debit case through its affordable MY2743 quote. The actual
founding, city selection, production selection, first insufficient
quote and ordinary turn agree with that case. The common prefix is
linked by its frozen archive digest.

The Operations Director quotes 296 energy credits when Thorny Vineyard
has project 67 and two stored minerals and Gaia has 315 energy credits.
Clicking the actual full 296-credit row moves the painted focus to it.
The city's production, all actors and all faction treasuries are
unchanged at this checkpoint. The actual original OK removes 296
credits from Gaia and raises stored minerals from two to 40. The
existing project and its empty waiting list stay in place. All six
other treasuries keep their prior values. The supported original unit
does not yet exist.

The next ordinary Turn Complete opens the Chief Planetologist’s
Solar Flares notice in native turn 644. The saved pause records native
flare word 1, city 45 still holding project 67 with 40 minerals and a
Gaian balance of 19. There is still no design 67 actor. Clicking the
measured original notice OK leads to settled MY2744.

The new Rover Formers at native slot 148 belongs to Gaia, uses the
existing prototyped design 67, and has home city slot 45 at native tile
(39,37). It is active, undamaged and has spent zero movement. The
painted HUD reads Rover Formers, (0-1-2), Thorny Vineyard, Moves: 2,
and No Orders. The city still holds project 67 with two stored
minerals and no waiting projects. Gaia has 20 energy credits. The
other eight Gaian units in the paused world remain at the same tile
with home slot −1 and retain their paused native identities.

This trace bounds actor birth between the paused notice and the
settled map. It records actual payment and production, and makes no
claim about how the original computes quote prices, which event
causes the unit birth, or the later effects of Solar Flares. Partial
payment is a separate original branch. The raw original saves and
screenshots stay private. Physical locations use 1024×768 viewport
pixels and exclusive right and bottom edges. Native actor, city,
and camera positions retain their source coordinate spaces.

## Re-record

Supply the pinned expansion runtime and owner-only BR641 source
files declared in the original no-debit case. Each repetition loads
a fresh copy.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/thorny-vineyard-funded-production.json \
  --command "python3 tools/behavior-tests/state_trace/thorny_vineyard_funded_production_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_THORNY_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
