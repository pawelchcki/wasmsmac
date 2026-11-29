# Original AI design creation and Morgan production

This trace starts before world generation in the [seeded Gaian campaign](ai-university-social-completion-contract.md) and follows all seven factions through MY2109. It preserves the existing declared bilateral Gaian–Hive Vendetta after the first-city checkpoint. It adds no technology, design, queue or production input.

The original startup calls design consideration for all seven faction slots. Morgan, which owns technology ID 1, asks for chassis 0, weapon 0, armor 1, reactor 1 and no special abilities. The original proposal returns native slot 256 and activates **Synthmetal Sentinels**, with native stored cost 2. The Spartans, owning technology ID 5, request chassis 1, weapon 0, armor 0, reactor 1 and no abilities. The proposal returns and activates slot 320, **Scout Rover**. Both rows have the native prototyped bit set on their first observed active return. Every active slot in the stock and seven faction banks is read at each settled checkpoint.

Morgan Base at (37, 53) enters the real project selector with a Colony Pod current. During the round ending MY2103, the selector returns slot 256. A separate original queue call applies that result and the current project becomes Synthmetal Sentinels. The base keeps the same project through MY2108. During ordinary production on the next round, the original creates Morgan unit slot 9 from design 256 at (37, 53). On the settled MY2109 map, the unit remains on that tile and the city's current project is Colony Pod. The prototyped bit remains set throughout this scenario.

The University completes Applied Physics in the round ending MY2107. Its original design consideration calls the proposal routine with chassis 0, weapon 0, armor 0, reactor 1 and no abilities. The original returns stock Scout Patrol slot 2. No active local design changes during the call or at that settled checkpoint. In the next round, two Morgan design considerations each return the existing slot 256 twice and make no further active design changes. Its other raw flag bits change from 197 to 5 by the MY2108 endpoint. The cause and meaning of that flag change are open.

The record includes all original current and waiting city projects, faction technologies, actors and their native tile positions, camera, and the painted Gaian map labels and controls. Morgan Base and the newly built unit stay outside the Gaian visibility mask, so their positions come from native state. The trace covers only calls and effects on this seeded route. Design scoring, the cause of this exact choice among alternatives, and later upgrades remain open.

## Re-record

Use the licensed GOG Alien Crossfire 2.0 original with the isolated Wine, Windows Python and Xvfb/OCR runtime. Run two fresh serial original sessions. Keep raw screenshots, records and original binaries in private artifacts.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-original-unit-design.json \
  --command "python tools/behavior-tests/state_trace/ai_original_unit_design_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-original-unit-design.json \
  --repeat 2 --jobs 1 --timeout 600
```
