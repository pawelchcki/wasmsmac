# Original Carrier Deck and Repair Bay mixed cargo

[Case](cases/design-workshop-mixed-carrier.json) · [Observations](observations/smacx-gog-2.0-design-workshop-mixed-carrier.json)

The pinned GOG Alien Crossfire session uses Citizen, Gaia's Landing
and the existing seed-one 40×80 coastal fixture. The private faction
source adds Doctrine: Flexibility, Doctrine: Air Power, Nanometallurgy
and Neural Grafting. The native start reports technology IDs
`[6, 15, 36, 39, 52]`. No original rules or actor records are edited.

In Workshop the original Transport Foil quotes 24 minerals. Carrier
Deck raises the quote to 32. The second ability picker offers No
Special Ability, Deep Pressure Hull and Repair Bay. The Cancel path
retains a Carrier-only draft. Confirming Repair Bay quotes 40
minerals, and Apply creates prototyped slot 127 with ability mask
`2097280` and stored cost 5. The original still calls the combined
recipe Carrier Transport. The painted stats list both abilities, and
the preview shows cargo capacity two.

The original Scenario Editor places only the authored transport and
the stock Gun Needlejet. The actual opening Scout supplies the ground
passenger. The editor closes before every boarding and movement input.

| Original operation | Observed result |
| --- | --- |
| Scout uses Sentry/Board at home (19,67) | Scout gains order 1 and raw boarding word 7. Original activates the ship and paints Cargo 1/2. |
| Ship and Scout move to (20,66), then jet flies to the same tile | The Scout travels without spending movement. The aircraft flies one ordinary step and shows 19/20 fuel. |
| Aircraft uses Sentry/Board, then player focuses and confirms the Carrier in the three-row dialog | The aircraft's order changes to 1 after the command. Its raw boarding word changes from −1 to 7 on confirmation. The original ship shows Cargo 2/2. |
| Ship moves east to (22,66) | Both passengers move with it. Ship movement spent rises from 3 to 6. Scout and aircraft movement are unchanged. |
| Player uses the original Unload Transport shortcut | Both passengers' orders clear to zero. The game activates the aircraft with 19/20 fuel. Both raw boarding words still read 7. |
| Aircraft flies west and player confirms the ship from the remaining stack | The aircraft moves to (20,66), shows 18/20 fuel and retains its prior raw word. The Scout stays at (22,66) and returns to order 1 as the carrier is activated. The original ship now shows Cargo 1/2. |

The trace retains all seven native faction, base and unit states,
treasuries, local terrain, Workshop roster and draft, original cargo
words, and viewport and native camera locations. Measured Workshop
cards, picker focus, map HUD, Action menu and both activation dialogs
use top-left pixels with exclusive lower and right edges. The recorded
scope ends during the same year, before a Repair Bay health test or an
additional boarding attempt. Raw screenshots and runtime artifacts stay
private.

Use the [original capture dependencies](ai-opening-contract.md#capture)
and shared Wine bootstrap lock when recording.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/design-workshop-mixed-carrier.json \
  --command 'python3 tools/behavior-tests/state_trace/workshop_mixed_carrier_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-mixed-carrier' \
  --output /tmp/smac-mixed-carrier.json --timeout 600 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_workshop_mixed_carrier.py'
```
