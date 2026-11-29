# Alien Crossfire Council and Governor election at physical 800×600

The pinned GOG Alien Crossfire original runs under Wine 11.20 on a private, unscaled 800×600 desktop. The seeded Gaian opening matches the compact pre-contact record. The fixture adds reciprocal contact with all six opponents through 12 verified directed 0-to-8 writes. The subsequent actions use the original Commlink, agenda, Vote and OK controls. [Compact Commlink](crossfire-commlink-viewport.md), [wide Council agenda](planetary-council-locations.md), [wide Governor election](planetary-governor-vote.md).

- **Agenda.** Commlink paints all six contact names, Council and Votes 1. The original Protocol Director registers at `[120,87,711,387]` and its list focuses Elect Planetary Governor. The row paints New Governor Appointed alongside the motion. The recorded prompt, emblem, row, OK and Cancel sit above the map, with the contact panel still visible at the right edge.
- **Ballot.** OK opens the native Council window at `[10,0,822,387]`. Its rightmost 22 logical pixels are beyond the 800×600 display. The visible top stroke is `[34,0,766,1]` and all seven seat portraits are visible. The recorder measures the seat frames, leaders, emblems, vote weights and vote indicators, plus the proposal pane and separate lower-HUD Vote control.
- **Candidate and outcome.** Eligible Candidates paints Abstain and all seven leaders. Down selects Deirdre. OK casts Gaian vote 1. Lal has two votes and is elected, with native Governor and winner both set to faction slot 7. The seven original seats reflow around Lal, and Lal Elected paints at `[342,359,461,374]`.
- **Return.** The result OK closes the board, restores the six-row Commlink and returns focus to Detail Map. The Council registration retains its rectangle with its visible flag cleared. The native tally and elected Governor persist on this return to the same-year map.

All eight corresponding wide native checkpoint digests agree with the compact source, covering the seven players, research, cities, units, treasuries and all 56 directed relationship slots. Opening the ballot writes the other 30 opponent-to-opponent contact words. The raw actors and camera hold their positions. The candidate selector's paint and modal state are observed while the Council board stays mounted. Its separate native widget registry, portrait animation timing, other motions and natural contact discovery remain outside this case.

Two fresh original runs matched at all nine checkpoints. The location index lists 232 painted viewport rectangles, 18 registered viewport rectangles, four board-to-viewport intersections and 17 native parent-local rectangles. Original game assets and raw captures stay private. [Case](cases/crossfire-council-viewport.json), [original recorder](crossfire_council_viewport_original.py), [normalized observations](observations/smacx-gog-2.0-crossfire-council-viewport.json), [asset-free tests](../test_crossfire_council_viewport.py).

```sh
python tools/behavior-tests/original_locations.py --case crossfire-governor-election-800 --viewport 800x600 --summary
python tools/behavior-tests/original_locations.py --case crossfire-governor-election-800 --checkpoint cast-vote --match 'Lal elected'
```
