# Original University design consideration with starting Applied Physics

Two branches replay the [same seeded Gaian opening](ai-original-unit-design-contract.md) through MY2104. The control uses the stock University faction data. The other adds one starting technology token, Physic, to the original University's private faction file. Both branches retain the earlier Gaian–Hive relationship setup. The original loads the grant and reports Applied Physics as owned before it considers University designs.

The stock University enters the startup consideration routine with Information Networks (2) and returns without calling the design proposal. The grant branch enters with Information Networks (2) and Applied Physics (3). It calls the proposal with chassis 0, weapon 0, armor 0, reactor 1 and no special abilities. The original returns shared stock Scout Patrol slot 2, whose observed row is unchanged. The University has no active faction-local design at any of the five checkpoints, and its one Scout Patrol keeps the stock design ID. The [original Workshop research case](../ui/design-workshop-research-auto-design.md) independently observes Laser becoming available through Applied Physics.

Both University bases at (12, 8) run Scout Patrol at MY2101, then Colony Pod from MY2102 through MY2104. The waiting list stays empty and the settled mineral stock is 5, 6, 7 and 8. Both obtain Biogenetics on the initial round. In MY2103 and MY2104 the stock branch researches Applied Physics while the grant branch researches Social Psych. Both accumulate 2 then 4 labs.

Every active design across the shared table and all seven faction banks, each city queue, every actor location and the measured Gaian map controls stay identical across the pair. The University is outside the Gaian visibility mask, so its native coordinates and visibility are recorded separately from the measured Gaian viewport. The common original native events include the genuine stock Morgan and Spartan designs and Morgan's two selection and commit pairs. The University grant adds one entry and return pair under the same original startup consideration call. The trace covers this specific technology and opening through MY2104. Other technologies, longer designs and hidden selection scores remain open.

## Re-record

Use the licensed GOG Alien Crossfire 2.0 original, an isolated Wine and Xvfb/OCR runtime, and the pinned Windows Python helper. Create two fresh serial runs per branch. Keep raw artifacts private.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-unit-design-unlock.json \
  --command "python tools/behavior-tests/state_trace/ai_unit_design_unlock_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-unit-design-unlock.json \
  --repeat 2 --jobs 1 --timeout 600
```
