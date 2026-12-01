# Original Gaian Energy Banks maintenance

This case visits Energy Banks on the pinned Alien Crossfire original at
1024×768. It starts with the same Citizen, seed-1, 40×80 arid world as the
[stock Energy Banks case](energy-banks-locations.md). The Gaian capital Gaia's
Landing is native base 0 at `(19, 67)`. Every checkpoint records all seven
factions, their city and actor positions, city job/production data, installed
facilities, and native treasury accounts.

1. Open Energy Banks from HQ. The original shows 11 reserves, 1 income, zero
   maintenance and +1 per year. Headquarters appears at zero in the capital's
   budget and the faction maintenance pane.
2. Accept the original Scenario Editor warning. Open Gaia's Landing, choose
   Edit Base → Edit base facilities, select Recreation Commons and press Toggle.
   The original paints the highlighted row and changes its status from Not
   Available to Present. The installed facility bit and base Facilities panel
   confirm the fixture. The editor is deactivated before the ordinary turn. An
   original tooltip overlaps the first two inventory statuses in the sampled
   opening frames. Those statuses are outside those frames’ text findings.
3. Reopen Energy Banks. Recreation Commons appears at cost 1 in the base
   budget and −1 per year in the faction maintenance pane. Total maintenance
   reads −1 and net income reads zero per year. Reserves still read 11.
4. Hold the human Scout and advance the actual turn to MY2102. Reopen Energy
   Banks, then close it. The original retains 11 reserves across the turn with
   the facility, while the independent frozen stock control reaches 12. The
   native Gaian maintenance ledger changes from 0 to 1 after the turn. All six
   opposing reserves and the complete native actor and city projection match
   the frozen control at both years.

The location sample includes the report panes and all visible report icons,
base and faction facility rows, numeric glyphs, footer controls, Scenario Editor
consent choices, the visible facility inventory rows and scroll controls, and
Gaia's Landing city/map readbacks. Viewport rectangles are half-open screen
pixels from the top left. City and unit coordinates are original map tiles.
See the [case](cases/crossfire-human-maintenance.json) and
[repeat-backed observation](observations/smacx-gog-2.0-crossfire-human-maintenance.json).

```sh
python3 tools/behavior-tests/original_locations.py --case gaian-recreation-commons-annual-budget --kind all
```

The installation is fixture preparation through the original editor. Natural
facility construction, who receives waivers, reserve exhaustion, later turns,
and bilateral Commerce are outside this case.
