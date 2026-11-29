# Original Pirates Foil return after offshore delivery

This case replays the accepted offshore cargo delivery in the pinned original GOG Alien Crossfire game. It matches all three earlier checkpoints and 35 native events through MY2105. The earlier declared Pirates roster, Transport Foil mineral input, placement and boarding are retained. The continuation clicks the original Turn Complete control on two ordinary rounds after holding the Gaian units. It introduces no further fixture edits. [Original offshore delivery](ai-pirate-boarded-contract.md)

During original MY2105, the Foil starts at `[2,74]` with order words `[37,75]`, the tile of Port Svensgaard. The first coordinate rewrite already reads `[2,76]`, Safe Haven. The Foil reaches that tile with three movement thirds spent, then returns from the same action at nine thirds. The released Scout takes a separate action and moves from `[3,73]` to `[3,71]`. A further Foil action returns in place.

During original MY2106, the Foil starts an action at Safe Haven with order words `[2,74]` and returns there with words `[2,76]`, nine thirds spent, and no coordinate writes in that round. In the same phase, the Scout clears its former order and on a second call records destination `[4,70]`, then moves to that tile. The Foil and Scout keep their original home base and damage 0 throughout the observed continuation. The scoped actions and reads contain no Scout reboarding. They establish the order-word and location changes. Internal scoring and the reason for the Foil's transient next-round destination remain unobserved.

The settled MY2107 census adds a Pirates Scout Rover of design 448 at Port Svensgaard, with native home base slot 7. The city then queues Sea Colony Pod 450 with two minerals. The trace records those as settled observations. It does not assign the Rover a production call or the Gunship an escort role.

Two independent captures retain 45 new native events and three settled all-faction checkpoints. They include eight cities, all original actors and their native locations, research, treasury and directed relationship projections. The 1,600-tile digest excludes contour outside the predecessor's named sites, where contour varied in the earlier independent boots. The named route tiles retain the sampled tile fields, altitude and contour. The 1024×768 top-left viewport captures measure the Gaian city and governor labels, mission year and Turn Complete. The sea and land movement itself is observed through native tile coordinates. Original binaries, source assets and raw frames stay private.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-pirate-delivery-return.json \
  --command "python tools/behavior-tests/state_trace/ai_pirate_delivery_return_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-pirate-delivery-return.json \
  --repeat 2 --jobs 1 --timeout 600
```
