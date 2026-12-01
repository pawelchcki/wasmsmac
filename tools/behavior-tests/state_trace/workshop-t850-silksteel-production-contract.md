# Original TRACE850 Silksteel Sentinels production

Two fresh original Alien Crossfire processes load an owner-only TRACE850
copy at MY2951. The previous repeat-verified Silksteel Armor Workshop
sequence supplies the original authored design and production-picker
checkpoints. Replay the actual Workshop Apply and choose the Silksteel
Sentinels card at Children of Earth. Click the original production OK at
(561,515). The capital's active project changes from Aerospace Complex
(−29) to design 71. It keeps 49 stored minerals, an empty waiting queue
and 1,149 energy credits in the Gaian treasury. The original city shows
Silksteel Sentinels and Turns: 0. The native actor census first shows
design 71 on the map after the next turn settles.

Click the original map Turn Complete at (890,584). One ordinary year
settles at MY2952. The original message reports that Children of Earth
builds Silksteel Sentinels. The new active unit at native slot 193 belongs
to the Gaians, is home to Children of Earth (native city slot 39), and is
at tile (0,38). It has damage, spent movement, order and work all zero.
Its design keeps Infantry, Laser, Silksteel Armor and Fusion. Design 71
changes from raw flags 1 to 5 and from unprototyped to prototyped.

The city keeps project 71 with 1 stored mineral and an empty waiting
queue. Resplendent Oak retains project 67 and goes from 4 to 5 minerals.
Gaia's treasury reads 1,154 after the ordinary annual interval. The turn
also contains changes in the rest of the world, including the Hive reserve
reading 47 before and 0 after. The trace retains all seven native faction
rows, every observed base and unit location, native design registry and
queue states. The measured route uses ordinary annual production and
records stored mineral balances before and after the turn.

The chosen-production, pending project before the turn and settled birth
are measured separately. The first measured post-turn screen is the settled original map. Original map/city controls, roster/production focus, the build
message and the unit title use a physical 1024×768 viewport with a top-left
origin and exclusive right and bottom bounds. The build-message wording is
anchored to the original painted Builds and Silksteel Sentinels glyphs,
the prior city position and the native home. Private original images,
saves and raw receipts stay outside the repository.

## Re-record

Use the sealed TRACE850 save, named original receipts and pinned expansion
runtime required by the original Silksteel Armor case.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/workshop-t850-silksteel-production.json \
  --command "python3 tools/behavior-tests/state_trace/workshop_t850_silksteel_production_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_T850_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
