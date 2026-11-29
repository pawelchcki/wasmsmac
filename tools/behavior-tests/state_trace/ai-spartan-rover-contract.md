# Original Spartan Scout Rover selection, construction and first action

The original seeded Gaian campaign follows all seven factions through MY2119. It preserves the prior Gaian–Hive fixture, map, seed and ordinary controls. The recorder only reads the Spartan registry, queue and native actions. The [stock design trace](ai-original-unit-design-contract.md) and the [University research route](ai-university-social-completion-contract.md) guard the overlapping checkpoints.

At world creation the Spartans own Doctrine: Mobility (5). Their actual proposal activates Scout Rover slot 320 with chassis 1, weapon 0, armor 0, reactor 1 and no special abilities. The starting Rover is already present in slot 4 at Sparta Command (32, 20). In the round ending MY2103 the original Sparta Command selector returns 320 from a current Colony Pod project. Commit changes the project to Scout Rover and the stock from 7 to 6 minerals. A second selector and commit retain 320 with stock 6.

The Spartans acquire Applied Physics (3) in the round ending MY2111. The same original consideration routine first proposes chassis 1, weapon 1, armor 0, reactor 1 and no special abilities, activating the separate Recon Rover slot 321. The next proposal returns existing Scout Rover slot 320. The Scout Rover remains on Sparta Command’s queue throughout. Both faction design records are still active on the settled MY2119 map.

Sparta Command enters the round ending MY2119 with 21 minerals and Scout Rover current. The ordinary original production call reaches allocation with zero remaining minerals and creates a second Scout Rover in unit slot 10. It starts at (32, 20) with home base slot 4. The call returns with Colony Pod current.

The new Rover acts first in the Spartan faction’s native dispatch. It enters with order 24 and zero movement thirds spent. Its call returns 1 with order 2 and six thirds spent, still at the capital with zero observed coordinate writes. The starting Rover then takes two original actions from (34, 24) through (36, 24) to (38, 24). The original’s intermediate coordinate writes are preserved as native values. Its negative temporary pairs represent no map tile.

The trace records every active design, all city queues, all actor locations, and the Gaian year, city, unit and turn-control paint where shown. Both Spartan Rovers and Sparta Command are offscreen. Their coordinates are native map tiles with separately recorded visibility masks. The four Gaian research controls in MY2112 remain on the route. Selection scores and later Recon Rover use stay outside this capture.

## Re-record

Use a locally installed licensed GOG Alien Crossfire 2.0 original, isolated Wine and Xvfb/OCR, and the pinned Windows Python helper. Keep original artifacts private and run two fresh serial sessions.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-spartan-rover.json \
  --command "python tools/behavior-tests/state_trace/ai_spartan_rover_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-spartan-rover.json \
  --repeat 2 --jobs 1 --timeout 600
```
