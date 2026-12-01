# Original Social Engineering refusal and same-year refund

Two original Alien Crossfire Transcend routes use the [paid Police State
fixture](crossfire-paid-upheaval.md), a 1024×768 display, seed 1 and a 40×80
arid map. The original starts with Doctrine: Loyalty in both cases. Seven
factions, seven native cities and fourteen units are present throughout.
The original Gaian capital Gaia's Landing is at tile `(38, 70)`.

## Insufficient reserves

The unfunded source keeps the single Doctrine: Loyalty change and omits the
`ENERGY, 100` starting bonus. All compared starting native fields outside
Gaian reserves match the original funded route. Police State is selectable
and the Social Engineering panel quotes 40. Clicking OK opens the original
Psych Chaplain warning with its downward graph, quoted expense 40 and reserves
11. A single OK acknowledges the warning and returns to the intact Police
State draft. Panel Cancel returns to the world, and reopening displays
Frontier. Native Gaian reserves remain 11, the paid ledger stays zero and
both committed models retain Frontier throughout all seven checkpoints.

## Same-year refund

The funded branch matches the six frozen original paid checkpoints through
the actual 40-credit payment. At 71 reserves and paid ledger 40, it reopens
Social Engineering showing pending Police State and selects Frontier. The
original information panel paints **Upheaval Refund +40 Credits**. Cancel
leaves the payment, pending Police State and 71 reserves intact. Reopening
reproduces the pending selection. Selecting Frontier again and pressing OK
immediately restores 111 reserves, clears the paid ledger and restores
pending Frontier while current Frontier remains active. Reopening confirms
the restored model. All thirteen checkpoints remain in MY2101.

Both routes use genuine pointer and keyboard input. The original observer
checks all fourteen unit and seven city records, all seven faction records,
Gaian active and pending models and ratings, reserve and paid ledger. The
location trace includes original painted dialog frames, original warning artwork
bounds, message and amount glyphs, actual controls, model selection, the
refund caption, map HUD and native actor tiles. Viewport rectangles are
half-open screen pixels. The refusal acknowledgment occupies `[182, 454, 840, 474]`
and the refund glyphs occupy `[513, 628, 676, 639]`. Every recorded checkpoint matches across two fresh
original repetitions. Further switches, exact-credit equality and refund
availability after advancing a year remain open.

[Case inputs](cases/crossfire-upheaval-limits.json) ·
[Original observation](observations/smacx-gog-2.0-crossfire-upheaval-limits.json)

```sh
python3 tools/behavior-tests/original_locations.py --match crossfire-upheaval-limits --kind all
```
