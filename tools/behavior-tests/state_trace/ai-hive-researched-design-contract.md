# Original Hive research, design and production

A fresh pinned GOG Alien Crossfire 2.0 process uses the original Load Game selector and confirmation to open the unchanged private `TRACE020.SAV` made in MY2121 of the [stock-faction Gaian campaign](original-campaign-longitudinal.md). It replays three ordinary original Turn Complete actions. The human acknowledges the Gaian Industrial Base report, selects Social Psych, then acknowledges the Gaian vehicle prototype monument and gallery. The title and native state already report MY2121 in the summary, before the final confirmation returns to the map. The original seed-1 setup precedes the load. The subsequent replay makes no Hive inputs or direct game-state writes. The save is an immutable private fixture identified by its recorded byte count and SHA-256.

| Settled original year | Hive research and design | The Hive, base slot 1 at `(1, 3)` |
| --- | --- | --- |
| MY2121 | Owns `[6, 43]` and researches Industrial Base `(1)` with seven accumulated labs. The faction's slot `128` is absent. | Scout Patrol `2`, 20 minerals, no waiting orders. |
| MY2122 | Now owns `[1, 6, 43]` and researches Applied Physics `(3)`. Synthmetal Sentinels `128` appears as an active prototyped Hive design. | Selects `128`, 14 minerals, no waiting orders. A new stock Scout Patrol is present. |
| MY2123 | The same recipe remains active. | Still `128`, 17 minerals, no waiting orders. |
| MY2124 | A new native Hive unit in slot `19` first appears in the settled census with design `128`, home base `1`, damage zero and Hold order at `(1, 3)`. | Colony Pod `0`, 2 minerals, no waiting orders. |

The observed recipe has Infantry chassis `0`, Hand Weapons `0`, Synthmetal Armor `1`, Fission Plant `1`, no special ability bits and stored cost `2`. Stock `alphax.txt` lists Industrial Base as Synthmetal Armor’s prerequisite. The observed year boundary joins the Hive’s acquisition, registry appearance and city selection. The measurements do not order the calls within that year or establish why the original chose this design. Unit appearance, independent home slot, queue transition and mineral stock are recorded at settled boundaries.

The trace retains all seven native faction slots, positions, units and home assignments, cities and queues, treasuries, relations, and the original active design table. The original Hive actor is outside Gaian visibility, and no painted opponent rectangle is assigned. Painted half-open 1024×768 rectangles cover the exercised Load controls, Gaian research and monument, and the Gaian map controls. The original reload matches the primary game’s measured world at MY2121. The non-primary replay takes a different Peacekeeper research target after the first turn and places one University Scout on a different tile by MY2124. Those changes remain visible in the branch record and are distinct from the Hive sequence, which agrees with the primary campaign.

## Re-record

Use the pinned licensed original and private milestone save with the isolated Wine, Xvfb, Windows Python and OCR runtime. Keep raw captures and the save outside the checkout. The recorder requires two fresh matching original launches before the resulting normalized observation is accepted.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-hive-researched-design.json \
  --command "python3 tools/behavior-tests/state_trace/ai_hive_researched_design_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --save $SMAC_PRIVATE_MY2121_SAVE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output $SMAC_PRIVATE_ARCHIVE --repeat 2 --jobs 1 --timeout 600
```
