# Original Classic stopped contact and Psi Combat after turn 70

Two isolated stock Classic processes independently load the protected [turn-70 RIVALGNU.SAV](classic-rival-colony-cadence-turn-070.md). The measured native state equals the source in both processes at painted MY2171. Each process continues through original ordinary turns and reaches a different measured interruption. The processes run under Wine 11.20 wow64 at 1024×768. Save bytes and raw original frames remain private.

## Incoming Spartan channel

The first process settles through MY2177. During the next attempted advance, the original Communications Officer announces Colonel Santiago of the Spartans on Channel 5, with MY2177 still painted. The measured dialog frame is `[173,212,850,546]` and the portrait paint is `[179,245,308,400]`.

| Original choice or control | Viewport bounds | Initial state |
| --- | --- | --- |
| Yes, switch to main viewscreen | `[183,414,838,434]` | Selected |
| No, close the channel | `[183,436,838,456]` | Available |
| Display faction leader profile | `[183,458,838,478]` | Available |
| OK | `[183,488,838,508]` | Available |

The recorder stops at the original choice with no input on this surface. It retains all seven native faction/city/actor records at the pending boundary and the complete two-line prompt location. The stop leaves the response and later relationship fields unobserved.

## Psi Combat and Book of Planet

The second process reaches settled MY2178 without that pending Santiago window. The next original Turn Complete leads to a Psi Combat guide, then a rendered combat HUD after genuine Continue `[24,725,684,745]`. The HUD names Mind Worms and Formers. The Book of Planet introduction follows with painted M.Y. 2178. Actual OK `[211,482,811,502]` opens the story. A click inside its measured text region `[25,254,640,506]` closes it. A measured renewed Turn Complete from the returned MY2178 map opens the normal warning. The recorder stops before confirming that warning.

The native map has 15 city sites on both samples. The original owner-0 Mind Worms previously at `(66,58)` is absent on the later same-year warning sample, and the Gaian Formers remains at `(67,57)` with zero damage. Another sampled neutral Mind Worms changes position from `(20,28)` to `(20,26)`. Total actors fall from 52 to 51. Gaia's Landing retains Colony Pod project 0, with 6→10 minerals. The rival actor records agree by owner, design, home, position, order, movement and damage after ignoring compacted native slot indices. The measured outcomes leave the internal combat algorithm and the cause of the contemporaneous mineral change unobserved.

[Stopped Spartan observation](original-campaign-observations/classic-rival-colony-cadence-reload-stopped-santiago-turn-076.json) · [Stopped Psi Combat observation](original-campaign-observations/classic-rival-colony-cadence-reload-stopped-psi-turn-077.json) · [Asset-free verifier](../test_classic_rival_colony_turn_090_stopped_reference.py)
