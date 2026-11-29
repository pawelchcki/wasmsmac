# Original rival capitals choose their first research targets

The pinned original GOG Alien Crossfire runs its seed-1 40×80 arid opening on Citizen with stock Gaians and six rivals. The recorder uses the same declared starting input and actual Gaian Hold and Turn Complete controls as the frozen later-opening trace. It compares the original four settled worlds through MY2104 against that archive, including all seven factions, research, bases, worked masks, production and unit positions. No additional game-state fields are staged. [Frozen opening route](ai-later-opening-contract.md)

Hardware execution watches bind the original capital research call and return, selector and nested chooser entry and return, actual target-field store, and the later labs comparison. The recorder verifies the original caller, active faction, native city slot and coordinates, return stack, chooser arguments, and ownership bitmap. Faction dispatch calls separate observed research frames. The numeric chooser operands are retained as read, including `[owner, 0, -1, 0]`. The research observer covers the rival call path only.

| Settled year | Rival | Capital tile | Labs contributed | First target ID |
| --- | --- | --- | --- | --- |
| 2103 | University | [12, 8] | 2 | 32 |
| 2103 | Morgan | [37, 53] | 1 | 45 |
| 2103 | Spartans | [32, 20] | 1 | 3 |
| 2103 | Peacekeepers | [14, 60] | 1 | 6 |
| 2104 | Hive | [1, 3] | 1 | 3 |

Each of these five choices credits the labs before entering the nested chooser, returns a research target while the slot is still unset, and writes that target before returning from the outer selector. Four following-round calls preserve their previously selected target and compare their accumulated labs to 10. Their measured labs are 4 for the University, 3 for Morgan, and 2 each for the Spartans and Peacekeepers. Both Believer calls at [9, 13] and the earlier Hive call contribute zero, return with zero accumulated labs and target −1, and reach neither watched selection nor comparison. The ownership bitmap is unchanged across each of the twelve rival research calls. The source reads research labels independently from the live original technology table.

The three MY2102–2104 maps add a recoverable 1,600-tile native census, all entity tile coordinates and visibility masks, directed faction data, and measured glyphs for the mission year, Turn Complete, and Gaia’s Landing. The glyph bounds use 1024×768 top-left viewport pixels. Research events are aligned to these settled maps. Individual rival city pixels, per-candidate chooser scores, raw-operand interpretations, and timing within the displayed frame remain unobserved. Raw original data and debugger receipts remain private.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-first-research-targets.json \
  --command "python tools/behavior-tests/state_trace/ai_first_research_targets_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-first-research-targets.json \
  --repeat 2 --jobs 1 --timeout 600
```
