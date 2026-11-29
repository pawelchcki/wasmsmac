# Original Spartan Recon Rover availability through MY2138

The original stock campaign continues from the [verified Scout Rover construction](ai-spartan-rover-contract.md). The recorder verifies all 24 overlapping original checkpoints and follows 19 further ordinary turns with the same map, seed, factions and earlier Gaian–Hive fixture. Sparta Command starts with Colony Pod current, two live Scout Rovers on design 320, and the separate armed Recon Rover design 321.

The return to MY2119 opens the Gaian Operations Director design proposal. The original paints the dialog, its caption, both choices and OK. No is already selected. Clicking the measured OK resumes the same mission year. The observed return also advances Gaian treasury and research and changes one raw flag field in the Gaian design. The Spartan queue, units and local design records match across the proposal. The later MY2120 checkpoint captures the first resumed Spartan turn.

Sparta Command's two recorded native selections are in the rounds ending MY2120 and MY2138. Both return Colony Pod, which stays current. Across 19 paired native production calls, the settled mineral stock rises from 0 to 19. The watcher records no Spartan unit allocation or direct design upgrade at its guarded call edges. Every settled actor inventory still shows two Spartan Scout Rovers on design 320. Native unit table slots change after world-wide roster compaction, and the trace records the slots separately at each checkpoint.

The active Recon Rover keeps weapon 1, and its native prototyped bit stays set. The raw flag field changes from 197 to 5 by MY2120, when the Spartans acquire Biogenetics. The original registers Synthmetal Garrison 322 and Laser Squad 323 by MY2138, alongside the observed acquisition of Industrial Base. The city still selects Colony Pod at that checkpoint. The trace leaves the relationship between these flag changes and hidden AI scoring open.

Every new checkpoint includes the seven factions, all present actors and cities, active designs, current and waiting projects, and the 1,600-tile census and terrain projection. The painted Gaian map has measured year, city, Turn Complete and active-unit labels. The Spartan city and units are outside the Gaian viewport, so their locations come from the native map and visibility masks. Later Recon Rover selection, construction or upgrading is outside the observed years.

## Re-record

Use the licensed GOG Alien Crossfire 2.0 original, isolated Wine, Xvfb and OCR, and the pinned Windows Python helper. The longer campaign runs only during original recording. The focused automated tests replay the recorded evidence without original assets.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-spartan-recon-use.json \
  --command "python tools/behavior-tests/state_trace/ai_spartan_recon_use_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-spartan-recon-use.json \
  --repeat 2 --jobs 1 --timeout 600
```
