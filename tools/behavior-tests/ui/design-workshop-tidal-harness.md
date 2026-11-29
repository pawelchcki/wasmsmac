# Original Tidal Harness construction, worker assignment, and income

[Case](cases/design-workshop-tidal-harness.json) · [Original observations](observations/smacx-gog-2.0-design-workshop-tidal-harness.json)

The pinned original GOG Alien Crossfire uses the unchanged 1024×768
Gaian coastal Sea Former fixture. Each fresh run re-executes and
exactly checks the 21 frozen checkpoints through the real Terraform
menu. Its new route starts in M.Y. 2102 when the authored armored Sea
Formers runtime 7, design 68, is at Ocean Shelf (21, 67) near the
producing city. [Original authoring, production and coastal fixture](design-workshop-sea-former.md)

| Original action | Observed result |
| --- | --- |
| Click Construct Tidal Harness (4 turns) | The authored Sea Former stays on (21, 67), starts native order 7 at work 2 and spends all 12 movement thirds. The HUD wraps the job into “Construct Tidal” and “Harness” and paints four turns. |
| Use ordinary Turn Complete into M.Y. 2103, 2104 and 2105 | Work advances to 4 then 6, with three then two turns painted. The settled M.Y. 2105 research overlay still shows work 6 and the two-turn HUD, with movement spent reset to 0. |
| Accept the existing Explore research choice | The original completes the job, clears work and order to 0, and spends 12 movement thirds. The same tile's native items change from `0x101002` to `0x101042` and the tile pane paints Tidal Harness. The two other local shelf records stay identical. |
| Open Gaia's Landing, release the plain shelf worker, and assign the same citizen to Tidal Harness | The native worked mask changes 3 → 1 → 5. The intermediate specialist is a Doctor. Switching between the two worked shelf tiles leaves intake at 3 nutrients and 1 mineral, increases energy intake from 2 to 4, and increases projected Economy and Labs from 1 each to 2 each. All treasuries remain stable during the same-year clicks. |
| Click City OK and use Turn Complete | The original retains worked mask 5 in M.Y. 2106. Gaian treasury rises from 45 to 47 and native research accumulation from 1 to 3. The same Sea Former is selected on (21, 67) at the start of the year with movement spent 0 and Moves 4 painted. |

The new observations locate the wrapped work text, turn button and
research choices, city resource tabs and totals, the previous worker's
painted resource token, the improved tile artwork used for the actual
assignment, and the worked Tidal energy token. Map state includes every
native unit and base for all seven factions, the treasuries, selections,
and all three neighboring shelf locations. City OK leaves the pane
displaying the Scout at the base tile while native selection is empty.
The next year activates the Sea Former. Coordinates use physical
viewport pixels from the upper left with exclusive right and bottom
edges. Two fresh originals matched all 10 new checkpoints, producing
286 viewport rectangles, 201 native map-tile points, and one camera-origin
point. These counts exclude the 21 reverified prefix checkpoints.

The observed comparison covers this one coastal city and two shelf
assignments. Other map conditions, stacking improvements and animation
timing remain open. Original screenshots, failed attempts and runtime
artifacts stay private.

Use the [original capture dependencies](../state_trace/ai-opening-contract.md#capture)
and the shared original Wine bootstrap lock when recording.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/design-workshop-tidal-harness.json \
  --command 'python3 tools/behavior-tests/ui/workshop_tidal_harness_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-tidal-harness' \
  --output /tmp/smac-tidal-harness.json --timeout 600 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_workshop_tidal_harness.py'
```
