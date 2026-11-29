# Original Workshop Copter landing, repair, and redeployment

[Case](cases/design-workshop-copter-recovery.json) · [Original observations](observations/smacx-gog-2.0-design-workshop-copter-recovery.json)

The original GOG Alien Crossfire runs at 1024×768 in the existing Gaian
Copter sortie fixture. The seed, map, difficulty, starting technology and
credit bonus match the prior case. Each fresh run re-executes and exactly
checks 14 Workshop authoring and 13 sortie checkpoints from the frozen
observations before taking any new input. The starting state for this
continuation is the authored Trained Gun Copter, runtime 7 and design 66,
selected on (21, 67) in M.Y. 2103 at 30% damage. [Copter authoring](design-workshop-copter.md) · [Original sortie](design-workshop-copter-sortie.md)

| Actual input | Original observation |
| --- | --- |
| Move west into Gaia's Landing | The same Copter enters its home tile (19, 67) and joins the garrison with the Scout. Damage stays at native 3. Native movement spent jumps from 0 to 30, and the original deselects the actor and clears the painted selected-unit pane. The adjacent tile has no vehicle. The tile pane still paints (21, 67). |
| Click Turn Complete | The original advances directly to M.Y. 2104 and reselects the Copter at (19, 67). Native movement spent resets to 0. The HUD paints Moves 10, Fuel 10/10, and Damaged 30%. |
| Click Turn Complete without moving the Copter, move focus to Yes, and confirm | Cancel is preselected. Focus changes leave the complete world and all treasuries unchanged. In M.Y. 2105, native damage is 0 with the Copter still selected at home. A research-priorities dialog is open and the underlying HUD temporarily still paints Damaged 30%. |
| Confirm the existing Explore priority | The map returns, the damage line clears, and the selected Copter shows Moves 10 and Fuel 10/10. The original commits research target 4 and Gaia's treasury rises by one in this interval. |
| Move east with the repaired Copter | Runtime 7 leaves the garrison and enters (21, 67) at damage 0 with native movement spent 3. The HUD shows Moves 9 and Fuel 9/10. The city and every other native actor and treasury are unchanged by the move. |

The recording measures the selected-unit pane’s inner frame, settled and stale tile
readouts, damage, fuel, movement, home and project labels, Turn Complete,
and the two original confirmation dialogs. The research dialog includes
the four choices, checkbox states, and OK. The trace preserves all seven
factions and treasuries, every native unit and base, two native tile anchors
and the actual map-selection and garrison fields. Gaia's Landing keeps
slot 66 active and the waiting queue empty. Mineral stock progresses from
2 to 3 to 4 through the two year changes. Bounds use physical viewport
pixels from the upper left, with exclusive right and bottom edges. Two
fresh originals matched all seven new checkpoints, yielding 154 indexed
viewport rectangles and 119 native map-tile points. These counts exclude
the 27 reverified inherited checkpoints.

The case covers one landing, two year transitions at the home base and
one subsequent takeoff. Repeated out-of-base damage, crash thresholds and
other facilities remain open. Original frames and runtime artifacts stay
private.

Use the [original capture dependencies](../state_trace/ai-opening-contract.md#capture)
and the shared original Wine bootstrap lock when recording.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/design-workshop-copter-recovery.json \
  --command 'python3 tools/behavior-tests/ui/workshop_copter_recovery_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-copter-recovery' \
  --output /tmp/smac-copter-recovery.json --timeout 600 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_workshop_copter_recovery.py'
```
