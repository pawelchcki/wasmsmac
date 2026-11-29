# Original Alien Crossfire compact Workshop retirement

The [case](cases/crossfire-workshop-retirement.json) replays the
[funded compact Workshop setup](crossfire-workshop-upgrade.md) against the
pinned Alien Crossfire original. The copied Gaian source grants Applied
Physics, Industrial Base and the starting credit bonus. The shared guarded
mineral input raises the confirmed Laser Infantry project from 13 to 15
minerals. One original Hold advances to MY2102, builds unit 7 at Gaia's Landing,
and leaves zero minerals. Seventeen native checkpoints match the funded
prefix through selection of slot 66.

| Original action | Observed result |
| --- | --- |
| Retire, then Enter | The Chief Engineer warns that one unit will be disbanded. “Never mind.” is focused by default, and Enter returns to the same Laser Infantry draft. All seven factions, built units, cities, queues, treasuries and committed designs are preserved. |
| Retire again, Down and Enter | Reopening resets focus to “Never mind.” Down selects “Retire Laser Infantry design.” Enter disbands unit 7 and removes committed design 66. Gaia's Landing switches to Stockpile Energy at signed native project ID `-69`. The empty queue, zero mineral stock and all treasuries are preserved at MY2102. The Workshop selects a blank Hand Weapons draft in slot 66. |
| Done | With a held Scout and no active selected unit, the original continues to MY2103. Gaia's Landing displays Stockpile Energy on the map, and Gaian credits rise from 112 to 114 during the year transition. The trace preserves all seven factions' state across that separate advance. |
| Click Gaia's Landing and Change | The city displays two white title lines, “Stockpile” and “Energy,” with no numeric turn estimate in its usual production position. The picker still offers Laser Squad and five other options. It focuses Stockpile Energy at index 4 with offer ID 69. The retired Laser Infantry design is absent. |
| Escape, close the city and reopen Workshop | Gaia's Landing keeps Stockpile Energy and the empty waiting queue. Slot 66 remains available as a blank draft, and the original roster has no Laser Infantry entry. |

The [recorded observations](observations/smacx-gog-2.0-crossfire-workshop-retirement.json)
contain 13 checkpoints across two matching original runs. The dialog exterior
is `[134, 171, 665, 428]`, the inset is `[141, 178, 658, 423]`, the decline and
confirm rows are `[153, 343, 644, 362]` and `[153, 365, 644, 384]`, and OK
is `[153, 393, 644, 413]`. Bounds are physical 800×600 viewport pixels with
exclusive right and bottom edges. The outer measurement excludes the
repainted Retire control beneath the dialog. The trace measures the painted
focus, captions and lines, the city map anchor, treasury and production
presentation, and all 15 visible Change card frames. Non-Stockpile card
details retain their recorded native strings and independent painted glyph
bounds. Raw original screenshots stay private.

The [1024×768 built-retirement case](design-workshop-built-retirement.md)
covers the earlier Laser Squad fixture and ends in MY2104. The compact
recording covers one built unit, one active project, an empty waiting queue
and the observed first year transition. Animation timings, retirement
with additional queues, and later years remain outside this capture.

## Re-record

Use the original assets, Wine and Windows Python helper from the
[stock Workshop case](design-workshop-trace.md).

```sh
PYTHONPATH=tools/behavior-tests \
GLSMAC_CONTEXT_BOOTSTRAP_LOCK=/tmp/wasmsmac-original-capture-wine.lock \
  python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-workshop-retirement.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_workshop_retirement_original.py --assets /path/to/original --wine /path/to/wine --artifacts /tmp/smac-compact-workshop-retire-raw' \
  --output /tmp/smac-compact-workshop-retire.json --repeat 2 --jobs 1 --timeout 600
python3 -m unittest discover -s tools/behavior-tests -p 'test_crossfire_workshop_retirement.py'
```
