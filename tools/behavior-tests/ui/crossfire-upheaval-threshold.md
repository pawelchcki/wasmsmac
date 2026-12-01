# Original 39- and 40-credit Police State threshold

The pinned Alien Crossfire original starts the same seed-1, 40×80 arid world
at Transcend as the [earlier payment case](crossfire-paid-upheaval.md).
A private original Gaian source copy keeps Doctrine: Loyalty and adds
`ENERGY, 28` or `ENERGY, 29`. The original initializes at 39 or 40 credits,
respectively. Both branches use the original 1024×768 display, actual Social
Engineering controls and a normal turn. All seven city and fourteen unit
records originate from the native game. Gaia's Landing is at tile `(38, 70)`.

| Original edge | Starts with 39 | Starts with 40 |
| --- | --- | --- |
| Draft Police State | 40-credit quote | 40-credit quote |
| Panel OK | Psych Chaplain warning with 39 available and only OK | Psych Chaplain asks whether to pay 40, with Never mind initially selected |
| Decision in MY2101 | Acknowledge and Cancel. 39 credits, paid ledger 0, current and pending Frontier | Select Pay and confirm. 0 credits, paid ledger 40, current Frontier, pending Police State |
| Normal MY2102 | 40 credits, paid ledger 0, Frontier current and pending | 1 credit, paid ledger 0, Police State current and pending |

Acknowledging the warning returns to the uncommitted Police State draft.
Selecting Pay alone leaves the treasury at 40 and ledger at zero. The native
changes occur on confirmation. The paid route advances normally from zero
reserves. Both routes gain one credit in the ordinary next year. In the paid
route, Efficiency 0, Support 2 and Police 1 become current at MY2102.

Two fresh original repetitions match all 18 checkpoints. The recorder compares
every original world and faction state to the earlier independently recorded
paid and declined routes with the declared initial credit difference. The 39-
and 40-credit branches also share matching observed city, unit, production and
research state and all six opposing faction accounts. The location sample
covers the two original modal frames, artwork bounds, text, controls and
selection, the registered Social Engineering controls, map HUD and original
actor coordinates. Viewport bounds are half-open pixels from the top left.
Refunds and later switches are outside this pair.

[Case inputs](cases/crossfire-upheaval-threshold.json) ·
[Original observation](observations/smacx-gog-2.0-crossfire-upheaval-threshold.json)

```sh
python3 tools/behavior-tests/original_locations.py --match crossfire-upheaval-threshold --kind all
```
