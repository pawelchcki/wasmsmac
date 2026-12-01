# Original TRACE520 Recycling Tanks purchase and completion

Two fresh processes of the pinned Alien Crossfire original load
`TRACE520.SAV`, a 230000-byte save with SHA-256
`fdaf593bf81396cfcf4725b01a5622dfe920af593852f11cbb7763b516bdc88c`.
They use separate Wine 11.20 game copies, exact private save copies, and the
original Load selector and summary. The case pins the primary save receipt,
session, starting and settled worlds, and the original action receipts. It
runs on a real 1024×768 display. At Load, OCR can render the digit 5 as S.
The visible selected filename is checked against those two readings, the
only available save's hash and size, the original MY2621 summary, and the
entire loaded native world from the sealed source.

[Case](cases/ai-late-recycling-tanks.json) · [Observation](observations/smacx-gog-2.0-ai-late-recycling-tanks.json)

## Original controls and measured checkpoints

- From MY2621, Ctrl+B opens Locate Base. The recorder measures the Gaia's
  Landing and Garden of Paradise rows, current focus, and sort, Zoom, OK and
  Cancel controls. It selects the Gaia's Landing row and uses the measured
  Zoom button to enter the city at native map tile (19,67).
- Change opens the original production catalogue. Native pagination reports
  22 options with 20 cards visible on the first page. The trace measures
  those 20 card frames and labels plus the footer. The pointer selects the
  original Recycling Tanks card, facility ID 3, at viewport bounds
  `[176, 285, 308, 390]`, and the recorder confirms it with OK. The project
  changes from Laser Penetrator (66) to Recycling Tanks (−3).
- The original Hurry quote gives a full cost of 128 against reserves of 569.
  Never Mind is initially selected. The recorder chooses Spend 128 Energy
  Credits and confirms with OK. Treasury then reads 441 and the city's
  minerals rise from 0 to 32. The facility does not appear until the next
  native turn.
- Escape returns to the strategic map. One ordinary Turn Complete reaches
  native turn 522, MY2622. The original Operations Director reports that
  Gaia's Landing builds Recycling Tanks. At that visible notice the facility
  is already installed. Signed project −3, stock 0 and treasury 441 are
  still visible in the native readback. The recorder acknowledges the
  default Zoom to Base Control choice using the measured OK.
- The city then shows Recycling Tanks in Facilities and Stockpile Energy
  (−69) as the current project. Treasury reads 445 and the city has no
  accumulated minerals. Local native mineral intake, adjusted intake and
  surplus rise from 0 to 1. The city paint corroborates the intake and
  surplus changes. Gaia's Landing is still owned by the Gaians and its
  population remains 7 in every measured stage.

The complete native worlds and all seven faction balances match across the
two fresh replays at all 13 checkpoints. At the final checkpoint, both
replays differ from the uninterrupted original in five unit records, one
non-capital city record, the Gaian faction record and one map tile. All
observed queues and relationships match the uninterrupted original there.
The raw worlds and the comparisons remain private.

The distributed observation contains 218 measured viewport rectangles and
13 native Gaia's Landing tile points, alongside the pinned provenance and
capital and treasury readbacks. It ends after the build acknowledgment in
MY2622. The exact installation write during the turn, partial payment and
Cancel branches, and the second catalogue page remain unobserved.

```sh
python3 tools/behavior-tests/original_locations.py --match ai-late-recycling-tanks --kind all
```
