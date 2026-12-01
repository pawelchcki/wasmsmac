# Original human Social Engineering upheaval

The pinned Alien Crossfire original opens at physical 1024×768 with the
seed-1 40×80 arid world, standard rules, Gaians and Transcend difficulty.
The private Gaian source copy uses the same Doctrine: Loyalty and `ENERGY,
100` preparation as the [Citizen Politics trace](social-engineering-politics.md).
The original loads technology 43, verifies native difficulty 5 and starts
with 111 credits. Gaia’s Landing is at native tile `(38, 70)`. The settled
world has seven bases and fourteen units. The two routes share this fixture and the same original
button and ordinary turn inputs through the quote.

Selecting Police State in the actual Politics row paints an upheaval cost of
40 on the Social Engineering panel. Clicking OK opens the Psych Chaplain
quote. It displays 40 credits with 111 available. The first choice, Never mind,
has initial focus. Selecting Pay 40 energy credits changes the painted focus.
The treasury and paid-cost ledger change only when the quote is confirmed.

| Original edge | Treasury | Paid ledger | Pending | Current |
| --- | ---: | ---: | --- | --- |
| Quoted, including after changing reply focus | 111 | 0 | Frontier | Frontier |
| Never mind, then panel Cancel | 111 | 0 | Frontier | Frontier |
| Confirm Pay | 71 | 40 | Police State | Frontier |
| Paid route, reopened in MY2102 | 72 | 0 | Police State | Police State |
| Declined route, reopened in MY2102 | 112 | 0 | Frontier | Frontier |

Never mind returns to the still-highlighted Police State draft. Cancel
then closes that draft. After Pay, the active ratings remain Frontier until
the ordinary turn, with the original pending Efficiency 0, Support 2 and
Police 1. Those ratings become current in MY2102. The two routes preserve
the same observed unit, city, production and research state at each matching
turn boundary, along with all six opposing factions' Social Engineering and
energy. Both normal turns yield one credit of income.

The two repeat-backed cases record nine checkpoints each. They index the
captured original policy controls and caption, draft charge, registered policy
and allocation controls, quote frame and portrait bounds, choice and button
glyphs, original map HUD and all actors' native map positions. Viewport
bounds are half-open pixels from the top left. The quote obscures part of
its parent window, whose registered geometry is recorded separately from
painted content. Native paid and pending values are read-only observations.

The trace covers one switch and one normal turn at Transcend. Open cases include
subsequent paid switches, refunds, insufficient reserves, other factions and
policies, and quote audio timing. The Citizen activation trace records zero cost
for its opening fixture. The Morgan AI trace records a separate selection and
payment. [Citizen activation](../state_trace/social-politics-activation.md) ·
[Morgan AI selection](../state_trace/ai-morgan-free-market-contract.md)

[Case inputs](cases/crossfire-paid-upheaval.json) ·
[Original observation](observations/smacx-gog-2.0-crossfire-paid-upheaval.json)

```sh
python3 tools/behavior-tests/original_locations.py --case gaian-transcend-police-state-upheaval-paid --kind all
```
